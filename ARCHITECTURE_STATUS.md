# Architecture status

SyLoPy is organized as a small proof-language compiler with a proof-theoretic
kernel:

```text
proof text
    -> SurfaceProof
    -> elaboration
    -> ElaboratedEntries
    -> ProofLogic.Proof
```

`ProofParser` is the public parser facade. Parsing produces the surface
representation before elaboration converts it into the strict entry language
checked by `ProofLogic`. Source-origin metadata is retained through
elaboration so errors in generated core steps can still be reported against
the user's source.

Theory modules extend `TheoryEnvironment` with syntax and core resources.
Discrete mathematics exposes its relation declaration interpretation as a
`RelationDeclarationRecipe`, rather than requiring the generic elaborator to
construct the relation's semantic representation itself.


## Surface representation and elaboration

The front end keeps three representations:

- **Text:** the user's formulas, justifications, labels, and subproof boundaries.
- **Surface AST:** `SurfaceProof`, `SurfaceLine`, `SurfaceSubproof`, and `SourceSpan`, preserving original text and locations.
- **Core entries:** `ElaboratedEntries`, the tuple language consumed by `ProofLogic.ProofValidator`.

`ElaboratedEntries` carries `origin_by_label`, the original `surface_proof`, and the required rules, axioms, and declarations (`required_rules`, `required_axioms`, `required_declarations`). `ProofLogic.Proof` merges those resources before validation. Each `CoreOrigin` records the source span, surface construct, and whether the core step is synthetic. A kernel error on a generated step is therefore reported against the surface line that generated it; an error found during elaboration is raised directly at its source span.

For example, `Subset proof below` lowers to universal generalization over an arbitrary element and conditional introduction from the user's subproof. Synthetic labels are internal; they are not inserted into the proof file.

```text
2. forall x, (In(x, S) -> In(x, T)). (UniversalGeneralization from subproof below)
begin subproof
  2.__arbitrary. a. (arbitrary)
  2.__conditional. In(a, S) -> In(a, T). (ConditionalIntroduction from subproof below)
  begin subproof
    2.1. In(a, S). (assume)
    ...
    2.n. In(a, T). (...)
  end subproof
end subproof
```

## Theory parser dispatch

The parser extension points have different precedence and scope:

- `formula_parsers` receive a whole ordinary proof-line expression and each whole premise-bundle component before generic connective splitting. They are called in registration order; the first parser that returns a `SurfaceExpression` wins. The same `bound_vars` set is passed to each parser and to the fallback parser, so parsers must treat it as read-only. Returned `SurfaceExpression` values can retain theory-specific data such as raw subset operands. This dispatch is not recursive.
- `phrase_parsers` receive the whole recursive formula substring before connective splitting. Use them for phrases containing connective-looking words; each parser must decline unless the entire substring is its phrase. They are consulted in registration order, and the first non-`None` result wins.
- Immediately after whole-string phrase parsers, `ProofParserPolicy` handles natural-language existential forms through `_parse_natural_existential`, including forms such as `there exists x such that ...` and `there exists a unique set Y such that ...`. These phrases desugar to ordinary quantifiers.
- `phrase_spans` finders locate recognized theory phrases embedded inside a larger formula and return their source `(start, end)` spans. Before connective splitting, each reported top-level span is wrapped in parentheses so the phrase reaches its phrase parser intact. A finder must report only spans whose complete text is accepted by its corresponding phrase parser; it must not fence off a partial or merely similar substring.
- `nested_formula_parsers` and `term_parsers` recognize formulas and terms during recursive parsing. Nested formula parsers run after generic connective splits, preventing them from swallowing a larger expression.
- `line_elaborators` and `declaration_recipes` handle proof constructs and structured declarations; theory inference rules, axioms, and declarations supply core resources.
- `citable_titles` lists titles a proof may cite as rule names although no alias table has them: the titles of the theory's definitions (see Definitions below). The elaboration context accepts them beside the titles of proved theorems, so `(Definition of union)` parses as a citation; the validator decides whether the proof has such a rule and whether it applies.

Prefer theory-local parsers, recipes, and line elaborators. Lower new proof forms to existing core rules when possible. A genuinely theory-specific inference can be supplied as a registered rule; do not describe it as desugared unless the implementation creates and validates that derivation.

To inspect lowering, call `ProofParser.format_core_proof(entries)` after `parse_proof_text`. The formatter is diagnostic only; validation uses the in-memory entries and does not parse the formatted text again.

### Definitions

A definition names a symbol by a sentence and adds no axiom. The facility is `source/Definitions.py`, and using it needs no parser extension and no kernel change. A theory builds `Definition` values (set theory with `set_definition(...)` in `source/NaiveSetTheory.py`): the new symbol, its sentence `definiendum iff definiens`, and, for a symbol that names a thing, `ByRule` or `ByProof` evidence for the existence claim the facility derives from the sentence. `definition_declarations`, `definition_rules` and `definition_titles` turn the definitions into the symbols' declarations, one zero-premise `DefinitionRule` each, and the titles for `citable_titles`; the theory puts them in its `TheoryEnvironment`, and the kernel sees ordinary rules. The evidence is checked in the theory without any definition's rule, so a definition cannot rest on itself or on another: the evidence may mention the symbols that earlier definitions declared, but it cannot cite them or use what they say, and a definition whose existence proof needs that is not supported yet (`todos.txt`). One form is built by the module itself, `unique_or_default_definition`, for a term that exists only under a condition (`f(x)` for an `x` in the domain of `f`, `sup(X)`, `max(X)`; owner decision of 2026-11-18). Its sentence says that the value is the only thing with the property when exactly one thing has it, and a default (the empty set, in set theory) otherwise. The builder writes the evidence, a proof by cases that holds for any property and so never needs what an earlier definition says, and the facility checks it like any other; the kernel is unchanged. No theory registers a definition of this form yet. The user-facing description is in `docs/PROOF_FILE_FORMAT.md`.

### Registered examples and a line-elaborator pattern

Set theory is two layers and their combination (owner decision, 2026-11-27). `source/ZFC.py` is the axioms in the language of `In` and `=` alone: it declares `In`, registers the axiom rules by name (Extensionality, Foundation, Choice, Pairing, Union, Power Set, Infinity, and the Separation and Replacement schemas) and closes the axiom list. It has no syntax, no notation and no defined symbol, and it imports only the logic backend; `pytest_tests/test_set_theory_layers.py` holds it to that, and holds every axiom sentence to `In` and `=` with no free variable. So Infinity says that some member of a set has no members instead of naming `EmptySet`, which only the naive layer declares. `source/NaiveSetTheory.py` builds on it and is the larger module. It declares `EmptySet`, and it registers whole-line membership/subset syntax and set-operation phrases through `formula_parsers`; recursive set formulas and terms through `nested_formula_parsers`, `phrase_parsers`, `phrase_spans`, and `term_parsers`; and `Subset proof below` through a line elaborator. Enumeration and set-builder forms lower to ordinary membership formulas. `EmptySetPropertyRule` and `SetEqualityRule` remain specialized inference rules, not merely parser sugar. `Union`, `Intersection` and `PowerSet` are not parser sugar or hand-written rules either: they are defined through the definition facility, while `CartesianProduct` and `Pair` are declared and not yet defined. `source/SetTheory.py` re-exports the names of both modules and names their combination `SET_THEORY_ENVIRONMENT`, which number theory and the proof runner extend.

Number theory extends the natural-number and set-theory environments. It registers quotient notation such as `n/a` as term syntax, divisibility and integerhood through nested formula parsers, and quotient defining-property and uniqueness rules. Its declarations include `Int`, `Plus`, `Times`, `Neg`, and `Quotient` (alongside the natural-number declarations it extends).

A proof-form extension should validate the surface contract, lower to existing core entries where possible, and register source origins for any synthetic labels. For example:

```python
def elaborate_some_construct(line, context):
    if not matches(line):
        return None
    # Validate the surface contract.
    # Generate a core entry, possibly with nested core entries.
    # Register origins for synthetic labels.
    return core_entry
```

Register the elaborator in `TheoryEnvironment.line_elaborators`. Use a specialized inference rule only when ordinary core derivation is not the right implementation.


## Current theory boundary

A theory should provide, as appropriate:

- surface formula parsers;
- nested formula parsers;
- phrase parsers and phrase-span finders, for phrases that contain connective
  words ("x is a or b"), so the connective grammar cannot cut them apart;
- term parsers;
- line elaborators;
- declaration recipes;
- inference rules;
- axioms;
- built-in declarations.

Adding a structure should therefore normally mean adding a recipe and core
rules to a theory module rather than modifying generic elaboration logic.

## Surface sugar versus inference implementation

"Prefer sugar" is a design principle, not a claim that every mathematical
inference currently expands into primitive logical steps. Keep two questions
separate:

1. **Surface lowering:** what formula, term, declaration, or core proof entries
   does the user's notation become?
2. **Inference checking:** does the validator use ordinary logical rules and
   formulas, or a theory-specific `InferenceRule` / axiom implementation?

Examples from the current code:

| Feature | Surface/elaboration behavior | Inference implementation |
| --- | --- | --- |
| Divisibility, `a\|n` | Expands at parse time to `exists m, (Int(m) and n = a * m)`. | Ordinary existential introduction/elimination are used; there is no separate divisibility rule. |
| `Subset proof below` | Elaborates into universal generalization and conditional introduction, concluding `forall x, (In(x,S) -> In(x,T))`. | The generated core proof is validated using existing proof rules. |
| Relation declarations | `RelationDeclarationRecipe` creates predicate declarations carrying the relation's carrier and property metadata. | `DiscreteMathCore.py` provides specialized rules such as relation symmetry, transitivity, and reflexivity; they check the declared property and, where needed, the carrier. |
| Set equality | The conclusion is the ordinary formula `X = Y`. | `SetEqualityRule` directly checks for subset formulas in opposite directions; the current implementation does not expand this citation into a subproof of more primitive steps. |
| Uniqueness | The conclusion is ordinary first-order logic: `exists W, (B(W) and forall V, (B(V) -> V = W))`. | `UniquenessRule` is a specialized, context-sensitive rule because soundness depends on whether the candidate constant is genuinely arbitrary. It is not a new `ExistsUnique` connective. |
| Quotient notation, `n/a` | Parses as the term `Quotient(n, a)`. | Its mathematical behavior is governed by the theory's quotient defining-property and uniqueness axioms; the term itself is not expanded away into a formula. |

Thus, a feature can use surface sugar and still rely on a specialized theory
rule or axiom. Conversely, a specialized rule can conclude an ordinary core
formula without creating a new formula-AST connective.

When adding mathematical syntax or inference, document these points separately:
(a) its surface-to-core lowering, (b) the checking mechanism and side conditions,
and (c) whether its mathematical force is definitional, derived by existing
rules, or axiomatic. Prefer formula/proof-entry expansion when it remains clear
and efficient, but do not describe a specialized rule as "desugared to logic"
unless the implementation actually constructs and validates that derivation.

## Rules that look at the proof around them

A rule normally sees only the lines it cites. A rule that is sound only
relative to the rest of the proof can implement
`InferenceRule.applies_in_context(candidates, phi, context)` instead. The
validator passes a `RuleContext`: `hypotheses` (what the proof takes for
granted: premises, `(Axiom)` lines, declarations that state a formula,
witness lines such as `Existence from L` and the direct Pairing witness, and
the open assumptions) and `arbitrary_constants` (constants introduced by a
plain declaration or as the flag of a Fresh Variable subproof, minus any name
that a declaration's metadata refers to, such as a relation's carrier). Rules
that do not opt in are unchanged. A rule that refuses can also implement
`explain_in_context`, and the validator appends its reason to the message.
`Uniqueness`, `UniversalGeneralization` and `ExistentialElimination` use the
hypotheses to check that the constant they treat as arbitrary occurs in none of
them -- including a premise stated inside the subproof they consume, which no
earlier check could see -- and that no declaration's structure names it; the
relation rules read `declaration(name)`. `Uniqueness` never applies without a
context; the other two keep their context-free checks when asked directly.
Theorem promotion takes its premises from the same record the validator keeps
(`ProofValidator.own_givens`). What a theorem cannot carry as a premise -- the
theory's axioms the proof cited and the non-standard rules it used
(`used_axioms`, `used_rules`) -- becomes the theorem's `required_axioms` and
`required_rules`, which `TheoremRule` checks at the citation through
`RuleContext.lists_axiom` and `RuleContext.allows_rule`. A rule counts as
allowed there, and for every citation the validator checks, when it is the same
rule, configuration included, as one the proof was configured with
(`InferenceRule.same_configuration`, asked of the registered rule): induction
over `Int` is not induction over `Nat`, and an unregistered subclass is not its
parent. `Proof` and promotion merge rule lists by the same test.

An `(Axiom)` line may state only what the proof's axiom list holds, once the
proof has a list; a proof given no axioms takes any formula as an axiom (a bare
proof). That is wrong for a theory that cites its axioms by name and so lists
none, so a theory can close its list: `TheoryEnvironment.axioms_closed` reaches
`ElaboratedEntries`, `Proof` and `ProofValidator`, and `ProofValidator.axioms_closed`
is the one place the question is answered (the axiom check, the record of which
axioms a proof used, the WLOG replay validators). A list that is not empty closes
itself and needs no flag. ZFC closes an empty list (and so does its combination
with the naive layer), which is what retired generic `(Axiom)` for the four set axioms. A refused `(Axiom)` line is answered with
the rules of the proof that justify the formula outright (`citation` of a rule is
the phrase a proof writes, when it is not the rule's `name`).

The invariant for such a rule: whatever the proof relies on that says
something about a constant must reach the context, as a recorded formula or as
declaration metadata. A fact a rule reads from somewhere else (a new kind of
declaration with hidden structure, a recipe that registers a rule about a
declared constant) must be made visible the same way, or the rule is unsound
for that constant. The two holes found so far -- the direct witness line and
the relation carrier -- are in `tests/testProofs/uniqueness_red_team.txt`.

## Remaining consolidation work

Declaration-justification `Let` statements now have one recipe-dispatch
path: `parse_surface_declaration_statement` builds the surface AST, and
`elaborate_compound_declaration` offers each contiguous run of declaration
clauses to registered recipes, including recipes that consume multiple clauses.
The redundant `elaborate_typed_declaration` dispatcher has been removed.
`parse_declaration_prefix` remains for the distinct generic premise/fallback
path, notably declaration-like premises that use `such that`; it is not a
second route for ordinary `(Declaration)` `Let` statements.

Further consolidation should target demonstrated duplication rather than move
theory-specific syntax indiscriminately. New theory-specific syntax should
continue to use `TheoryEnvironment` and declaration recipes where appropriate.

`ProofContext` is the lexical scope for declarations, assumptions, labels and
arbitrary bindings during elaboration; the elaborator no longer keeps a
parallel declaration scope.

The kernel's `LabelScope` and `DeclarationScope` in `ProofLogic.py` deliberately
remain separate validation-time scope structures. This preserves the compiler
boundary between elaboration and kernel validation: `ProofContext` manages
source-level bindings, while the kernel scopes operate only on elaborated
entries. Their overlapping lexical semantics are maintained by regression
tests.

In a file of several proofs, a `Use` line that names a theory selects it: the
file is parsed and checked in the common logic backend with that theory and the
theories it is built on, and with nothing else (`source/Theories.py`;
`docs/PROOF_FILE_FORMAT.md`, section 11). A file with no `Use` line keeps the
default environment, which loads every theory module, so that a file written
before means what it meant. The directive of a file of one proof (`Use discrete
math.`) is validated and accepted, and selects nothing.

A file of several proofs may also `Use` another file, and its proofs then cite
that file's theorems by title. The runner never checks a file because another
file cites it: a run keeps what it has checked, and a file may cite only files
the same run checked before it that passed, so every cited theorem has a checked
proof behind it, in the same environment, and the kernel is unchanged
(`docs/PROOF_FILE_FORMAT.md`, "Using another file").

A run can also save what it has checked (`--saved-results`, off by default), so
that a later run does not check that file again. A file that passed is saved under
a key made of its text, the keys of the files it uses and a digest of the checker
(its code, the version of Python and the rules it starts from); a later run that
finds the key reports the saved results and takes the saved theorems, and any
change to the file, to a file below it or to the checker means another key. The
kernel is unchanged, and a saved result is trusted as far as the checker's own
files are (`docs/PROOF_FILE_FORMAT.md`, "Saved results";
`source/SavedChecks.py`). Not built: `Use` selecting an environment, and reading
the entries of `SetTheoryCorpus/` (`# Axiom N:`, `# Definition N.`, `# Theorem N.`),
which the runner does not accept today (`todos.txt`, Remaining work, item 10).

The repository has `.gitignore` hygiene and GitHub Actions that run the same
complete test command used locally. Test counts are intentionally not
hard-coded into architecture documentation.
