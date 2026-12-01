# SyLoPy

SyLoPy is a proof-language checker for natural-deduction mathematics. It accepts
proofs written in a human-readable surface syntax, elaborates them into a core
proof representation, and validates the result with the kernel in
`source/ProofLogic.py`.

It includes first-order logic, set theory, natural-number and integer reasoning,
quotient and divisibility notation, and discrete-mathematics and order-theory
rules. The sections below summarize current support.

## Current status

Equality-case WLOG replay is implemented, and so is `Mutatis mutandis`: it
repeats an argument for other names, for names replaced by terms, and for one
predicate or function symbol replaced by another. The informational ZFC proof
`tests/setTheoryProofs/zfc_remaining_axioms.txt`, whose second inclusion uses
`Mutatis mutandis`, passes.
Integer order support is available through `Less` (`<`) and `LessEqual` (`<=`),
including natural-language greater-than forms and named transitivity,
irreflexivity, trichotomy, compatibility, and less-than-or-equal axioms.

Set theory is the current priority (owner direction of 2026-11-05). Definitions
are a facility of their own: a definition names a thing by a sentence and carries
the evidence that it exists, and a proof cites it by its title (`Definition of
union`, `Definition of intersection`, `Definition of power set`). A file of
several proofs can `Use` another file that was checked and cite its theorems, and
a run can keep what it checked (`--saved-results`) so that a later run does not
check it again. `SetTheoryCorpus/` is the owner's set theory corpus, which is
being written: it has the axioms and five definitions of order theory as
statements and no proof yet, and the checker does not read it. The owner's
direction of 2026-11-21 is to develop the corpus before building more of the
checker.

[PROJECT_STATE.md](PROJECT_STATE.md) maps the project layout and verification
workflow. The
[development TODO](todos.txt) is the source of truth for where things stand, the
plan and its open owner questions, current findings and open design decisions.
Verification totals belong with the CI run and pull request that tested each
change.

## Proof-processing pipeline

```text
natural proof text
        ↓
SurfaceProof AST with source-span metadata
        ↓
elaboration / desugaring
        ↓
ElaboratedEntries
        ↓
ProofLogic proof validation
```

The parser, elaborator and `ProofParser.elaborate_proof` live in
`source/ProofParser.py`; `source/ProofElaboration.py` holds the surface AST,
`ElaboratedEntries` and `TheoryEnvironment` data types they share. Source-origin
metadata is preserved all the way through validation so diagnostics can still be
mapped back to the user's original proof text.

## What the project already supports

### Set theory and proof syntax

The surface language supports declarations, assumptions, subproofs, quantifiers,
and set-theoretic reasoning such as subset proofs and membership arguments.

```text
1. Let X be any set.
2. The empty set is a subset of X.
 2.1. Let a in the empty set.
 2.2. a is not in the empty set.
 2.3. a is in X.
```

Set theory reads a good deal of ordinary mathematical wording, all of it
sugar for plain first-order formulas:

```text
Y = {a, b}                          x is in {a, b}          x is a or b
Y = {u in X: P(u)}                  Y = {F(x): x in X}      S contains exactly a, b and c
X subseteq Y                        Let X and Y be sets.
there exists a unique set {a, b} that contains exactly a and b
```

Citations may be written `Modus Ponens from 2, 3` or `Modus Ponens, 2, 3`.

Set theory is the active frontier. Named axiom-citation rules for Pairing,
Union, Power Set, Infinity, Extensionality, Foundation (Regularity) and Choice
are implemented, including the Union and Power Set instance forms, and Separation
and Replacement are cited as schemas. They are how those axioms are cited: set
theory lists no formula for `(Axiom)` and closes its axiom list, so restating one
with `(Axiom)` is refused, with the name to cite instead. The informational ZFC fixture, whose second inclusion repeats
the first with `Mutatis mutandis`, passes. Arbitrary-property WLOG is implemented
and has focused regression coverage.

Finite/infinite set claims use the focused forms `A is finite`, `A is infinite`,
and `Finite(A)`/`Infinite(A)`. Typed declarations such as
`Let A be a finite set` or `Let f: A -> B be a bijection` register the
corresponding property relation, and bijections transfer finite or infinite
status between their declared domain and codomain.

### Definitions

A definition gives a name to a thing by a sentence that says what it is, and shows
first that the thing exists. `source/Definitions.py` is the facility: a theory
registers its definitions, and a proof cites one by its title. Set theory defines
`union`, `intersection` and `power set`, so `x is in A union B` is a statement of
its own, the atom `In(x, Union(A, B))`, and `(Definition of union)` is what lets a
proof say that it means `x is in A or x is in B`. A definition adds no axiom. A term
that exists only under a condition (`f(x)`, `max(X)`) has a builder in the facility,
`unique_or_default_definition`, which no theory uses yet. `CartesianProduct` and
`Pair` are declared but not yet defined. See "Definitions" in
`docs/PROOF_FILE_FORMAT.md` and in `ARCHITECTURE_STATUS.md`.

### Number theory

`source/NumberTheory.py` extends the base logic with natural-number reasoning,
integer closure, quotient notation, and divisibility rules.

### Discrete mathematics

`source/DiscreteMath.py` adds relation declarations and relation-property rules,
including reflexive, irreflexive, symmetric, antisymmetric, asymmetric,
transitive, total/connected, and the common derived relation families such as
partial orders and equivalence relations. A relation on X is a subset of X × X,
and `Let R be a relation on X` states that as a formula of its line (`forall x,
forall y, (R(x, y) -> (In(x, X) and In(y, X)))`), so a proof gets `In(a, X)`
from `R(a, b)` with ordinary rules. The rules that start from a fact `R(a, b)`
need only the declared property, and the rules that start from membership
(reflexivity, irreflexivity, totality) require the declared carrier.

### Theorem promotion and reuse

`ProofLogic.promote_theorem(...)` converts a checked proof into a reusable
inference rule. The multi-proof file runner in `source/validate_all_proofs.py`
automatically promotes titled proofs within a file, which allows later proofs to
cite earlier results by name without inheriting local proof structure. A theorem
with premises is cited with the lines that state them, as in
`(Pair transport from 4, 5)`; see `docs/PROOF_FILE_FORMAT.md`.

This is deliberate: proof reuse across proofs is explicit and theory-scoped,
not a shared lexical environment.

A promoted theorem carries every hypothesis its proof took for granted -- premise
lines at any depth, declarations that state a formula, witness lines -- as
premises, so it cannot be cited where they are not supplied. It also records
the axioms its proof cited and the rules it used beyond the standard logical
ones, and can only be cited in a proof that lists those axioms and allows those
rules: a theorem is a theorem of the theory it was proved in. An explicit
conclusion must be a formula the proof derived at the top level, and generalized
names must be objects or relation symbols the proof declared at its top level.
A theorem proved about a declared relation (`Let R be a symmetric relation on
X`) generalizes the relation symbol. The carrier and the properties its proof
read from that declaration are stated by no formula, so they travel as
requirements: the theorem is cited for a relation only where the declaration
visible at the citation gives that relation the same carrier (a set's name, not
a compound term such as `A union B`) and at least those properties, and the
premises it needs are then said of that relation, not of the theorem's own. See
`tests/testDiscreteMath/promoted_relation_theorems.txt`.

### Files that use files, and saved results

A file of several proofs may begin with `Use NAME.` lines, where NAME is a theory
or another file. A theory (`ZFC`, `set theory`, `number theory`, `order theory`,
`discrete math`) gives the file that theory and the theories it is built on, and
a file may name several; it has the language and the rules of those and of nothing
else, so a file that says `Use ZFC.` has `In`, `=` and the nine axioms, and a proof
in it that writes `x is in A` or cites `Set property` is refused. A file with no
`Use` line has every theory. A NAME that is another file lets the file cite that
file's theorems. That file must have been checked: it is never checked because it
is cited, so checking each file cited is the user's obligation.
`./run_tests.sh --saved-results [DIR]` keeps what a run checked in a store (by
default `.saved_results/`, which git ignores), and a later run does not check a
file again while nothing that decides the result has changed: the text of the
file, the files it uses, the checker's code, the Python version and the rules it
starts from. It is off by default and in CI. See "Using another file",
"Saved results" and section 11 (the theories) in `docs/PROOF_FILE_FORMAT.md`.

### The set theory corpus

`SetTheoryCorpus/` holds the owner's set theory corpus: a README
(`README_SetTheory.md`: layout and conventions), the nine axioms as statements
(`Chapter1_Axioms.txt`), five definitions of order theory (`OrderTheory.txt`) and a
stub for the ordinals (`Chapter2_Ordinals.txt`). The files are kept in dependency
order, each beginning with `Use` lines naming what it builds on. No entry has a
proof yet, and the checker does not read these files: a run on them stops at the
first line, because they are not numbered proofs. [todos.txt](todos.txt), "The
plan", says what comes next.

### Proof context and lexical scoping

`source/ProofContext.py` is the lexical environment used during elaboration.
It tracks declarations, assumptions, proof-line labels, arbitrary bindings,
and nested scopes.

The kernel deliberately does not use `ProofContext` directly. During validation,
`source/ProofLogic.py` uses its own `LabelScope` and `DeclarationScope` over the
already-elaborated proof entries. The two layers implement the same relevant
lexical-scope semantics, but keeping them separate preserves the boundary
between elaboration and kernel validation.

## Development direction

Work is focused on consolidation, not a rewrite. The elaborator resolves
source-level bindings; the kernel independently validates the resulting proof
entries. Preserve this boundary.

Most mathematical convenience beyond pure logic should be surface syntax that
lowers into existing formulas, declarations, or proof steps. Change the kernel
or AST only when a feature requires genuinely new logical behavior. Theory
extensions should use theory-local syntax, declaration recipes, and rules
rather than generic parser special cases.

Current maintenance priorities:

- Keep the public parsing and proof-checking API documented, including expected
  inputs, outputs, and theory-environment selection.
- Grow the informational examples and enforced regression fixtures with realistic
  proof patterns and edge cases.
- Develop the set theory corpus (`SetTheoryCorpus/`) first, and then the checker
  work that reading it needs (owner direction of 2026-11-21; `todos.txt`, "The
  plan").
- Expand mathematical syntax and theory support within approved scope. In
  particular, extending `Mutatis mutandis` beyond names, terms and symbols (to
  a closed block of several lines, say) is not planned for now (owner decision
  of 2026-10-30).

## Project structure

- `source/ProofParser.py` — proof parser and elaborator (public entry point).
- `source/ProofParserPolicy.py`, `source/LineBreakSyntax.py` — small
  language-policy and line-break syntax extensions installed on the parser.
- `source/ProofElaboration.py` — shared data types: surface AST, source spans,
  `ElaboratedEntries`, `TheoryEnvironment`.
- `source/ProofLogic.py` — proof kernel, rules, axioms, and validation.
- `source/ProofContext.py` — elaboration-time lexical scoping for declarations,
  labels, assumptions, and arbitrary/fresh bindings.
- `source/ProofJustification.py` — parses proof-line justifications (e.g.
  "Modus Ponens from 2, 3") into rule citations.
- `source/ZFC.py` (the axioms of set theory, in `In` and `=` alone),
  `source/NaiveSetTheory.py` (sets by their defining properties, built on ZFC),
  `source/SetTheory.py` (the two together, which the other theories extend),
  `source/NatThry.py`, `source/NumberTheory.py`,
  `source/OrderTheory.py` (the order on the integers),
  `source/DiscreteMath.py` (rules in `DiscreteMathCore.py`), plus
  `TermLogic.py` / `FormulaLogic.py` for terms and formulas —
  per-subject theory modules and logic building blocks that extend the base logic (see "What the
  project already supports").
- `source/Definitions.py` — the definition facility (see "Definitions").
- `source/FormulaTextScan.py` — shared lexical scans for formula phrases embedded in
  proof lines.
- `source/validate_all_proofs.py` — multi-proof file runner, theorem promotion, and
  `Use` of other files.
- `source/SavedChecks.py` — saved results: what a run checked, kept so that a later
  run need not check it again.
- `tests/` — enforced proof fixtures (plus `tests/setTheoryProofs`, which is
  informational); `source/testProofs/` — informational fixtures.
- `parse_oracle/` — independent surface-to-formula cases for the parser,
  checked by `pytest_tests/test_parse_oracle.py`.
- `pytest_tests/` — Python unit/integration tests. The code imports itself as
  `SyLoPy.source...`; `pytest_tests/support.py` and `./run_tests.sh` make that
  work whatever the checkout directory is called.
- `completion/run_tests.bash` — shell completion for the test runner.
- `SetTheoryCorpus/` — the owner's set theory corpus (see "The set theory corpus").
- `tools/mutation_check.py` — changes the code one line at a time and runs given
  tests, to show whether they notice.
- `.github/workflows/test.yml` — CI, which runs `./run_tests.sh`.
- `docs/PROOF_FILE_FORMAT.md` — the proof syntax and citation reference.
- `todos.txt` (where things stand, the plan, owner decisions), `ARCHITECTURE_STATUS.md`,
  `AGENT_COLLABORATION.md`, `JOBS_FOR_CHATGPT.md`, `PROJECT_STATE.md` — project
  documents; `PROJECT_STATE.md` says what each is for.

## Recommended Python API

For ordinary surface-language proofs, `ProofParser.check_proof_text` is the direct entry point. It parses the proof text, elaborates its notation, validates the resulting proof, and returns `(ok, error)`; `error` is a structured `ValidationError` when checking fails and `None` on success.

<!-- python-api-test: surface-check -->
```python
import SyLoPy.source.ProofParser as pp
import SyLoPy.source.SetTheory as st

proof_text = """1. Let P be a closed formula. (Declaration)
2. P -> P. (Conditional Introduction from subproof below)
begin subproof
 2.1. P. (Assumption for Conditional Introduction)
 2.2. P. (Reiteration from 2.1)
end subproof
"""

ok, error = pp.check_proof_text(
    proof_text,
    environment=st.SET_THEORY_ENVIRONMENT,
)
if not ok:
    print(error)
```

Pass the theory environment deliberately when you want a specific theory boundary. Examples include `SET_THEORY_ENVIRONMENT`, `NUMBER_THEORY_ENVIRONMENT`, and `DISCRETE_MATH_ENVIRONMENT`. Omitting `environment` selects `ProofParser.default_theory_environment()`, which combines the built-in environments that are available. The chosen environment's axioms, rules, and declarations are carried in `ElaboratedEntries` and merged by `ProofLogic.Proof` during checking.

For source inspection, structured diagnostics, or theorem promotion, use the pipeline stages directly:

<!-- python-api-test: theorem-promotion -->
```python
import SyLoPy.source.ProofParser as pp
import SyLoPy.source.ProofLogic as pl
import SyLoPy.source.SetTheory as st

import SyLoPy.source.FormulaLogic as fl
import SyLoPy.source.TermLogic as tl

proof_text = """1. Let a be any object. (Declaration)
2. a = a. (Reflexivity)
"""

entries, raw_lines = pp.parse_proof_text(
    proof_text,
    environment=st.SET_THEORY_ENVIRONMENT,
)
proof = pl.Proof(entries)
ok, error = proof.check_detailed()
if not ok:
    raise ValueError(str(error))

identity = pl.promote_theorem("Identity", proof)

b = tl.ConstantTerm("b", "b")
b_equals_b = fl.Equals(b, b)
use_entries = [
    ("1", None, ("declare", [
        pl.Declaration("b", pl.DeclarationKind.OBJECT),
    ])),
    ("2", b_equals_b, ("rule", identity, [])),
]
use = pl.Proof(use_entries, rules=pl.default_rules() + [identity])
ok, error = use.check_detailed()
if not ok:
    raise ValueError(str(error))
```

`parse_proof_text` returns elaborated entries plus the original raw lines. `Proof.check_detailed()` returns the same structured result shape as `check_proof_text`; `Proof.check()` is the compatibility option when a string message is enough. Promotion validates the source proof and creates a reusable `TheoremRule`; its hypotheses and nonstandard rule / axiom requirements are carried with it. Only formulas derived at the top level can be selected as theorem conclusions, and only top-level object declarations can be generalized.

For surface-language proof reuse across titled proof blocks, see the informational example [`source/testProofs/theoremPromotion.txt`](source/testProofs/theoremPromotion.txt). Its first proof establishes identity for an arbitrary object; the following proof cites that title for a different object.

For a compact quantifier example that instantiates universal premises at an arbitrary object and then generalizes the result, see [`source/testProofs/quantifierReasoning.txt`](source/testProofs/quantifierReasoning.txt).

When constructing a proof directly from core entries rather than from surface text, supply its theory resources explicitly. The `Type` helper provides a reusable package for fixed type vocabularies:

<!-- python-api-test: core-type-resources -->
```python
import SyLoPy.source.FormulaLogic as fl
import SyLoPy.source.ProofLogic as pl
import SyLoPy.source.TermLogic as tl
from SyLoPy.source.NatThry import NAT_TYPE

axioms, schema_rules = pl.combine_types(NAT_TYPE)
declarations = pl.combine_type_declarations(NAT_TYPE)

zero_is_nat = fl.AtomicFormula(
    "Nat", [tl.ConstantTerm("Zero", "Zero")]
)
entries = [
    ("1", zero_is_nat, ("axiom",)),
    ("2", zero_is_nat, ("rule", pl.ReiterationRule(), ["1"])),
]
proof = pl.Proof(
    entries,
    axioms=axioms,
    rules=pl.default_rules() + schema_rules,
    declarations=declarations,
)
ok, error = proof.check_detailed()
if not ok:
    raise ValueError(str(error))
```

Use the `ElaboratedEntries` path for natural-language proofs and the explicit core-resource path when you are building validator entries yourself.

## Running the project

The normal project test run executes the default Python batch, then validates
all proof fixture suites:

```bash
./run_tests.sh
```

### Running specific test batches

Python tests are organized into named suites. The `default` suite is what runs
on normal PR and local project checks. It excludes red-team, audit, and mutation-tool
modules, which are kept in `extended`.

```bash
# List named Python batches
./run_tests.sh --list-batches

# Project runner: default suite plus all proof fixtures
./run_tests.sh
./run_tests.sh --suite default

# Run one named Python suite
python3 -m pytest -q -m default pytest_tests
python3 -m pytest -q -m extended pytest_tests
./run_tests.sh --suite extended

# Run every Python suite
python3 -m pytest -q -m "default or extended" pytest_tests
./run_tests.sh --suite all
./run_tests.sh --extended  # compatibility alias for --suite all
```

`./run_tests.sh --suite extended` and `./run_tests.sh --suite all` also run the
proof fixture suites.

The project currently has no pytest `xfail` tests. Strict xfail mode remains
enabled, so an unexpected future expected-failure marker should be treated as
a test configuration or implementation issue rather than silently accepted.

To list registered pytest markers and batches:

```bash
python3 -m pytest --markers
```

To run one Python test module:

```bash
python3 -m pytest -q pytest_tests/test_wlog_rule.py
```

### Running proof fixture suites

List the available proof fixture suite names:

```bash
./run_tests.sh --list-suites
```

Run one suite, optionally with verbose proof-level output:

```bash
./run_tests.sh --suite testProofsDeclared
./run_tests.sh --suite testProofsDeclared --verbose
```

A fixture run can skip the files that an earlier run checked and that nothing has
changed since: with `--saved-results` (`./run_tests.sh --saved-results`, or
`./run_tests.sh --suite NAME --saved-results`) each file that passes is saved in
`.saved_results/`, and a later run does not check it again while neither the file,
nor a file it uses, nor the checker has changed. It is off unless asked for, so
the normal test run checks every file; see "Saved results" in
`docs/PROOF_FILE_FORMAT.md`.

For Bash completion:

```bash
source completion/run_tests.bash
```
