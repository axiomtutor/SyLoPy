> **Historical archive.** Originally captured on 2026-10-26 for J0–J25; J26–J30 were added after their PRs merged. J31–J34 were moved from the live tracker on 2026-11-05 with their final dispositions. J35 stays in `JOBS_FOR_CHATGPT.md`, deferred. J36 to J46 were moved to the end of this file: the merged jobs on 2026-12-03, and J38, J40 and J42, which the owner retired without starting them, on 2026-12-04. The detailed job definitions, rules, and verified proof patterns are historical context, not authorization to restart work. For authoritative current guidance, use the [master delegated-job tracker](https://github.com/axiomtutor/SyLoPy/blob/master/JOBS_FOR_CHATGPT.md), [master collaboration guide](https://github.com/axiomtutor/SyLoPy/blob/master/AGENT_COLLABORATION.md), [master TODO ledger](https://github.com/axiomtutor/SyLoPy/blob/master/todos.txt), and current PRs/issues.

---

# Jobs for ChatGPT

The entries below preserve the former long-form queue for provenance. This file is not a live queue or a current workflow specification. For active work, use [`JOBS_FOR_CHATGPT.md`](../../JOBS_FOR_CHATGPT.md); for collaboration rules, use [`AGENT_COLLABORATION.md`](../../AGENT_COLLABORATION.md); for current status and owner decisions, use [`todos.txt`](../../todos.txt). Current guidance takes precedence over archived wording.

Historical status records below are retained as they appeared during the original queue; consult the live tracker for current task status.

## Status

| Job | Title | State |
| --- | --- | --- |
| J0 | CI shows why a fixture or test failed | merged (PR #87) |
| J1 | Set-theory proofs, batch 1 | merged (PR #88) |
| J2 | Refresh `docs/PROOF_FILE_FORMAT.md` | merged (PR #89) |
| J3 | Red-team the set-theory rules | merged (PR #90) |
| J4 | Parse oracle: more phrases | merged (PR #91; findings #93–#96) |
| J5 | Order and relation proofs | merged (PR #92) |
| J6 | Number-theory proofs and a missing-axiom list | merged (PR #97; finding #98) |
| J7 | Mutation-check tool | merged (PR #99) |
| J8 | Negative set phrases in the parser | merged (PR #100; finding #93) |
| J9 | Union, intersection, and disjointness phrases | merged (PR #101; finding #94) |
| J16 | First-order logic classics | merged (PR #111; review follow-ups #114 and #116) |
| J17 | Red-team the quantifier and scope rules | merged (PR #112; review follow-ups #115 and #116) |
| J18 | Equivalence classes and partitions | merged (PR #113; review follow-ups #114 and #116) |
| J19 | Fix the J16 and J18 review findings | merged (PR #114) |
| J20 | Fix the J17 review findings | merged (PR #115) |
| J21 | Reject ambiguous parity shorthand under quantifiers | merged (PR #117) |
| J22 | Centralize parser extension assembly | merged (PR #118) |
| J23 | Expand informational relation and order proofs | merged (PR #119) |
| J24 | Red-team Mutatis mutandis | merged (PR #123) |
| J25 | Where stage 1 of Mutatis mutandis stops | merged (PR #124) |
| J26 | Red-team Mutatis mutandis stages 2 and 3 | merged (PR #135) |
| J27 | Where Mutatis mutandis stops, second look | merged (PR #139) |

States: `todo`, `in progress (PR #n)`, `waiting for owner (PR #n)`, `merged (PR #n)`, `blocked: <why>`. At most 3 PRs open. After J0 merges, J1 to J7 may run in parallel within that limit.

## Rules for every job

1. **Branch and PR.** Branch from current master as `chatgpt/<job>-<slug>`. One job per PR, small (about 15 proofs or 400 changed lines at most). Open it as a draft; mark it ready when CI shows what the job's "Done when" says. The owner merges.
2. **CI is your test run.** You cannot run code. Push early, read the run, fix, push again. Never state a result you did not read from a CI run. Every PR reports: tested commit, CI run link, Python tests (passed / failed / xfailed), coverage, enforced fixtures and informational fixtures. Since PR #121 no test is known to fail (see "No known failing test" in the live handoff), so a failure in your PR is yours to explain or fix; list it separately, never as known.
3. **Off limits.** Do not edit `source/ProofLogic.py` or `source/ProofJustification.py`. Do not change an existing test, fixture or oracle case to make something pass. Do not start anything under "Not yet" below.
4. **A checker problem is a finding, not a failed job.** Four kinds: (a) a valid proof is rejected, (b) an invalid proof is accepted, (c) a crash, (d) a message that points at the wrong thing. File one issue per finding, titled `[finding] <short>`, with: the smallest proof text that shows it (fenced), the exact message or the wrong acceptance, the rule or file you suspect, and `Owner: Claude` when the kernel is involved. Keep the PR green: leave an (a) proof out of the fixtures (it lives in the issue); record a (b) as a pytest marked `@pytest.mark.xfail(strict=True, reason="issue #n")` that asserts the proof is rejected. Claude fixes the kernel and removes the marker. Before you file (a), compare the proof with "Verified patterns" and its pitfalls: a rejected proof is far more often a mistake in the proof than a gap in the checker. File only when you are confident the proof is valid, and say what you tried. This replaces the older "report holes in a draft PR" rule.
5. **Negative proofs fail for the intended reason.** A fixture marked invalid must be refused for the reason its title names, not for a parse error, an undeclared symbol or a scope slip. Pin the reason with a test that checks the refusal message, like `pytest_tests/test_uniqueness_red_team_reasons.py`.
6. **Fixture format.** `# N: Title`, then `## Proof that` (expected valid) or `## Invalid: <reason> — <why>` (expected invalid), then `### then <conclusion>`. The conclusion must appear as a derived line, up to renaming bound variables. A titled proof is promoted and later proofs in the same file may cite it by title. A single-proof file has no header lines and is expected to be refused when its file name contains `invalid`.
7. **Where proofs go.** Passing proofs go in the directory for their subject: set theory in `tests/setTheoryProofs/`; number theory in `tests/testNumberTheory/`; relations and order in `tests/testDiscreteMath/`; base logic (propositional and first-order) in `tests/testProofs/`. The last three are enforced suites: a failing proof there fails CI, so keep the PR a draft until green. `tests/setTheoryProofs/` is informational (CI does not fail on it), so for each file you add there also add a test that runs the file and fails with the `(number, message)` of every proof that did not behave as expected; see `test_union_and_power_set_theorems_fixture_all_pass` in `pytest_tests/test_axiom_citation_rules.py` for the shape, and put the messages in the assertion so J0's failure details show them. Expected-invalid proofs go in the enforced suite for their subject, with a pinned-reason test (rule 5).
8. **Keep it short.** No new files outside the places a job names, no changes to `todos.txt` unless the owner asks. Design rationale goes in the PR description, not in repo docs.

## J0. CI shows why a fixture or test failed

Why: `./run_tests.sh` prints only pass counts per suite, and pytest runs with `--tb=no`. From a CI log you cannot tell which proof failed or why. Every proof-writing job needs this, and you cannot run anything yourself.

Do, in two small changes:

1. `source/validate_all_proofs.py`, `main()`, the default run (no `--suite`). After the existing `Total proofs checked` line, print `=== Fixtures that did not behave as expected ===` and one line per proof that did not pass, enforced or informational: `FAIL <suite directory>/<file> #<id> (enforced|informational): <full message, newlines collapsed to one space>`. Print `none` when there are none. Change no existing output line and no exit status (only enforced failures fail the run).
2. `run_tests.sh`. When pytest fails, rerun only the failed tests with `python3 -m pytest -q --tb=short --lf pytest_tests` (no coverage) and print the last 150 lines under a `=== Failure details ===` heading. When pytest passes, the output must stay byte-for-byte what it is today.

Tests: extend `pytest_tests/test_fixture_runner_summary.py` (it already monkeypatches `runner.run`): one case with a failing enforced result and a failing informational one (both listed with their messages, exit status 1), one with all passing (`none`, exit status 0).

Done when: the CI log of your PR lists exactly one fixture, the unique-pairing proof `tests/setTheoryProofs/zfc_remaining_axioms.txt #1` (issue #75: "WLOG replay has no visible counterpart for cited line '3'"), and the failure details show the traceback of `test_zfc_remaining_axioms_fixture_all_pass`.

## J1. Set-theory proofs, batch 1

Goal: exercise the named axiom rules, `Set property`, `Set equality`, subset proofs, `Uniqueness`, universal generalization, existential elimination and cases the way a textbook does. A proof that still fails after you have fixed your own mistakes is a finding (rule 4); finding those is part of the point.

Where: new files in `tests/setTheoryProofs/`, at most 8 proofs each, plus the file test from rule 7. Do not repeat what `basic_theorems.txt`, `pairing_theorems.txt`, `union_and_power_set_theorems.txt` and `zfc_remaining_axioms.txt` already prove.

Seeds, verified on master `3fbaf97` under the informational suite's configuration: the two proofs in "Verified patterns" at the end. Start your first file with them. Copy the syntax exactly; do not improvise rule names.

Statements to take, in order (union, intersection and difference are not terms in this system, so each theorem says "there exists a set such that ..." or is given a set with that membership property as a premise):

1. No set of all sets (seed). For every set A there is a set that is not in A (Separation on `u not in u`).
2. The union of two sets exists (seed). The intersection and the difference of two sets exist (Separation).
3. Any two sets with the membership property of the union of A and B are equal (`Set equality`). The same for intersection.
4. Given U with the union property: A is a subset of U and B is a subset of U. Given I with the intersection property: I is a subset of A and of B.
5. Idempotence and commutativity: the union of A and A is A; the union of A and B equals the union of B and A.
6. If A is a subset of B then the union of A and B is B, and the intersection of A and B is A.
7. Absorption: given U with the union property of A and B, and I with `In(x, I) iff (In(x, A) and In(x, U))`, then I = A.
8. If A is a subset of B then P(A) is a subset of P(B) (given the power sets as premises, or cite the Power Set instance for each).
9. The union of the power set of A is A (Union instance for the power set; Power Set instance for A).
10. The union of the pair {A, B} (Pairing, then Union) has the membership property of the union of A and B.
11. Stretch: Kuratowski ordered pairs, built with Pairing only: if {{a}, {a, b}} = {{c}, {c, d}} then a = c and b = d.

Done when: at least 10 proofs pass in CI; every proof that does not pass has an issue. Report which.

## J2. Refresh `docs/PROOF_FILE_FORMAT.md`

The doc is stale: it says "Verified against ... 030c8a3", calls WLOG a placeholder (equality-case WLOG is implemented), and lacks the named axiom rules, the Union and Power Set instance forms, `Let Y be such a set. (Existence from L)`, the `Set property` forms, `Uniqueness`, `Set equality`, subset proofs, explicit Existential Elimination with `Let v be an object. (Declare)`, `Proof by Cases`, `Substitution`, titled proofs that later proofs cite, and the `Use <theory>.` directives.

Do: read the doc, `pytest_tests/test_proof_format_doc.py`, the fixtures under `tests/`, and the alias map in `source/ProofJustification.py` (read only). Bring the text up to date. Every new example is a complete proof marked `<!-- proof-format-test: valid-proof -->` (the only marker kind) so the doc test runs it. Add the two seeds as worked examples. Say plainly what is deferred: arbitrary-property WLOG, `Mutatis mutandis`, and the older direct Pairing-witness form.

Add `pytest_tests/test_proof_format_doc_covers_rules.py`: every user-facing rule name that `ProofJustification._ALIASES` accepts (one canonical name per rule is enough) appears in the doc, and so does each name in the placeholder table inside `_rule`. Import `_ALIASES` for the first; hard-code the second list in the test with a comment saying where it comes from. A new rule then cannot be added without the doc noticing.

Done when: the doc test and the new test pass in CI, and the "Verified against" line names the commit CI ran.

## J3. Red-team the set-theory rules

Targets, all in `source/SetTheory.py`: `SeparationSchemaRule`, `ReplacementSchemaRule`, `SetPropertyRule`, `SetEqualityRule`, `EmptySetPropertyRule`, and the subset-proof elaboration `elaborate_subset_proof`.

Do: for each rule, list its side conditions from its docstring and then from its code (the code is the truth). For each side condition write the smallest proof that violates only that condition, as an expected-invalid case in `tests/testSetTheory/red_team_<rule>.txt` whose `## Invalid: <condition> — <why>` title names the condition. Pin each refusal with `pytest_tests/test_set_theory_red_team_reasons.py` (rule 5). Add at least one valid near-miss per rule that is accepted by design, titled `## Proof that`, to mark the boundary.

Starting points that matter most, because accepting them is unsound: Separation where `Y` is free in B (`u not in Y`), where X mentions `u` or `Y`, or where `u` and `Y` share a name; Replacement without the functionality hypothesis, with `C` or `z` free in B, with a bounding set that mentions `x`, or with a uniqueness clause that is not B(x, z); `Set equality` with one inclusion missing or the two inclusions about different sets; `Set property` citing a one-directional conditional, a characterization of a different set, or a line inside a closed subproof; a subset proof that concludes membership in a different set than it set out to show.

If an invalid proof is accepted, that is finding (b): issue, strict xfail, and tell the owner in the PR. If the refusal message does not name the condition, that is finding (d).

Done when: every side condition has its own case, none is a rephrasing of another, and CI shows only the known #75 failure.

## J4. Parse oracle: more phrases

`parse_oracle/*.txt` holds independent surface-to-plain-logic cases; `pytest_tests/test_parse_oracle.py` checks the parser against them (format in that file's docstring). The existing files are `set_theory_phrases`, `set_theory_edge_cases`, `bounded_quantifiers`, `logical_contexts`, `malformed_connectives`, `number_theory`, `number_theory_edge_cases`.

Do: write 20 to 40 new cases per PR in new files by topic: negated set phrases ("is not a subset of", "does not belong to", "is not empty"), disjointness and nonemptiness, union and intersection phrasing, nested bounded quantifiers ("for every x in A there is y in B such that ..."), divisibility and parity phrasing. The test parses with the default environment (base logic, set theory, number theory), so leave out discrete-math relation phrases. Stay close to the phrasing the existing oracle files, the README and the fixtures use; do not invent exotic English. Write `expect` from the intended mathematical reading in plain logic, before and without reading the parser. Include `REJECT` cases for malformed phrases. Every case has a `why`.

If a case fails because the parser lacks the phrase, that is finding (a): put the failing cases in `parse_oracle/pending/<topic>.txt` (the test does not load subdirectories), open one issue per topic (not per case) listing them with the parser's actual output, and keep the passing cases in the loaded file so CI stays green. If you think the oracle misread the intent, say so in the PR and let the owner decide; never loosen `expect` to match the parser.

Done when: the loaded cases pass in CI and every pending case is in an issue.

## J5. Order and relation proofs

Where: `tests/testDiscreteMath/`, files starting `Use discrete math.`; follow the four files already there. Use the relation rules the fixtures already use (`Relation reflexivity`, `Relation antisymmetry`, and so on) and stay inside the vocabulary they use. If a declaration you need does not exist, that is finding (a); do not invent syntax.

Statements: the least element of a partially ordered set is unique, and so is the greatest; a least element is minimal; an equivalence relation satisfies "R(a, b) and R(a, c) imply R(b, c)"; a symmetric antisymmetric relation relates only equal elements; an asymmetric relation is antisymmetric (the hypothesis is contradictory, use `Explosion`); a total relation is reflexive; in an antisymmetric relation, R(a, b) and a != b give not R(b, a); the strict relation `S(x, y) iff R(x, y) and x != y` of a partial order R is irreflexive and transitive (state the definition of S as a premise). Add the invalid twin of each (same proof with the key step unjustified), refused for the intended reason (rule 5).

Done when: 8 or more valid proofs and their invalid twins pass in CI.

## J6. Number-theory proofs and a missing-axiom list

Where: `tests/testNumberTheory/`; follow the files already there, which state the ring axioms they use as `(Axiom)` lines. Read the header comment of `source/NumberTheory.py` first: it lists which ring facts the module has (closure, `Times` associativity, left distributivity, the quotient axioms) and which it lacks (for example `Plus` associativity and commutativity). Existing files cover transitivity, closure under right multiplication, sums, and the quotient characterization; do not repeat them. Candidates: `a|a`, `1|a`, `a|0`, `a|b` gives `a|Neg(b)`, `a|b` and `a|c` give `a|Plus(Times(b, m), Times(c, n))` for integers m and n, `a|b` and `b|c` and `c|d` give `a|d`. Several will need a fact the module lacks; that is expected.

Do not add axioms. When a proof is blocked by a missing ring fact, stop it and add an entry to one issue `[finding] number theory: axioms the next proofs need`: the proof you wanted, the fact it needs, and where that fact would go in `NumberTheory.py`. That issue is the owner's decision list.

Done when: 6 or more proofs pass in CI and the issue lists every blocked proof.

## J7. Mutation-check tool (low priority)

Claude checks that a new test discriminates by mutating the code under test and requiring a test to fail. That harness lives in a scratch folder and is lost between sessions. Write `tools/mutation_check.py` (standard library only).

Spec: `python3 tools/mutation_check.py SPEC.json --tests "<pytest command>" [--jobs N]`. `SPEC.json` is a list of `{"id": ..., "file": ..., "old": ..., "new": ...}`. For each mutant: copy the repository (without `.git`, `__pycache__`, `.pytest_cache`, `.coverage`) to `<tmp>/SyLoPy` (the package is imported as `SyLoPy`), require `old` to occur exactly once in `file` (otherwise report `PATTERN` with the count), replace it, run the test command there with `PYTHONPATH=<tmp>`, and classify `KILLED` (nonzero exit), `SURVIVED` (zero exit), `PATTERN` or `TIMEOUT`. Print one line per mutant and a summary. Exit 0 only when nothing survived and no pattern failed.

Tests: `pytest_tests/test_mutation_check_tool.py` builds a toy package in `tmp_path` (never the real repository) with one function and one test, and a spec with one killed mutant, one surviving mutant, one pattern that occurs twice and one that occurs zero times; assert the classification and the exit status.

Done when: the new test passes in CI.

## J16. First-order logic classics

Why: base logic has 8 enforced proofs (`tests/testProofs/multiProof.txt`), and the quantifier laws appear only in part in the informational `source/testProofs/propLogTests.txt` (#16, #17, #26, #35, #37 to #39). Everything else here rests on these rules, and the owner's textbook chapters use them. A valid classic that is refused is finding (a); a fallacy that is accepted is finding (b), the worst kind.

Where: `tests/testProofs/first_order_classics.txt` (enforced: a failing proof fails CI, so keep the PR a draft until green) and `pytest_tests/test_first_order_classics_reasons.py` (rule 5; the shape is `test_uniqueness_red_team_reasons.py`).

Seeds: `job_seeds/first_order_logic.txt` on this branch is the first 18 entries of your file: 13 valid proofs and 5 invalid twins. Copy it unchanged; the copied seeds do not count toward rule 1's size limit, your additions do. Every entry was run on master `fec7051` in `tests/testProofs` and behaves as its header says (53/53 in that suite with the file added). The seeds settle three things you need not guess. `Explosion` takes the two contradictory lines (`Explosion from 2.3.1, 2.3.2`), not their conjunction. An existential witness is declared with `Let w be an object. (Declare)` before its `Existential Elimination` line, and that line's conclusion must not mention it. Only `### then` is checked by the runner; `### if` is descriptive, so make the premise lines say what the header says.

What the five twins are refused with, for the pinned-reason test (assert substrings, plus line, rule and category `pl.CATEGORY_RULE_MISMATCH`):

- #14, line `6.2`: `'ExistentialElimination' does not justify`; `the witness w occurs in a hypothesis in force`
- #15, line `3.2`: `the witness b occurs in the conclusion`
- #16, line `6`: `'ModusPonens' does not justify P(a)`
- #17, line `3`: `'UniversalInstantiation' does not justify`
- #18, line `4`: `'ExistentialIntroduction' does not justify`

#17 and #18 name only the rule; the kernel does not say why. If you think the message should say more, that is finding (d), not a reason to loosen the test.

Statements to add, in order, one proof each (each is a theorem, so each must pass):

1. From `forall x, (P(x) -> Q(x))` and `exists x, P(x)`: `exists x, Q(x)`.
2. From `forall x, (P(x) -> Q(x))`: `(forall x, P(x)) -> (forall x, Q(x))`, and `(exists x, P(x)) -> (exists x, Q(x))`.
3. From `(forall x, P(x)) or (forall x, Q(x))`: `forall x, (P(x) or Q(x))`.
4. From `exists x, forall y, R(x, y)`: `forall y, exists x, R(x, y)` (informational #35 has it; leave that one alone).
5. From `forall x, forall y, (R(x, y) -> R(y, x))` and `forall x, forall y, forall z, ((R(x, y) and R(y, z)) -> R(x, z))`: `forall x, ((exists y, R(x, y)) -> R(x, x))`.
6. For a closed formula A: from `A -> (forall x, P(x))`, `forall x, (A -> P(x))`; and from `exists x, (A and P(x))`, `A and (exists x, P(x))`, and the converse.
7. Equality: from `a = b`, `f(a) = f(b)` (Substitution); from `a = b`, `b = a`; and `exists x, x = a`.
8. Syllogisms with predicates `P`, `M`, `S`: Barbara (`forall x, (M(x) -> P(x))` and `forall x, (S(x) -> M(x))` give `forall x, (S(x) -> P(x))`), Celarent (`M(x) -> not P(x)` and `S(x) -> M(x)` give `S(x) -> not P(x)`), Darii (`forall x, (M(x) -> P(x))` and `exists x, (S(x) and M(x))` give `exists x, (S(x) and P(x))`), Ferio (`forall x, (M(x) -> not P(x))` and `exists x, (S(x) and M(x))` give `exists x, (S(x) and not P(x))`).
9. Stretch: the drinker paradox, `exists x, (D(x) -> forall y, D(y))`, with an object `a` declared. Use excluded middle on `forall y, D(y)` as informational #37 does, then cases; the second case uses the argument of seed 3.

Invalid twins to add, at least 4: the textbook fallacies, each written as its natural flawed derivation and refused for the flaw its title names. Candidates: undistributed middle (from `forall x, (P(x) -> M(x))` and `forall x, (S(x) -> M(x))`, `forall x, (S(x) -> P(x))`); denying the antecedent (from `forall x, (P(x) -> Q(x))` and `not P(a)`, `not Q(a)`); `forall x, (P(x) or Q(x))` to `(forall x, P(x)) or (forall x, Q(x))`; `exists x, P(x)` to `forall x, P(x)`; `forall y, exists x, R(x, y)` to `exists x, forall y, R(x, y)`. If the flawed step cannot be written without a naming slip, leave that fallacy out and say so in the PR: `symbol 'c' is already declared as object` is a scope slip, not the fallacy, and the kernel's universal generalization makes several of these unwritable.

Done when: at least 10 new valid proofs and 4 new invalid twins pass in CI together with the seeds, the pinned-reason test passes, and every refused valid proof or accepted fallacy has an issue. Report which.

## J17. Red-team the quantifier and scope rules

Why: J3 did this for the set-theory rules. The core rules, where an accepted bad proof matters most, have had no systematic pass of this kind. Claude audited variable capture and schema side conditions on 2026-10-14 (`todos.txt`, "Soundness audit"); this job is the other families.

Targets, all in `source/ProofLogic.py` (read only): `UniversalGeneralizationRule`, `ExistentialEliminationRule`, `ExistentialIntroductionRule`, `UniversalInstantiationRule`, `ConditionalIntroductionRule`, `ProofByContradictionRule`, `DisjunctionEliminationRule`, `LeibnizSubstitutionRule`, `ReiterationRule`, and how labels and declarations are seen from inside and outside a subproof (`LabelScope`, `DeclarationScope`).

Do: as J3. For each rule list its side conditions from its docstring, then from its code (the code is the truth). For each condition write the smallest proof that violates only that condition, as an expected-invalid case in `tests/testProofs/red_team_<rule>.txt` whose `## Invalid: <condition> — <why>` title names it, and pin each refusal in `pytest_tests/test_core_red_team_reasons.py` (rule 5; the shape is `pytest_tests/test_capture_and_schema_side_conditions.py`: the refusing line, the rule, the category). Add at least one valid near-miss per rule, titled `## Proof that`, to mark the boundary. Do not repeat the variable-capture cases or J16's twins #14 to #18.

Starting points, because accepting any of them is unsound:

- Universal generalization: the arbitrary constant occurs in a premise, in an assumption of an enclosing subproof, in a `Let ... such that:` hypothesis, in a witness line (`Let Y be such a set.`) or in an `(Axiom)` line; a `(Premise)` or `(Assumption)` line about the constant inside the subproof (refused today with "occurs in a hypothesis in force"); the last line is not an instance of the generalized body, or generalizes a different variable; the first line is not `let c be arbitrary. (Arbitrary)`.
- Existential elimination: the witness occurs in a premise, in an enclosing assumption or in the cited existential; it was declared earlier for another purpose; the assumption is not the body instantiated with the witness; the subproof's last line is not the line concluded; the cited line is not existential.
- Existential introduction and universal instantiation: a different term in different places; a line that is not an instance of the cited body; instantiating an existential line; introducing from a universal one.
- Conditional introduction and proof by contradiction: the subproof does not open with the assumption the rule needs, or end with the consequent or a contradiction; a line of the closed subproof cited from outside.
- Disjunction elimination and proof by cases: a case missing, or repeated; cases that do not cover the cited disjunction; a case block citing the other block's lines; case conclusions that differ.
- Substitution: no actual replacement; replacing a term the equality does not state; an equality between non-matching terms.
- Scope: citing a label defined later or twice, a label inside a closed subproof, a label that shadows another, `Reiteration` across a closed subproof.

If an invalid proof is accepted, that is finding (b): an issue with `Owner: Claude`, a strict xfail, and a note to the owner in the PR. If a refusal's message does not name the condition, that is finding (d).

Done when: every listed condition has its own case, none a rephrasing of another, and CI shows only the one known failing test.

## J18. Equivalence classes and partitions

Why: the owner's textbook proves these, and they need sets and relations together, which is where gaps in what can be written show. A proof you cannot write is finding (a), but compare it with the seeds first.

Where: `tests/testDiscreteMath/equivalence_classes.txt` (enforced; first line `Use discrete math.`), with the invalid twins in the same file, and `pytest_tests/test_equivalence_classes_reasons.py` (rule 5).

Seeds: `job_seeds/equivalence_classes.txt` on this branch has two proofs, run on master `fec7051` in `tests/testDiscreteMath` (35/35 with the file added). Copy them unchanged as entries 1 and 2. A class is a set made by Separation, `exists C, forall u, (In(u, C) iff (In(u, X) and R(a, u)))`, and named with `Let C be such a set. (Existence from L)`. Set-builder notation is not a term here (see "Not yet"), so do not try to write `[a]`.

Statements to add, in order:

3. If `R(a, b)` then the class of a equals the class of b (both inclusions, then `Set equality`).
4. If the class of a equals the class of b then `R(a, b)` (a is in its own class by seed 1, so a is in the class of b; then `Set property` and symmetry).
5. Two classes are equal or have no element in common: if some u is in both, then `R(a, b)`, so by 3 they are equal.
6. Every element of X lies in some class, with the class named.

Invalid twins, at least 3, refused for the intended reason: `Relation Symmetry` cited for a relation declared only reflexive and transitive; the subset proof of seed 2 with the direction of the equivalence reversed (`R(b, a)` where `R(a, b)` is needed); a subset proof that concludes membership in the class without `In(u, X)`.

Done when: the seeds, at least 4 new valid proofs and 3 invalid twins pass in CI, and every proof you could not write is an issue (rule 4) with the smallest text that shows it.

## J19. Fix the J16 and J18 review findings

Why: the owner asked Claude to review PRs #111 and #113 ([#111 review](https://github.com/axiomtutor/SyLoPy/pull/111#issuecomment-6309381566), [#113 review](https://github.com/axiomtutor/SyLoPy/pull/113#issuecomment-6309382063)). The findings are about your own files, and every text you need is already run: `job_seeds/j19_j20_cases.md` holds the entries (keys below) and the exact refusal messages. Each entry was run on master `045de51` in the suite it belongs to; with J19 and J20 applied, `tests/testProofs` passes 122/122 and `tests/testDiscreteMath` 42/42. This job edits your J16 and J18 cases, which rule 3 would otherwise forbid, and only as listed; the seeds stay byte for byte (J16 #1 to #18, J18 #1 and #2).

Where: `tests/testProofs/first_order_classics.txt`, `tests/testDiscreteMath/equivalence_classes.txt`, `pytest_tests/test_first_order_classics_reasons.py`, `pytest_tests/test_equivalence_classes_reasons.py`.

Do:

1. J16 #35 is refused for a different reason than its title: it cites the bundled premises without instantiating, and a valid Modus Tollens written the same way is refused identically. Replace its proof with `fo35` (same number and title; refused at line 3).
2. J16 #36 and #37 are refused by Universal Instantiation's generic checks, not by the fallacies they name. Keep the proofs and change each `## Invalid:` line to the one under "Retitles". In the PR, say which of the five fallacies you could not write in their natural form; the job asked for that.
3. J16 #38 restates seed #15. Replace it with `fo38` (statement 5 exactly as J16 gave it; valid) and drop its row from `_EXPECTED_REFUSALS`. Append `fo41` as #41, the valid sibling of #35. Keep #39. Optional: replace #28 with `fo28` (symmetry by Substitution rather than a `Symmetry` citation).
4. J18: add the three `### then` lines listed under "`equivalence_classes.txt`: conclusions", and replace #6 with `ec6`. In `test_all_equivalence_class_proofs_match_their_declared_validity`, assert `case.stated_conclusion is not None` for cases 3 to 6, so a malformed `### then` cannot silently switch the check off again.
5. Pins, both test files: replace the second assertion (`detail in error.detail` repeats `does not justify` for most rows) with the prefix from the message table (rule, formula and cited lines), and keep the reason fragments the table lists (J16 #14 and #15, J18 #9). Pin J16 #35 at line 3.
6. Optional: remove the uncited lines (J18 #4's line 11, #5's lines 8 and 10) and renumber; a slip shows up as a bad citation in CI.

Done when: CI shows only the known failing test and the PR says, per item, what changed. Claude then runs the J7 tool on your branch: `python3 tools/mutation_check.py job_seeds/j19_mutants.json --tests "python3 -m pytest -q -x -p no:cacheprovider pytest_tests/test_first_order_classics_reasons.py pytest_tests/test_equivalence_classes_reasons.py pytest_tests/test_core_red_team_reasons.py -k 'not refuses and not scope_keeps'"`. `MT-deny-antecedent` must be KILLED; on master it survives, because the old #35 is refused under the mutant too.

## J20. Fix the J17 review findings

Why: the owner asked Claude to review PR #112 ([review](https://github.com/axiomtutor/SyLoPy/pull/112#issuecomment-6309381845)). Claude mutated `source/ProofLogic.py` one side condition at a time (30 mutants): three survive every test, and 22 of the 25 rule-level pins assert only `does not justify`. The entries and messages are in `job_seeds/j19_j20_cases.md`, run as for J19. The edits below to your J17 files are authorized; rule 3 still covers everything else.

Where: `tests/testProofs/red_team_*.txt` and `pytest_tests/test_core_red_team_reasons.py`.

Do:

1. Add `de6` (DisjunctionElimination #6), `pbc4` and `pbc5` (ProofByContradiction #4 and its valid sibling #5), `ee6` and `ee7` (ExistentialElimination #6 and #7), `scope4` and `scope5` (Scope #4 and #5). Add rows to `REFUSALS` for `de6`, `pbc4`, `ee6` and `ee7`; `scope4` and `scope5` are refused by elaboration, so pin `case.parse_error` with the message in the table.
2. Remove duplicates. Reiteration #3 and Scope #2 are the same proof: replace Scope #2 with `scope2`, which cites the closed line by a different rule. Delete ConditionalIntroduction #4 (it is #2 and #3 at once) and its `REFUSALS` row.
3. Pins: in `test_invalid_core_rule_cases_fail_at_the_intended_line_and_rule`, replace the second assertion (`detail_fragment` is `does not justify` for 22 of 25 rows) with the prefix from the message table, and keep the reason fragments the table lists. Several cases print the same prefix, so this pins the line, rule, formula and cited lines, not the reason; reasons need kernel explanations, which are Claude's to add (the pins get upgraded then). Say so in the PR.
4. Layer pins: replace `test_sibling_case_cannot_cite_a_closed_line_from_another_case` and `test_closed_subproof_reference_is_refused_at_the_visibility_boundary` with checker-level pins and delete their parse-error branches, which never run today: DE #5 at `2.2.case2`, Scope #2 and Reiteration #3 at `3`, category `CATEGORY_BAD_REFERENCE`, the cited label in the detail.
5. Add the direct test for the witness in the cited existential (snippet in the seeds file); no test pins that condition directly today.

Done when: CI shows only the known failing test and the PR says, per item, what changed. Claude then runs the J7 tool as in J19: `DE-concl-first`, `PbC-target-pos` and `EE-outer` must be KILLED (all three survive on master).

## J24. Red-team Mutatis mutandis

Why: PR #121 added a kernel feature that repeats an argument for other names by expanding it and validating the expansion like any other line. Claude wrote 33 fixture cases and mutation-tested it, but an independent pass finds what its author did not think of, and an accepted bad proof is finding (b), the worst kind.

Read first (read only): `docs/PROOF_FILE_FORMAT.md`, "Mutatis mutandis: the same argument for other names"; the header and the 30 cases of `tests/testProofs/mutatis_mutandis.txt` and the 3 of `tests/testSetTheory/mutatis_mutandis_sets.txt` (do not repeat their cases); `pytest_tests/test_mutatis_mutandis_reasons.py` (the pinning shape); and in `source/ProofLogic.py` `_expand_mutatis_mutandis`, `_mm_align`, `_mm_blocked_line`, `_mm_counterpart` and `_transform_wlog_entry`.

Do: at least 15 new cases in `tests/testProofs/red_team_mutatis_mutandis.txt` (enforced). Each invalid case is refused for the reason its `## Invalid: <condition> — <why>` title names and has a valid twin that differs from it only in that condition. Pin each refusal (line, category, reason) in `pytest_tests/test_mutatis_mutandis_red_team_reasons.py` (rule 5). Starting points, because accepting any of them is unsound:

1. The new name is one the argument itself makes arbitrary or fresh: the arbitrary constant of a `Universal Generalization` subproof, the witness of an `Existential Elimination`, a name declared inside the argument.
2. The new name occurs in a hypothesis in force where the line stands (a premise, an enclosing assumption) that the argument's generalization or elimination needs it not to occur in.
3. The argument cites a line that mentions a replaced name only inside a bundle premise, a quantified formula or a standalone subproof; a bundle that states the needed fact for one name but the old fact for the other.
4. A hypothesis hidden in the argument: `Existence from`, a `Let ... such that` line, a declaration that states a fact, an axiom citation, at any depth and in each case block of a `Proof by Cases`.
5. Replacements that are not names or not one-to-one in the way the doc says: two names to one (accepted), one name to two, a constant to a variable or a function term, a free variable renamed, a bound variable that does not correspond, another predicate or connective, an `and` or `or` with another number of parts, `A -> B` against `B -> A`.
6. Citations: `A to B` with A after B, A not visible, A the same line as B; B a premise, a declaration or a WLOG step; three citations; a line inside a closed subproof; a line citing itself.
7. Chains and interplay: a repeat of a repeat whose names drift (a by b, then b by c); three names rotated; a repeat inside a subproof of a line outside it, and the reverse; a repeat inside a WLOG region; two repeats of the same line with different names (both must be accepted).
8. Equality and function terms: `Substitution` repeated for other names; a function term whose argument is replaced; an equation whose sides are exchanged.

If an invalid proof is accepted, that is finding (b): an issue with `Owner: Claude`, a strict xfail in your pins, and a note in the PR. If a valid proof is refused, compare it with the doc first: the repeated argument is checked like any line, a name is replaced only if it occurs in both statements, and the lines between A and B are not replayed. A message that does not say why is finding (d).

Done when: every point above has a case or a sentence in the PR saying why it cannot be written, none repeats an existing case, CI shows no failing test, and the PR lists every finding.

## J25. Where stage 1 of Mutatis mutandis stops

Why: the owner has not decided whether to extend the rule to a name replaced by a term (stage 2) or to relation and function symbols (stage 3). That decision needs examples from real proofs.

Do (read only, except the new file): go through the proofs under `tests/` and `source/testProofs/` and find places where a proof repeats an argument with other names, objects or symbols: a second inclusion that is the first with the sets exchanged, a second case of a case split, the other half of a biconditional, a lemma used twice. For each place that stage 1 can express, write the shortened proof with `Mutatis mutandis` in the new informational file `tests/setTheoryProofs/mutatis_mutandis_examples.txt`, with the file test of rule 7 in the new `pytest_tests/test_mutatis_mutandis_examples.py`. For each place it cannot, say in the PR description which of three things is missing: (i) the replaced name occurs only inside the argument, in neither statement; (ii) a name must be replaced by a term; (iii) a relation or function symbol must be replaced (name both symbols and the rules that correspond). Leave the original proofs as they are.

Done when: at least 6 proofs shortened with the rule pass in CI (if the survey finds fewer places that stage 1 can express, the PR says so and lists them), the PR description has a table of the places where it was not enough (kind, file and proof number, what is needed), and CI shows no failing test. The table is for the owner. Do not start stage 2 or 3.

## J26. Red-team Mutatis mutandis stages 2 and 3 (merged in PR #135)

Why: stages 2 and 3 let a name be replaced by a term with no variable in it, and a predicate or function symbol by another with the same number of arguments. The kernel does not trust the line: it expands it into the repeated argument and validates that like any other line, so a mistake in the matching should only ever cause a wrong refusal. An independent pass finds what the author did not think of, and an accepted bad proof is finding (b), the worst kind.

Scope correction: this is a substitution-safety issue in `Mutatis mutandis`, not a variable-swap issue for quantifier-inference rules. The earlier interpretation that connected the guard to quantifier inference was mistaken. The substitution-application path used by `Mutatis mutandis` must explicitly reject invalid or capture-causing variable substitutions rather than relying only on `_mm_align` to make such mappings unreachable. Keep the current strict binder-matching policy; do not introduce alpha-renaming or alter quantifier-inference rules to address this. This is done ([PR #134](https://github.com/axiomtutor/SyLoPy/pull/134), `_UnsafeSubstitution`). No proof text reaches the guard, because `_mm_align` refuses a replacement term with a variable in it first, so its tests call it directly (`pytest_tests/test_substitution_guard.py`); this job does not touch it.

Read first (read only): `docs/PROOF_FILE_FORMAT.md`, "Mutatis mutandis: the same argument for other names, terms and symbols"; the cases of `tests/testProofs/mutatis_mutandis.txt` (53), `tests/testProofs/red_team_mutatis_mutandis.txt` (24), `tests/testSetTheory/mutatis_mutandis_sets.txt` (5), `tests/testDiscreteMath/mutatis_mutandis_relations.txt` (5) and the two `tests/testNumberTheory/integer_closure_mutatis_mutandis*.txt` files (do not repeat any of them); `pytest_tests/test_mutatis_mutandis_reasons.py` and `pytest_tests/test_mutatis_mutandis_red_team_reasons.py` (the pinning shape); and in `source/ProofLogic.py` `_Replacement`, `_mm_align`, `_expand_mutatis_mutandis`, `_mm_blocked_line`, `_mm_counterpart`, `_mm_says`, `_transform_wlog_entry` and `_substitute_constants_in_formula`.

Do: at least 15 new cases in `tests/testProofs/red_team_mutatis_mutandis_terms_symbols.txt` (enforced), plus at most 5 each in `tests/testDiscreteMath/red_team_mutatis_mutandis_relations.txt` and `tests/testSetTheory/red_team_mutatis_mutandis_sets.txt` for the rules that read a relation's declaration or are about `In`. Each invalid case is refused for the reason its `## Invalid: <condition> — <why>` title names and has a valid twin that differs from it only in that condition. Pin each refusal (line, category, reason) in `pytest_tests/test_mutatis_mutandis_red_team_terms_symbols_reasons.py` (rule 5).

The replacement is a uniform, simultaneous substitution. It need not be idempotent or injective: a name may be replaced by a term that contains it, and two names or symbols may be replaced by one. A case is valid exactly when every step of the expanded argument, and every outside citation changed for the new names and symbols, is valid. So the job has two halves: proofs the rule must refuse, and valid controls it must accept. Give every refused case a valid twin, and write the controls as cases of their own.

Proofs the rule must refuse (accepting one is finding (b)):

1. Capture: the new term has a variable in it (one free in the line, or one that a quantifier binds where the term lands); it mentions the arbitrary constant of a `Universal Generalization` subproof, the witness of an `Existential Elimination`, or a name declared inside the argument.
2. Symbols that do not fit: a predicate replaced by a function symbol or the reverse; a symbol replaced by one with another number of arguments; `=`, a connective or a quantifier "replaced"; a symbol replaced in one place and kept in another, including inside a cited line; a compound term replaced as a whole.
3. Rules that read a declaration or are about one symbol: `Relation Reflexivity` with the new relation declared on another carrier; `Reflexivity`, `Symmetry`, `Transitivity` and `Antisymmetry` with the new relation declared with other properties, or with the property only as a premise formula; two relations exchanged when only one has the property; `Set property`, `Set equality` and the axiom citations (Pairing, Union, Power Set, Separation) with `In` replaced, or with a set name replaced by a term.
4. Citations with no counterpart: a cited line that mentions a replaced name or symbol only inside a bundle premise, a quantified formula or a closed subproof, so that no visible line says the same of the new one; a bundle that states the needed fact for one symbol and the old fact for the other; an argument that needs counterparts for a replaced name and a replaced symbol at once and has only one; `A to B` where A has no counterpart for the new symbols.

Valid controls (refusing one is finding (a), after you have compared it with the doc; state the facts each one needs):

5. Overlapping terms: a name replaced by a term that contains it (`a` by `f(a)`), and that repeated (`f(f(a))`); two names replaced by one term; `a` by `f(b)` together with `b` by `f(a)`; an identity replacement beside a real one; a term replacing a name inside an equation, a negation, a biconditional, or under a quantifier.
6. Symbols: two symbols exchanged; two replaced by one; one replaced in every place, including inside the cited lines; a name and a symbol replaced in the same line; `Symmetry`, `Transitivity`, `Antisymmetry` or `Asymmetry` replayed for a relation declared on another carrier than the set the terms are in (a relation on X is a subset of X × X, an owner decision of 2026-10-29, so these rules read only the declared property: that is accepted, not a finding; `Reflexivity`, `Irreflexivity` and `Totality` start from membership and do read the carrier).
7. Chains and interplay: a repeat of a repeat whose symbols drift (`P` by `Q`, then `Q` by `R`); a repeat for a term followed by a repeat for a symbol of its result; a repeat inside a WLOG region and inside a case block of a `Proof by Cases`; a theorem proved with a repeat and cited later by its title.

If an invalid proof is accepted, that is finding (b): an issue with `Owner: Claude`, a strict xfail in your pins, and a note in the PR. If a valid proof is refused, compare it with the doc first: the repeated argument is checked like any line, a name or symbol is replaced only if it occurs in the statement of line B, a compound term is never replaced as a whole, and the lines between A and B are not replayed. A message that does not say why is finding (d). Do not edit the cases of J24 or the earlier fixtures.

Done when: every numbered point has a case or a sentence in the PR saying why it cannot be written, every refused case has a valid twin, none repeats an existing case, CI shows no failing test, and the PR lists every finding.

## J27. Where Mutatis mutandis stops, second look (merged in PR #139)

Why: the owner had not decided whether the rule should also repeat a closed block of several lines (the first case of a proof by cases, one direction of a biconditional proved in its own subproof), or accept a counterpart line that differs only by the symmetry of `=` or `<->`. That decision needed examples from real proofs, and J25 was written before stages 2 and 3.

Do (read only, except the two new files): go through the proofs under `tests/` and `source/testProofs/` again and find places where a proof repeats an argument with other names, terms or symbols. For each place that the rule now expresses, write the shortened proof with `Mutatis mutandis` in the new informational file `tests/setTheoryProofs/mutatis_mutandis_terms_symbols_examples.txt`, with the file test of rule 7 in the new `pytest_tests/test_mutatis_mutandis_terms_symbols_examples.py`; skip a place that `tests/setTheoryProofs/mutatis_mutandis_examples.txt` already shortens. For each place it cannot express, say in the PR description which of three things is missing: (i) the repeated part is a closed block of several lines (say which kind, how many lines, whether the other block has exactly the same shape, and what is replaced); (ii) the counterpart line differs only by the symmetry of `=` or `<->` (give the two lines); (iii) the replaced name or symbol occurs only inside the argument, in neither statement. Leave the original proofs as they are.

Done when: at least 6 proofs shortened with the rule pass in CI (if the survey finds fewer places, the PR says so and lists them), the PR description has a table of the places where it was not enough (kind, file and proof number, number of lines, what is needed), and CI shows no failing test. The table is for the owner. Do not start anything the table suggests.

Result: PR #139 added six passing informational demonstration proofs adapted from existing first-order, relation, and order proof patterns, plus a focused pytest. The survey did not find six additional literal source shortenings after excluding patterns already covered in J25 and earlier set-theory examples; the PR records that distinction explicitly. It documents the remaining closed-block, equality/biconditional-symmetry, and argument-internal mapping limitations without implementing them. CI run [#1035](https://github.com/axiomtutor/SyLoPy/actions/runs/41001782871) passed on the PR head: 1,982 Python tests passed, 1 expected xfail; coverage passed; enforced fixtures 372/372 and informational fixtures 100/100 passed (472 total).


## J28. Register every elaborated declaration in ProofContext (merged in PR #142)

**Goal:** Keep the elaboration-time lexical declaration context synchronized with every declaration emitted into core entries, including declarations produced by `Existence from L` and the generic declaration-prefix path used by declaration-like premises.

**Allowed scope:** `source/ProofParser.py`, a focused new regression module under `pytest_tests/`, and this tracker. Do not edit `ProofLogic.py` or `ProofJustification.py`.

**Tests:** Verify that an existence witness and a declaration parsed from a `Premise` with `such that` are visible to a later declaration recipe that refers to them as a carrier; verify duplicate declarations are rejected during elaboration; preserve existing compound-declaration, scope, and typed-declaration behavior.

**Done when:** All declaration objects emitted by an elaborated entry are registered exactly once in the current `ProofContext`, already-registered compound-declaration objects are not re-registered, duplicate names fail at the source line, and CI passes the full test suite and enforced/informational fixture corpus.


Result: merged in PR #142; the pull request description holds its verification record.

## J29. Consolidate the legacy natural-number fixture runner (merged in PR #143)

**Goal:** Keep `source/test_runner_NatNum.py` as a compatibility command, but delegate suite execution, theory-resource configuration, reporting, and exit status to `source/validate_all_proofs.py`.

**Allowed scope:** `source/test_runner_NatNum.py`, `pytest_tests/test_import_contract.py`, and this tracker. Do not change proof semantics, fixtures, or kernel code.

**Tests:** Run the compatibility command from the same subprocess/import environment as its existing test; assert successful exit and the full natural-number suite summary.

**Done when:** The duplicate runner implementation is removed, the old command continues to validate `testProofsNat`, regression coverage verifies its result, and full CI passes.


Result: merged in PR #143; the pull request description holds its verification record.

## J30. Declaration lines must not drop or absorb text (merged in PR #146)

**Goal:** A declaration statement never loses part of what the author wrote. Three inputs are accepted today with text gone or turned into a symbol name. None of them lets the checker accept an invalid derivation (what is lost is only names and facts); each makes the author's proof fail at a later line that points nowhere near the cause. Reproduce them on master first (`pp.parse_proof_text`; the declared names are `entries[0][2][1]`, the stated formulas `entries[0][1]`):

1. `1. Let X be any set, a and b be in X. (Declaration)` declares `X` and `b` and states `In(b, X)` only; `a` is dropped. The same happens with `a and b be objects` and with a name `an`. `Let a and b be objects.`, `Let X be any set, a, b be in X.` and `Let X and Y be any set.` are right. Where to look: `a` and `an` are in `descriptor_words` of `_split_compound_declaration_items`, and `_DECL_START_RE` does not accept a name list joined by `and`, so `, a and b be in X` is read as more of the descriptor of the clause before it.
2. `1. Let X be any set. Let a be in X. (Declaration)` declares `X` only: the second sentence is dropped.
3. `1. Let X be any set, a be in X, and a = a. Let R be a relation on X. (Declaration)` declares a symbol named `a = a. Let R`: the declaration recipes in `elaborate_compound_declaration` are not given the `_IDENTIFIER_RE` check that the generic path applies to the names it declares.

Expected: (1) declares and states for both names, with `a` and `an` still articles after `be`; (2) and (3) an `ElaborationError` at the source line saying that a declaration line is one sentence, so each `Let` goes on its own line. Do not add support for several sentences on a line; nobody has decided that it should exist.

**Allowed scope:** `source/ProofParser.py`, a new `pytest_tests/test_declaration_text_is_not_dropped.py`, `parse_oracle/` cases if the oracle can express declaration statements (otherwise the pytest module carries them), and this tracker. Do not edit `ProofLogic.py`, `ProofJustification.py`, `DiscreteMath.py` or `DiscreteMathCore.py`, and do not change an existing expectation.

**Tests:** each input above, failing on master and passing after the change, pinned by (declared names, stated formulas) or by (line, message fragment); a valid twin for each that differs only in the condition the input breaks; the fixture corpus unchanged. Run `tools/mutation_check.py` on the change and give the result in the PR.

**Done when:** the three inputs behave as expected, the whole corpus (enforced and informational) gives the results it gave before, the mutation check has no survivor in the changed code (or the PR says why one is equivalent), and CI passes.


Result: merged in PR #146; the pull request description holds its verification record.


## Not yet at the original 2026-10-26 snapshot (historical; not current guidance)

At the snapshot date, these items had not yet been approved or implemented. Check the live tracker and TODO ledger before drawing any current conclusion.

`Mutatis mutandis` beyond names replaced by names (a name replaced by a term; relation or function symbols replaced); WLOG for arbitrary properties; the symbolic defining property; the Infinity follow-up in `todos.txt` §5; retiring the generic `(Axiom)` citation; declaring function symbols in proof text and set operations as terms (no design yet); new theory modules such as abstract algebra or topology. If you think of a job that is not here, put it in the live handoff as a proposal and wait.

## What Claude does meanwhile

A soundness audit of the kernel rules not covered on 2026-10-14, then the findings you file that involve the kernel, in the order filed. (Issue #75's replay defect and the case-block gap are fixed: PRs #86 and #110.) Claude reviews a job PR when you or the owner ask in the PR thread; otherwise the owner merges after CI. You do not need Claude for any job above. After the J16 to J18 reviews Claude takes the kernel side: refusal messages that say why for the rules that do not explain themselves (Universal Instantiation, Existential Introduction, Modus Ponens and Tollens, Conditional Introduction, Proof by Contradiction, Disjunction Elimination, Substitution, Reiteration, the relation rules), and a direct kernel test for Universal Generalization's nullary flag.

## Verified patterns

Both proofs below were run on master `3fbaf97` in the informational set-theory suite and pass. A nested line's label extends its enclosing line's label (`12`, `12.1`, `12.1.4`, `12.1.4.5.1`); the first line of a universal-generalization subproof is `let c be arbitrary. (Arbitrary)`.

```
# 1: There is no set of all sets
## Proof that
### then not (exists V, forall x, In(x, V)).

1. not (exists V, forall x, In(x, V)). (Proof by Contradiction from subproof below)
 1.1. exists V, forall x, In(x, V). (Assumption for contradiction)
 1.2. Let V be such a set. (Existence from 1.1)
 1.3. exists Y, forall u, (In(u, Y) iff (In(u, V) and not In(u, u))). (Separation)
 1.4. Let Y be such a set. (Existence from 1.3)
 1.5. In(Y, Y) iff (In(Y, V) and not In(Y, Y)). (Universal Instantiation from 1.4)
 1.6. In(Y, V). (Universal Instantiation from 1.2)
 1.7. In(Y, Y) -> (In(Y, V) and not In(Y, Y)). (Biconditional Elimination from 1.5)
 1.8. (In(Y, V) and not In(Y, Y)) -> In(Y, Y). (Biconditional Elimination from 1.5)
 1.9. not In(Y, Y). (Proof by Contradiction from subproof below)
  1.9.1. In(Y, Y). (Assumption for contradiction)
  1.9.2. In(Y, V) and not In(Y, Y). (Modus Ponens from 1.7, 1.9.1)
  1.9.3. not In(Y, Y). (Conjunction Elimination from 1.9.2)
  1.9.4. In(Y, Y) and not In(Y, Y). (Conjunction Introduction from 1.9.1, 1.9.3)
 1.10. In(Y, V) and not In(Y, Y). (Conjunction Introduction from 1.6, 1.9)
 1.11. In(Y, Y). (Modus Ponens from 1.8, 1.10)
 1.12. In(Y, Y) and not In(Y, Y). (Conjunction Introduction from 1.11, 1.9)


# 2: The union of two sets exists
## Proof that
### If A and B are sets
### then there exists U such that forall x, (In(x, U) iff (In(x, A) or In(x, B))).

1. A and B are sets. (Declaration)
2. Exists P, forall u, (In(u, P) iff (u = A or u = B)). (Axiom of pairing)
3. Let P be such a set. (Existence from 2)
4. Exists Y, forall u, (In(u, Y) iff (exists v, (In(v, P) and In(u, v)))). (Axiom of union)
5. Let Y be such a set. (Existence from 4)
6. A = A. (Reflexivity)
7. A = A or A = B. (Disjunction Introduction from 6)
8. In(A, P). (Set property from 3, 7)
9. B = B. (Reflexivity)
10. B = A or B = B. (Disjunction Introduction from 9)
11. In(B, P). (Set property from 3, 10)
12. forall x, (In(x, Y) iff (In(x, A) or In(x, B))). (Universal Generalization from subproof below)
begin subproof
 12.0. let c be arbitrary. (Arbitrary)
 12.1. In(c, Y) -> (In(c, A) or In(c, B)). (Conditional Introduction from subproof below)
  12.1.1. In(c, Y). (Assumption for Conditional Introduction)
  12.1.2. Exists v, (In(v, P) and In(c, v)). (Set property, 5, 12.1.1)
  12.1.3. Let v be an object. (Declare)
  12.1.4. In(c, A) or In(c, B). (Existential Elimination from 12.1.2, subproof below)
  begin subproof
   12.1.4.1. In(v, P) and In(c, v). (Assumption for Existential Elimination)
   12.1.4.2. In(v, P). (Conjunction Elimination from 12.1.4.1)
   12.1.4.3. In(c, v). (Conjunction Elimination from 12.1.4.1)
   12.1.4.4. v = A or v = B. (Set property, 3, 12.1.4.2)
   12.1.4.5. In(c, A) or In(c, B). (Proof by Cases from 12.1.4.4, subproofs below)
   begin subproof
    12.1.4.5.1. v = A. (Case)
    12.1.4.5.2. In(c, A). (Substitution from 12.1.4.5.1, 12.1.4.3)
    12.1.4.5.3. In(c, A) or In(c, B). (Disjunction Introduction from 12.1.4.5.2)
   end subproof
   begin subproof
    12.1.4.5.1. v = B. (Case)
    12.1.4.5.2. In(c, B). (Substitution from 12.1.4.5.1, 12.1.4.3)
    12.1.4.5.3. In(c, A) or In(c, B). (Disjunction Introduction from 12.1.4.5.2)
   end subproof
  end subproof
 12.2. (In(c, A) or In(c, B)) -> In(c, Y). (Conditional Introduction from subproof below)
  12.2.1. In(c, A) or In(c, B). (Assumption for Conditional Introduction)
  12.2.2. In(c, Y). (Proof by Cases from 12.2.1, subproofs below)
  begin subproof
   12.2.2.1. In(c, A). (Case)
   12.2.2.2. In(A, P) and In(c, A). (Conjunction Introduction from 8, 12.2.2.1)
   12.2.2.3. Exists v, (In(v, P) and In(c, v)). (Existential Introduction from 12.2.2.2)
   12.2.2.4. In(c, Y). (Set property, 5, 12.2.2.3)
  end subproof
  begin subproof
   12.2.2.1. In(c, B). (Case)
   12.2.2.2. In(B, P) and In(c, B). (Conjunction Introduction from 11, 12.2.2.1)
   12.2.2.3. Exists v, (In(v, P) and In(c, v)). (Existential Introduction from 12.2.2.2)
   12.2.2.4. In(c, Y). (Set property, 5, 12.2.2.3)
  end subproof
 12.3. In(c, Y) iff (In(c, A) or In(c, B)). (Biconditional Introduction from 12.1, 12.2)
end subproof
13. Exists U, forall x, (In(x, U) iff (In(x, A) or In(x, B))). (Existential Introduction from 12)
```

Pitfalls found while verifying them:

- `Let y be such a set. (Existence from L)` is rejected anywhere inside a universal-generalization subproof when the witness's property mentions the generalized constant `c`: "the generalized constant c occurs in a hypothesis in force". Witness lines stay in force for the whole proof, which is conservative by design. Use the explicit form above instead: `Let v be an object. (Declare)`, then Existential Elimination with a subproof whose first line assumes the body. Use the witness sugar only at the top level of a proof.
- `Biconditional Elimination` takes one cited line and gives one conditional per use; use it twice and then `Modus Ponens`.
- `Proof by Contradiction` from an assumption `A` concludes `not A`; from `not A` it concludes `A`. The last line of its subproof is a contradiction `P and not P`.
- `Substitution` takes the equality and the formula in either order, and only closed terms: declared objects, witnesses and an arbitrary `c`, never a bound variable.
- Cite Union and Power Set for a particular set of the proof exactly as in `tests/setTheoryProofs/union_and_power_set_theorems.txt` (binder names all different, and for Union the conjuncts in the order `In(v, S) and In(u, v)`).
- A proof whose lines all check but which never derives its stated `### then` conclusion fails with "every line validated, but the proof never derived its stated conclusion".


---

# Jobs J31–J34 (archived 2026-11-05)

### J31 — Red-team "a relation on X is a subset of X × X"

**Goal:** `Let R be a ... relation on X` now states `forall x, forall y, (R(x, y) -> (In(x, X) and In(y, X)))` as a formula of its line (owner decision of 2026-10-29). Find out whether a proof can derive more than that, or less. Read first (read only): `source/DiscreteMath.py` (`relation_subset_formula` and the recipe), `docs/PROOF_FILE_FORMAT.md` section 5 and the note on declaration lines in the Mutatis mutandis section, `tests/testDiscreteMath/relation_subset.txt` (10 cases), `pytest_tests/test_relation_subset_sugar.py`.

**Do:** at most 16 cases in the new `tests/testDiscreteMath/red_team_relation_subset.txt` (enforced). Each invalid case has a valid twin that differs from it only in the condition its title names, and is pinned by line, category and reason in the new `pytest_tests/test_red_team_relation_subset_reasons.py`, in the manner of `pytest_tests/test_mutatis_mutandis_red_team_terms_symbols_reasons.py`. Areas:

1. Scope: the formula cited after the subproof that declared the relation has ended; two sibling subproofs that declare `R` on different carriers; `R` declared again in a nested subproof on another carrier (say in the PR whether the checker accepts that, and what the formula of each line then says).
2. Names: a relation or a carrier named `x`, `y`, `u` or `v` (the bound variables are then others, see `relation_subset_formula`); the formula written with other bound variable names, or with the conjuncts swapped, is a different formula and is refused.
3. Which fact: several relations in one declaration, with the formula of the wrong one cited; membership derived in another set; a conclusion about a term that nothing relates; a term related only by a derived fact (`Relation Symmetry`, `Relation Transitivity`) rather than a declared one; a plain binary predicate (`Let P be a binary predicate`) states nothing about any set.
4. Where the carrier is declared: in the same statement, on an earlier line, in an enclosing proof, and after the relation (refused: "has not been declared yet").
5. Mutatis mutandis: an argument that cites a relation declaration, repeated for a relation on the same carrier (accepted), for a relation on another carrier (refused, `bad_reference`), and with the carrier itself replaced by another set that has its own relation declared (say in the PR whether it is accepted, and whether that is right).
6. Promotion: the fixture runner prints "was not promoted" for the proofs of `relation_subset.txt`, because their relation declarations record a carrier (`todos.txt`, item 8; promotion over declared structure is owner-gated). Check that the refusal is the same whether or not a relation rule is used in the proof, and whether the same derivation promotes, and applies to another relation, when `R` is a plain binary predicate and the formula is an explicit premise. Report what happens; change nothing.

**Allowed scope:** the two new files and this tracker. A defect is a finding, not a reason to change a test: file an issue as rule 5 says (`Owner: Claude` if the kernel is involved) and add the strict expected-failure case.

**Done when:** every invalid case is refused at its pinned line for its pinned reason, every twin is accepted, each finding has an issue, the PR description says what areas 1, 5 and 6 turned out to accept, and CI passes.

Status: PR #148 was closed without merging. This job is not active; re-queue only if the owner wants the dedicated red-team expansion resumed.

### J32 — Proofs that use the relation-subset fact

**Goal:** Show the new declaration fact in use, in the order and equivalence proofs where a membership premise was written only because `R(a, b)` did not give it.

**Do:** in the new informational file `tests/testDiscreteMath/relation_subset_examples.txt`, at least 5 proofs, each a theorem a textbook states about a relation on X for terms known only through `R`, and each using the formula (Universal Instantiation, Universal Modus Ponens, Conjunction Elimination) where the older fixtures state `a, b be in X` for no other reason. Examples: from `R(a, b)` for an equivalence relation, `R(a, a)` and `R(b, b)` with `a` and `b` declared as objects; the same for a partial order; `R(a, b)` and `R(b, c)` for a transitive relation put `c` in X; for a symmetric relation, `R(a, b)` puts `b` in X. Survey `tests/testDiscreteMath/*.txt` and `tests/setTheoryProofs/*.txt` for proofs that declare `a, b be in X` only to feed `Relation Reflexivity`, and list them in the PR with the shorter proof written for each (leave the originals as they are). Say how many of the proofs would be shorter by a rule that instantiates both variables of the formula and applies it in one step (today it takes Universal Instantiation and then Universal Modus Ponens); the owner decides whether to ask for that, and nothing here starts it.

**Allowed scope:** the new file, a file test in the new `pytest_tests/test_relation_subset_examples.py` that runs it and asserts every proof passes (as `pytest_tests/test_mutatis_mutandis_terms_symbols_examples.py` does), and this tracker.

**Done when:** at least 5 proofs pass in CI, the PR lists the older proofs that could be shortened and gives the count asked for above, and CI shows no failing test.

Status: Implemented in `tests/setTheoryProofs/relation_subset_examples.txt` and `pytest_tests/test_relation_subset_examples.py`.

### J33 — Target proofs for arbitrary-property WLOG

**Goal:** The owner approved WLOG for arbitrary properties on 2026-10-30. Today the cited disjunction must be equalities that differ in one constant (`x = a or x = b`, as in `tests/testSetTheory/unique_pairing_with_wlog.txt`). The next version will accept a disjunction whose alternatives are the chosen case with names exchanged, for example `a <= b or b <= a`, and replay the rest of the block with the names exchanged. Write the proofs you would want to be able to write before the rule exists (target files come first in this project).

**Do:** read first (read only): the WLOG parts of `docs/PROOF_FILE_FORMAT.md` and `todos.txt`, and the cases of `tests/testSetTheory/unique_pairing_with_wlog.txt` and `tests/setTheoryProofs/zfc_remaining_axioms.txt`. Then write, in the new file `tests/targets/wlog_arbitrary_properties.txt` (a new directory the fixture runner does not scan; add a two-line `tests/targets/README.md` saying so), the following in the existing syntax (`N. <the chosen disjunct>. (WLOG, M)`):

1. 8 to 12 valid target proofs, each a theorem a textbook proves "without loss of generality", each citing a disjunction that is not a list of equalities differing in one constant: two names exchanged in a relation or predicate (`a <= b or b <= a`, `P(a, b) or P(b, a)`); membership in two sets (`In(x, A) or In(x, B)`) with a conclusion symmetric in `A` and `B`; two pairs exchanged at once; three alternatives; the chosen disjunct in the middle of the disjunction.
2. 6 to 8 invalid targets, each with a valid twin that differs only in the condition its title names: a step that uses a fact about `a` that has no exchanged counterpart about `b`; a conclusion that mentions `a` but not `b`; an alternative that is not the chosen case with names exchanged (`a <= b or b < a`); an exchange that would capture a bound variable; an exchanged name that is not declared; a WLOG line whose formula is not one of the disjuncts.

To make the targets trustworthy, write for each valid target a twin with the other cases proved by hand (the same proof, no WLOG), in the new informational file `tests/setTheoryProofs/wlog_arbitrary_properties_twins.txt`. Every twin must pass today; it is the proof that the replay the target relies on is a real proof. Add `pytest_tests/test_wlog_arbitrary_properties_twins.py`, in the manner of `pytest_tests/test_mutatis_mutandis_terms_symbols_examples.py`, asserting that every twin passes.

**Allowed scope:** the three new files, the new test, and this tracker. Do not edit source files. If a target already passes, or an invalid target is accepted by the checker as it is, that is a finding: file an issue (rule 5).

**Done when:** the numbers above are met, every twin passes in CI, and the PR description says, for each target, which reading of "the rest of the block is replayed with the names exchanged" it relies on (a swap of two names, or any one-to-one renaming of names; whether symbols may be exchanged too), so the owner and Claude can choose the semantics. CI shows no failing test.

Status: Arbitrary-property WLOG implementation and focused regression coverage are complete. The standalone target/twin fixture expansion remains optional.

### J34 — Red-team "an `(Axiom)` line in set theory states nothing"

**Goal:** Set theory now lists no axiom for `(Axiom)` and closes its axiom list (`TheoryEnvironment.axioms_closed`; owner decision of 2026-10-30), so an `(Axiom)` line is refused in every set-theory proof and the four set axioms are cited by name (`Axiom of pairing`, `Axiom of union`, `Axiom of power set`, `Axiom of infinity`). A refusal says which rules of the proof justify the formula outright (`cite it by name instead: (...)`). Find out whether an `(Axiom)` line can still be accepted in set theory, or whether the pointer can be wrong. Read first (read only): `pytest_tests/test_closed_axiom_list.py`, `tests/testSetTheory/axioms_cited_by_name.txt`, section 8 of `docs/PROOF_FILE_FORMAT.md`, and the comments on `ProofValidator.axioms_closed` and `ProofValidator._cited_by_name` in `source/ProofLogic.py`.

**Do:** at most 12 cases in the new `tests/testSetTheory/red_team_closed_axiom_list.txt` (enforced). Each invalid case has a valid twin that differs from it only in the condition its title names, and is pinned by line, category and reason in the new `pytest_tests/test_red_team_closed_axiom_list_reasons.py`, in the manner of `pytest_tests/test_mutatis_mutandis_red_team_terms_symbols_reasons.py`. Areas:

1. Where the line is: inside a subproof, in a `Proof by Cases` case, in a WLOG case block and in the suffix that WLOG replays, and in an argument that `Mutatis mutandis` repeats (an `(Axiom)` line is a hypothesis, so the repetition must be refused; say what the message is).
2. Disguises: an axiom written with other bound-variable names, with the conjuncts or disjuncts swapped, with set-builder or enumeration sugar that elaborates to the axiom's formula, and an instance of an axiom (Union or Power Set at a declared set) cited with `(Axiom)`. Each is refused; say what the pointer says.
3. The pointer: a formula that one rule justifies is pointed to it, and following the pointer is accepted; a formula that two rules justify names both, once each; a formula that a promoted theorem states names the theorem's title; a formula that nothing justifies has no pointer.
4. Combined theories: in the default environment a number-theory axiom is still cited with `(Axiom)` and a set axiom is not; a proof checked with `check_proof_text(text, axioms=[F])` accepts `(Axiom)` for `F` and for nothing else.
5. Promotion: a theorem proved from axioms cited by name requires rules, not axioms (`required_rules`, `required_axioms` empty); it cannot be cited in a proof that does not allow those rules. Report what happens; change nothing.

**Allowed scope:** the two new files and this tracker. A defect is a finding, not a reason to change a test: file an issue as rule 5 says (`Owner: Claude`, since the kernel is involved) and add the strict expected-failure case.

**Done when:** every invalid case is refused at its pinned line for its pinned reason, every twin is accepted, each finding has an issue, the PR description says what areas 1 and 5 turned out to accept, and CI passes.

Status: Closed-axiom implementation and focused regression coverage are complete. The standalone red-team fixture expansion remains optional.

---

# Jobs J36–J46 (merged jobs, archived 2026-12-03)

The specifications below left the live tracker after their jobs merged: J36, J37, J39,
J41 and J43 to J46. J38, J40 and J42 were retired by the owner on 2026-12-04 and follow
them, under a heading of their own.
The text is as it stood in the tracker; the only addition is a "Disposition" line
under each job's status. The documentation cleanup of 2026-12-01 had cut the J36
entry and the queue header from the tracker, leaving a fragment of J36 behind; both
are restored here from commit 1707e46, the last tracker before that cleanup.
References to `todos.txt` items and questions ("item 8(d)", "question 5", "The plan")
use the numbering of `todos.txt` before its rewrite of 2026-12-01 and no longer point at
anything; `git show 1707e46:todos.txt` shows what they meant.

### Active queue: set theory (the tracker's header as of 2026-11-26)

Owner direction of 2026-11-05: set theory is the priority until it is fully
functional. J36–J43 follow the owner's decisions of 2026-11-09 about definitions,
which [PR #167](https://github.com/axiomtutor/SyLoPy/pull/167) implements:

- A set has a defining property, and its elements are the objects that satisfy it.
  `x is in A union B` is a statement of its own, the atom `In(x, Union(A, B))`;
  that it is `x is in A or x is in B` is what `Definition of union` says, and a proof
  cites that to get there. Every membership phrase, set displays included, is to be
  such an atom (J37 now, displays later).
- A definition checks that the thing exists, names it, and adds no axiom. #167 adds
  `source/Definitions.py`, the facility, and three set definitions: `Definition of
  union`, `Definition of intersection`, `Definition of power set`. Each is an entry of
  `SET_DEFINITIONS` in `source/SetTheory.py`, made by `set_definition(title, symbol,
  parameters, defining_property, evidence)`. The evidence is an axiom rule (`ByRule`)
  or a proof from the axioms (`ByProof`); the facility reads off what it has to show,
  that some set has exactly those members, and checks it. Adding an entry declares its
  symbol, makes `(Definition of …)` citable and gives the proof its sentence; no other
  file has to change. Read the docstring of `source/Definitions.py`, the section
  "Definitions of the declared set operations" of `source/SetTheory.py` and
  `pytest_tests/test_set_operation_definitions.py` first.
- The ordered pair will be `{{a}, {a, b}}` with readable syntax. The abstract `Pair`
  and `CartesianProduct` are declared and not defined until then.
- Symbols (`∈`, `∪`, `∀`, …) are accepted as input by the owner (J41).

The "Today" entries were produced by running `pp.parse_formula` and the checker at
commit 742d2d3 of #167; re-run a row before relying on it and report any that no
longer holds.

Queue state (2026-11-26): J36, J37, J41, J43, J44, J45 and J46 are merged (see Completed jobs); no ChatGPT
pull request is open. Left: J39, and J38, J42 and J40, which the owner holds until the corpus
decides whether the set operations are defined in the corpus or in Python (`todos.txt`, The
plan, part 3 and question 4), because they add definitions to the Python module. The owner
directed on 2026-11-21 that the corpus (`SetTheoryCorpus/`) is developed first.

Dependencies: every job needs #167 merged, because its fixtures cite the definitions
(it has). J36, J41, J43, J44, J45 and J46 need nothing else. J37, J38 and J39 need J36.
J42 needs J38, and J40 needs J38 and J39. J38 and J42 both change the tests that pin
the list of definitions, so they must not run together, and J44, J45 and J46 change the
same declaration code and recipes, so they must not run together either. Start the jobs
that are unblocked in this order, within the limit of three open PRs: J39, J38, J42,
J40 (J38, J42 and J40 are on hold, above). A job starts only after the PR that adds it has
merged, as below.

### J36 — Nested set-operation terms

**Goal:** A set-operation term may contain other terms, so that the laws of set
algebra can be written in proof text. `try_parse_set_term` (`source/SetTheory.py`;
the set theory's `term_parsers` entry, also called by every set phrase) reads only a
bare name, `∅` or `the empty set`, `X union Y`, `X intersection Y`, `X cross Y`,
`the power set of X` and `pair(x, y)`, all with bare names as operands.

| Surface text | Today | Reads |
| --- | --- | --- |
| `x is in A union B union C` | refused: "Unrecognized formula syntax" | `In(x, Union(Union(A, B), C))` |
| `x is in (A union B) intersection C` | refused | `In(x, Intersection(Union(A, B), C))` |
| `A union (B union C) = (A union B) union C` | refused: "Unrecognized term syntax" | `Union(A, Union(B, C)) = Union(Union(A, B), C)` |
| `x is in the power set of (A union B)` | refused | `In(x, PowerSet(Union(A, B)))` |
| `x is in Union(A, B)` | refused, although `In(x, Union(A, B))` is accepted | `In(x, Union(A, B))` |
| `x is in f(A union B)` | refused | `In(x, f(Union(A, B)))` |
| `x is in A union B intersection C` | refused, as above | refused, with "parenthes" in the message |
| `x is in A cross B cross C` | refused, as above | refused, with "parenthes" in the message |

**Decisions already made** (do not reopen; if one cannot work, report it as a
finding):

1. An operand is a name, `∅` or `the empty set`, a parenthesised set term,
   `the power set of <operand>`, or a function application `f(t1, ..., tn)` whose
   arguments the ordinary term parser reads (so `Union(A, B)` and `f(A)` are set terms
   in phrases too). The existing `pair(x, y)` reading, for bare names only, stays
   exactly as it is: the abstract `Pair` is going away, so nothing is added for it.
2. A chain of one operation, `A union B union C` or `A intersection B intersection C`,
   reads left-nested: `Union(Union(A, B), C)`.
3. A chain that mixes operations (`A union B intersection C`), and a chain of `cross`
   with more than two operands, are refused with a message containing "parenthes".
   There is no precedence between operations. Raise `ValueError` from the term
   parser for this: a prototype showed that the message reaches the user unchanged.
4. The operators are one table, word to symbol (`union`, `intersection`, `cross`), so
   that J38 adds `setminus` with one entry. Matching stays case-insensitive. An
   operator word is not a name (`x is in union B` stays refused).
5. A name bound by an enclosing quantifier is a variable and any other name a
   constant, as `_name_term` does today. No existing reading, oracle expectation or
   fixture changes.

**Allowed scope:** `source/SetTheory.py` (the term parser, not the rules); new
`parse_oracle/set_operations_nested.txt`, `pytest_tests/test_set_operation_nesting.py`
and enforced fixture `tests/testSetTheory/set_operation_terms_nested.txt`; the
set-operation paragraph of `docs/PROOF_FILE_FORMAT.md`; the nesting caveat in
`todos.txt`. Not `source/ProofLogic.py` or `source/ProofJustification.py`.

**Tests:** an oracle case for every row above (the reading written first, in plain
logic); one each for a chain of `intersection`, a nested term under a bound variable
(`forall x, x is in (A union B) intersection C`) and a nested term inside a larger
formula (`P(x) and x is in A union (B intersection C)`); `expect: REJECT` for a mixed
chain, a `cross` chain, an unbalanced parenthesis, `()` and `x is in A union`. The
pytest module also checks that both refusal messages contain "parenthes". The fixture
has at least four valid proofs that apply the definitions of #167 to nested terms
(union is associative, as two subset proofs; a three-fold union unfolded; a member of
the power set of a union; an intersection of a union) and four invalid ones, each
refused by a definition rule and not by a parse error. Run `tools/mutation_check.py`
over the new parser code and report mutants made and survivors.

**Done when:** every row reads as stated; the refusals carry the stated message; the
tests above pass; `./run_tests.sh` and `./run_tests.sh --suite extended` pass on
Python 3.12 and 3.13; the PR report is as rule 3 below requires (the tested commit,
the CI run, the totals); the later jobs say "the PR report is as for J36" for this. If
this one passes about 400 changed lines, send the fixture as a second PR.

Status: queued; unblocked (#167 has merged); not started.

Disposition (archived 2026-12-03): merged, PR #187 (2026-11-25).

### J37 — Every membership phrase is a membership

**Goal:** Today the membership phrases are a ragged grid, and a few of them read as a
disjunction or a conjunction. The owner has decided that every membership phrase is
the atom `In(x, T)` (or its negation), and the corpus note in
`SetTheoryCorpus/Chapter1_Axioms.txt` says that "in" and "contains" mean member, not
subset. Below, `S` is a set term of J36 other than the two English forms, `U` is
`the union of A and B` and `I` is `the intersection of A and B`. "ok" is accepted
today and reads `In(x, T)` (negated for the "not" phrases); "ok*" is accepted today
but reads as the disjunction (for `U` and for `belongs to A union B`) or as the
conjunction (for `I`), negated for a "not" phrase; "add" is refused today.

| Phrase (`x …`) | `S` | `A union B` | `A intersection B` | `U` | `I` |
| --- | --- | --- | --- | --- | --- |
| `is in` | ok | ok | ok | ok* | add |
| `is not in` | ok | ok | ok | add | ok* |
| `belongs to` | add | ok* | add | add | ok* |
| `does not belong to` | ok | ok | ok | add | add |
| `is an element of` | ok | ok | ok | add | add |
| `is not an element of`, `is a member of`, `is not a member of` | add | add | add | add | add |
| `T contains x` | add | add | add | add | add |
| `T does not contain x` | ok | ok | ok | add | add |

**Decisions already made:**

1. After this job every cell is accepted and reads `In(x, T)` or `not In(x, T)`, with
   `U` as the term `Union(A, B)` and `I` as `Intersection(A, B)`. The phrases never
   read as a disjunction or a conjunction; that is what `Definition of union` and
   `Definition of intersection` are for. `T contains x` is the membership `In(x, T)`
   (set first, as "contains" is), so `A contains B` reads `In(B, A)`.
2. The phrases are one table of (phrase, polarity, order) applied to any set term of
   J36, not one regular expression per cell, so that the grid cannot become ragged
   again. `the union of X and Y` and `the intersection of X and Y` become terms
   (`Union(X, Y)`, `Intersection(X, Y)`, operands names or parenthesised terms), so
   they are recognised wherever a set term is. A phrase that contains one is still
   protected from the connective grammar as `find_set_operation_spans` does today:
   `x is in the union of A and B and y is in C` is a conjunction of two memberships.
3. The identity phrases read as equations (the owner, on #168): `A is the union of
   B and C` is `A = Union(B, C)`, and `A is the intersection of B and C` is
   `A = Intersection(B, C)` (the owner gave the union; the intersection has the same
   shape, so it follows the same rule). They no longer read as the characterization
   `forall u, (In(u, A) iff (In(u, B) or In(u, C)))`; a proof gets that from
   `Definition of union` and the equation. Not changed: `the union of A and B is
   empty`, `the intersection of A and B is nonempty` and the disjointness phrases keep
   their readings (they are not identity phrases), and `A contains exactly a and b`
   stays the display sugar.
4. `A set-in B` reads as `A subseteq B`, `A set-contains B` as `B subseteq A`, and
   `A not set-in B`, `A not set-contains B` negate them, wherever `subseteq` is
   accepted today (the owner's corpus spelling). A bare `A in B` is not a subset.
5. Still refused: `x lies in A`, `A has x as an element`. Symbols (`∈`) are J41.

**Allowed scope:** `source/SetTheory.py` (the membership phrase parsers, the
identity-phrase branch that reads `X is the union of Y and Z`, and span protection);
`parse_oracle/set_operations_phrases.txt`, only the seven cases
`j4-union-membership`, `j4-union-membership-nested`, `j4-intersection-membership`,
`j4-intersection-membership-negated`, `j4-union-nested-consequence`,
`j4-union-defines-set` and `j4-intersection-defines-set`, whose expected readings
change as decided (the owner's decision is the authority for this exception to
rule 4; the `why` of the last two says "contains exactly the elements", which stops
being the reading, so rewrite it), and the last sentence of the `why` of
`definition-term-union-membership`, which says the change is planned; new
`parse_oracle/set_membership_wordings.txt`, `pytest_tests/test_membership_wordings.py`
and enforced fixture `tests/testSetTheory/membership_wordings.txt`;
`docs/PROOF_FILE_FORMAT.md`; `todos.txt` (item 8a). No enforced fixture or pytest
module uses the old readings (checked at 742d2d3); if one turns out to, report it.

**Tests:** an oracle case for every "add" and "ok*" cell and for `contains`,
`set-in` and `set-contains`. The pytest module enumerates the whole grid (every
phrase, both orders, every operand kind including nested terms and function
applications) against formulas built from `fl` and `st` independently of the parser,
and checks that the two identity phrases of decision 3 read as the equations (with
nested operands too), that the other phrases it lists keep their readings, and that
the refusals of decision 5 are unchanged. The fixture
has one subset proof, one proof by cases that cites `Definition of union` to get from
`x is in the union of A and B` to the disjunction, and two invalid proofs, one of
which takes the disjunction without the definition (refused at that line).

**Done when:** all cells behave as decided, and the two identity phrases read as
equations; the seven oracle expectations (five membership, two identity) are the only
ones changed; both suites pass on Python 3.12 and 3.13; the PR report is as for J36.

Status: queued; needs J36 (#167 has merged); not started.

Disposition (archived 2026-12-03): merged, PR #198 (2026-11-26).

### J39 — Laws of set algebra, batch 1: union and intersection

**Goal:** The standard laws as proofs, each a promoted theorem that later proofs in
the same file cite by its title. One enforced multi-proof file,
`tests/testSetTheory/set_algebra_laws.txt`, using only the definitions of #167,
`Set property`, `Set equality`, subset proofs and the ordinary rules, with each law
stated in the surface syntax (nested terms from J36) and memberships written with
`is in` and `is not in`:

- `A intersection B = B intersection A`;
- `A union (B union C) = (A union B) union C` and the same for intersection;
- `A union A = A` and `A intersection A = A`;
- `A union EmptySet = A` and `A intersection EmptySet = EmptySet`;
- both distributive laws;
- both absorption laws, `A union (A intersection B) = A` and
  `A intersection (A union B) = A`;
- `A subseteq B` iff `A union B = B`, and `A subseteq B` iff
  `A intersection B = A`.

A law whose proof needs another cites it by title (distributivity needs
commutativity, for example) rather than repeating the argument.

**Findings:** if a law cannot be proved because of a checker limitation, do not weaken
it and do not leave a failing proof: file the focused issue that rule 5 asks for
(smallest proof, exact message), leave that law out and list it in the PR. One
limitation is known: Conjunction Introduction takes exactly two lines, so a flat
`P and Q and R` cannot be derived (item 9 of Remaining work in `todos.txt`); nest the
conjunction, `(P and Q) and R`, in the proof of a law.

**Allowed scope:** the new fixture, a new `pytest_tests/test_set_algebra_laws.py` that
asserts the exact list of titles and that every proof passes, and a short list of the
laws in `docs/PROOF_FILE_FORMAT.md`. No edits to `source/`.

**Tests:** besides the valid proofs, one invalid proof for each of these false laws,
refused at the step that would need the false fact and not for a parse, declaration or
scope reason: `A union (B intersection C) = (A union B) intersection C`,
`A intersection (B union C) = (A intersection B) union C`,
`A union B = A intersection B`, and `A subseteq B` iff `A union B = A`.

**Done when:** every listed law is a passing enforced proof under its own title, or a
finding with its issue; the pytest module asserts the titles; the invalid proofs are
refused as described; both suites pass on Python 3.12 and 3.13; the PR report is as
for J36.

Status: implemented in PR #209; pending review. J36 is merged; J37 is not needed
because these laws use only `is in` and `is not in`.

Disposition (archived 2026-12-03): merged, PR #209 (2026-12-01).

### J41 — Symbols as input

**Goal:** A proof may be written with the usual symbols, each read as the word form it
stands for, so that every reading, rule and message that exists for the words applies
unchanged. The owner accepted this on 2026-11-09. Measured at 742d2d3, every symbol
below is refused today ("Unrecognized formula syntax") except `↔`, which is already
read (as is `∅`, which stays as it is); `a != b` and `a ≠ b` are refused and have no
ASCII equivalent yet.

| Written | Read as | From |
| --- | --- | --- |
| `P ∧ Q`, `P ∨ Q`, `¬P` | `P and Q`, `P or Q`, `not P` | base logic |
| `P → Q`, `P ↔ Q` | `P -> Q`, `P <-> Q` | base logic |
| `∀x, P(x)` and `∀x P(x)`; `∃x, P(x)` | `forall x, P(x)`; `exists x, P(x)` | base logic |
| `∀x ∈ A, P(x)`; `∃x ∈ A, P(x)` | `forall x in A, P(x)`; `exists x in A, P(x)` | set theory |
| `a ≠ b` and `a != b` | `not (a = b)` | base logic |
| `x ∈ A`, `x ∉ A` | `x is in A`, `x is not in A` | set theory |
| `A ⊆ B` | `A subseteq B` | set theory |
| `A ∪ B`, `A ∩ B`, `A × B` | `A union B`, `A intersection B`, `A cross B` | set theory |
| `A ∖ B` (U+2216) | `A setminus B` | set theory, when J38 has merged |

**Decisions already made:**

1. The symbols are a notation table that belongs to the theory environment (a new
   field of `TheoryEnvironment`, merged like `term_parsers`): the base logic holds the
   logical symbols, set theory the set symbols, and a later module adds its own. If two
   theories in one environment give one symbol different readings, assembling the
   environment is an error that names both (`×` will want to mean something else in
   number theory).
2. The rewriting is textual, once, on the text of a formula before any other parsing,
   at the entry that proof lines and `parse_formula` share. Each replacement is padded
   with spaces, so `x∈A` and `¬P(x)∧Q(x)` work. The bounded forms are written out first
   (`∈` directly after a quantified variable becomes `in`: `forall x is in A, P(x)` is
   refused today). The connectives keep the precedence the words have, which is the
   standard one (checked: `not P and Q` reads `(not P) and Q`).
3. `a ≠ b` and `a != b` are new syntax in the formula grammar next to `=`: they read
   `not (a = b)`. This is the only grammar change in the job.
4. Left refused, because they are ambiguous or not wanted yet: `⊂`, `⊊`, `⊃`, `⊇`, and
   every symbol not in the table (such as `⊕`, `≤`, `∣`, `ℕ`), with today's refusal.
   Number theory stays paused, so it gets no table now.
5. Error messages may quote the text after rewriting.

**Allowed scope:** `source/ProofElaboration.py` (the field and its merge),
`source/ProofParser.py` and `source/ProofParserPolicy.py` (the call of the rewrite and
the `≠` grammar), `source/SetTheory.py` and the base environment (the tables), a new
`source/Notation.py` if it helps; new `parse_oracle/unicode_symbols.txt`,
`pytest_tests/test_unicode_symbols.py` and enforced fixture
`tests/testSetTheory/unicode_symbols.txt`; the section on symbols in
`docs/PROOF_FILE_FORMAT.md`; item 8(f) of `todos.txt`. Not kernel files.

**Tests:** one oracle case per row (line and nested context; `expect` written in the
word form); the pytest module parses every row and its word form and compares them
with `pl._alpha_eq`, also with no spaces, with a symbol next to a word (`x ∈ A and
P(x)`), inside a quantifier body and in a nested formula; a test that two theories with
different readings of one symbol fail to merge and that the same reading twice does
not; refusal tests for `⊂`, `⊕` and an unterminated `∀`. The fixture has three valid
proofs written only with symbols (a bounded-quantifier proof, `A ⊆ A ∪ B`, a De Morgan
step) and two invalid ones; a test checks that each fixture proof, rewritten back to
words, parses to the same entries. Run `tools/mutation_check.py` over the rewriting.

**Done when:** every row reads as its word form in line and nested context and in a
fixture proof; the merge conflict is an error; no existing reading changes; both suites
pass on Python 3.12 and 3.13; the PR report is as for J36. If J38 has not merged, leave
`∖` out and add it with J38 (whichever merges second adds the entry).

Status: queued; unblocked (#167 has merged); not started.

Disposition (archived 2026-12-03): merged, PR #190 (2026-11-25).

### J43 — Red-team the definition facility

**Goal:** Try to break `source/Definitions.py` and the three set definitions the way J3,
J17, J24 and J26 broke other rules: adversarial proofs and unit probes aimed at (i) a
citation accepted that should be refused, (ii) a sentence accepted as a definition that
is not one, (iii) a definition that adds an axiom (a sentence about old symbols that is
provable only with the definition), and (iv) a refusal with a wrong or missing reason.

Cover each class with at least one probe, and report the classes in which nothing was
found:

1. Citation forms: sentences near a definition (operands swapped, an extra conjunct,
   another quantifier order, vacuous `forall`s), bound-variable clashes (names `Y`,
   `Y_1`, `u`, `w` as constants, variables and function arguments), a cited line, a
   citation for something that is not a sentence.
2. Capture: terms that contain the bound variable of the power set's subset clause.
3. Promotion and titles: a theorem that cites a definition, promoted and cited later; a
   theorem titled like a definition. Known: the rule wins and the theorem cannot be
   cited under that title (`# 1: Definition of union` with a trivial proof, then
   `(Definition of union)` cited for the theorem's statement is refused), which is
   safe but a trap; pin the behaviour and recommend, do not fix.
4. `Mutatis mutandis`: repeating a line that cites a definition, with symbols or names
   replaced. Known: `Intersection` to `Union`, `In` to a predicate `R` and `Union` to a
   declared `f` are refused by the rule, and other terms in place of the names are
   accepted; cover the rest (a name replaced by a term that contains a bound name, two
   names exchanged, a range of lines).
5. `WLOG` replay and proofs by cases over a line that cites a definition.
6. Evidence: a theory without the axiom the evidence needs, a `ByProof` that cites the
   definition it is evidence for, a proof with a premise, a declaration that adds a
   fact or a witness line that is a hypothesis, a claim derived below the top level.
7. Declarations: declaring a defined symbol again as a function, relation, constant or
   object, at the top level and inside a subproof, and under another spelling of the
   name.
8. The derived existence claim (`Definition.existence_claim()`): toy definitions built
   as in `pytest_tests/test_definitions.py` whose sentence would be an axiom in
   disguise (a symbol defined by a property no set bounds, a function defined by an
   equation that has no unique solution, a sentence in which the defined symbol also
   appears in the definiens).

Known limitations, do not report: a definition whose evidence or sentence uses another
defined symbol is not supported yet, and a proof file cannot define a symbol (item 8 of
`todos.txt`).

**Allowed scope:** new `pytest_tests/test_definition_red_team.py` and enforced fixture
`tests/testSetTheory/definition_red_team.txt` (each invalid proof says its reason in
its `## Invalid:` line). No edits to `source/`.

**Findings:** a defect is a finding, not a reason to weaken a probe: file the issue
rule 5 asks for with `Owner: Claude` (it is mine), and add a strict expected-failure
test for an invalid proof that is accepted.

**Done when:** every class has probes in the fixture or the pytest module; every
refusal asserts its reason, not only the refusal; the PR lists the classes with their
numbers of probes and what each found; both suites pass on Python 3.12 and 3.13; the
PR report is as for J36.

Status: queued; unblocked (#167 has merged); not started.

Disposition (archived 2026-12-03): merged, PRs #191 and #193 (2026-11-25) and #195 (2026-11-26).

### J44 — Declaration or formula: decide by what follows `are` ([#169](https://github.com/axiomtutor/SyLoPy/issues/169))

**Goal:** A premise line, or a clause of a compound `Let`, of the shape
`NAME and NAME are ...` is a declaration or a formula according to what follows `are`,
decided by a rule. Today one word list decides it: `_looks_like_disjointness_formula`
(`source/ProofParser.py`, made for #151) is asked by the plain `X and Y are ...`
declaration step, by `_text_after_is_declaration_start` and by the split of a
coordinated `Let` body. Any other word after `are` is read as a descriptor, so the
clause declares the two names. The owner's decision (comment on #169, 2026-11-23:
"Decide s declaration by what follows `are`.", read as "a declaration") makes it a rule.

| Text | Today | Reads |
| --- | --- | --- |
| `A and B are equal.` after `Let A, B be sets.` | refused: "symbol 'A' is already declared as object" | `A = B` |
| `A and B are not equal.`, `A and B are different.`, `A and B are distinct.` | the same | `not (A = B)` |
| `A and B are equal.` with `A` and `B` not declared | accepted as a declaration of two objects described as "equal", which states no formula | `A = B`, refused as `A = B. (Premise)` is: "constant 'A' is used but has not been declared" |
| `Let A and B be sets, and A and B are equal.` | refused: "symbol 'A' is already declared as object" | the declaration, then the premise `A = B` (as `are disjoint` is read there today) |
| `A and B are disjoint.`, `A and B are not disjoint.`, `A is disjoint from B.` | formulas, since #151 | unchanged, by the rule and not by the list |
| `A and B are sets.`, `A and B are integers.`, `A and B are relations on X.` | declarations | unchanged |

The "Today" entries were produced by running the checker at master `6d91cef`; re-run a
row before relying on it and report any that no longer holds.

**Decisions already made** (do not reopen; if one cannot work, report it as a finding):

1. The rule: what follows `are` decides. The clause is a formula when a formula parser
   of the base logic or of an active theory reads the whole text, and a declaration
   otherwise, as today. A descriptor that nothing reads stays an ordinary typed object
   (`A and B are integers.`, `Let a be an integer.`).
2. The words belong to the theory that owns them. `equal`, `not equal`, `different` and
   `distinct` are equality's, so the base logic's; `disjoint` is set theory's, whose
   phrase patterns already exist and stay there. No list of such words remains in
   `source/ProofParser.py`: `_looks_like_disjointness_formula` goes away, and its three
   users ask the rule.
3. A text that a recipe reads as a declaration and a formula parser reads as a formula
   is a finding, not a choice made silently. None is known.
4. Not in this job: `A is equal to B` and `A equals B`, which are refused today with
   "Unrecognized formula syntax" (the safe direction). Phrases for them are a separate
   request.

**Allowed scope:** `source/ProofParser.py` (the decision, and the base phrases for
equality); `source/SetTheory.py` only so that `disjoint` is read through the rule; the
paragraph of `docs/PROOF_FILE_FORMAT.md` on premises and declarations; the entry for
#169 in `todos.txt`; new `pytest_tests/test_declaration_or_formula.py` and enforced
fixture `tests/testSetTheory/premises_that_are_formulas.txt`. Not `source/ProofLogic.py`
or `source/ProofJustification.py`.

**Tests:** the parse oracle calls the line parsers directly and cannot see this step,
so the cases are at the proof-line level: every row through `pp.parse_proof_text` (the
justification kind, the formula's `repr` and the declarations, as
`pytest_tests/test_compound_declarations.py` does for `disjoint`), and the refusal of
the undeclared row pinned by line, category and message through
`validate_all_proofs.run_multi_proof_file`. The symbolic twin of each reading (`A = B`,
`not (A = B)`) gives the same entry; the existing `disjoint` cases are unchanged; `are`
followed by a descriptor that nothing reads still declares. The fixture has at least
four valid proofs (each reading as a premise after `Let A, B be sets.`, and one in a
compound `Let`) and four invalid ones, each refused for its reason and not for a parse
or declaration error (for example `A = B` claimed from `A and B are different.`). Run
`tools/mutation_check.py` over the new decision code and report mutants made and
survivors.

**Done when:** every row reads as stated; the refusal carries the stated message; no
list of formula words remains in `source/ProofParser.py` (say how you checked); the
tests above pass; `./run_tests.sh` and `./run_tests.sh --suite extended` pass on Python
3.12 and 3.13; the PR report is as for J36.

Status: implemented in the project worktree; the owner approved the direction on
2026-11-23; unblocked; pending normal review and merge.

Disposition (archived 2026-12-03): merged, PRs #188 and #189 (2026-11-25).

### J45 — Declaration phrases that give the name its kind ([#170](https://github.com/axiomtutor/SyLoPy/issues/170))

**Goal:** Three natural declaration phrases declare the name as a plain `object`, so the
first line that uses it as a statement, a relation or a function is refused by the
kernel's kind check: accurate, but at the use, and without saying that the phrase is the
cause. Give each the kind its working sibling gets. The first row matters most:
propositional logic is the base of every theory, and `Let P be a proposition.` is the
first thing a new user writes.

| Declaration | Later line | Today | Reads |
| --- | --- | --- | --- |
| `Let P be a proposition.` (also `Let P, Q be propositions.`, `a statement`, `statements`, `a propositional variable`, `propositional variables`) | `P or not P. (Premise)` | "symbol 'P' is declared as object, but is used as a proposition" | `P` is a 0-ary predicate, as `Let P be a predicate.` makes it (`docs/PROOF_FILE_FORMAT.md`) |
| `Let X be any set, R be a strict order on X, a, b be in X.` | `R(a, b). (Premise)` | "symbol 'R' is declared as object, but is used as a predicate" | a relation on X with carrier X, as `a strict partial order on X` is read today (`strict order` is another spelling of it) |
| `Let A, B be any set, f be a bijection from A to B, a be in A.` | `f(a) = f(a). (Reflexivity)` | "symbol 'f' is declared as object, but is used as a function" | the typed bijection that `f: A -> B be a bijection` makes |

The "Today" entries were produced by running the checker at master `6d91cef`; re-run a
row before relying on it and report any that no longer holds.

**Decisions already made** (owner, comment on #170, 2026-11-23: "Agreed", to the
suggested direction of the issue; do not reopen):

1. Recipes, not special cases: `proposition`, `statement` and `propositional variable`,
   singular and plural, among the base declaration recipes; `strict order` beside
   `partial order` and `total order` (`RelationDeclarationRecipe` in
   `source/DiscreteMath.py`, or wherever `strict partial order` is registered); and
   `bijection from A to B` beside the typed-bijection recipe (`BijectionDeclarationRecipe`
   in `source/SetTheory.py`).
2. A descriptor that no recipe knows stays an ordinary typed object: `Let a be an
   integer.` keeps working. This job does not refuse unknown descriptors.
3. What the working siblings state does not change, and nothing is renamed. (What the
   corpus's `partial ordering` means is the owner's open question 5 in `todos.txt`.)

**Allowed scope:** the recipes named above and the code they register through;
`docs/PROOF_FILE_FORMAT.md` (the declaration phrases); the entry for #170 in
`todos.txt`; new `pytest_tests/test_declaration_phrase_kinds.py` and enforced fixtures
`tests/testProofs/proposition_declarations.txt` (the base logic) and
`tests/testSetTheory/declaration_phrase_kinds.txt`. Not `source/ProofLogic.py` or
`source/ProofJustification.py`.

**Tests:** every row through `pp.parse_proof_text` (the declared kind and arity, and the
facts the line states) and through the full pipeline; each new spelling gives the same
declarations as its working sibling (`predicate`, `strict partial order`, the
`f: A -> B` form); `Let a be an integer.` still declares an object. The fixtures have
valid proofs that use each name as the kind it was declared (a statement in `P or not P`
and in a proof by cases, a relation `R(a, b)`, a function `f(a)`) and invalid ones, each
refused for its reason and not for a declaration error (a proposition applied to an
argument; a relation used as a term). Run `tools/mutation_check.py` over the new recipe
code and report mutants made and survivors.

**Done when:** every row reads as stated and the siblings are unchanged; the tests above
pass; `./run_tests.sh` and `./run_tests.sh --suite extended` pass on Python 3.12 and
3.13; the PR report is as for J36.

Status: implemented in the project worktree; the owner agreed on 2026-11-23;
unblocked; pending the repository's normal branch and review workflow.

Disposition (archived 2026-12-03): merged, PR #186 (2026-11-25).

### J46 — Declarations that state their facts: `nonempty`, `family of subsets`, plural `finite` ([#171](https://github.com/axiomtutor/SyLoPy/issues/171), [#181](https://github.com/axiomtutor/SyLoPy/issues/181))

**Goal:** A declaration that says something states it, as J30 made membership
declarations do. Today the first three rows below state no formula, so a proof must
restate what its own declaration said and is refused with a message ("cites ['1'],
which is not defined or not in scope") that does not point at the declaration; and the
plural forms of the finite and infinite declarations state nothing, although the singular
states its fact.

| Declaration | Today | States |
| --- | --- | --- |
| `Let A be a nonempty set.` | no formula | `exists u, In(u, A)` (so that `Existence from 1` opens it) |
| `Let A, B be nonempty sets.` | no formula | the same for each name |
| `Let F be a family of subsets of A.` | no formula | `forall S, (In(S, F) -> S subseteq A)` |
| `Let A, B be finite sets.`, `Let A and B be finite sets.` | no formula | `Finite(A)` and `Finite(B)` |
| `Let A, B be infinite sets.` | no formula | `Infinite(A)` and `Infinite(B)` |
| `Let A, B be finite sets of cardinality 3.` | no formula | `Finite(A)` and `Cardinality(A, 3)`, and the same for `B` |

The singular `finite set`, `infinite set` and `finite set of cardinality n` declarations
state `Finite(A)`, `Infinite(A)` and `[Finite(A), Cardinality(A, n)]` today and do not
change. The "Today" entries were produced at master `6d91cef`; re-run a row before
relying on it and report any that no longer holds.

**Decisions already made** (do not reopen; if one cannot work, report it as a finding):

1. `nonempty` and `family of subsets` state their facts (owner, comment on #171,
   2026-11-23: "Confirmed.", to the request of the issue). The plural forms of a
   descriptor that states its fact in the singular state it for each name; that is
   #181 and needs no decision.
2. A clause with several names states the facts of each, as `Let a, b be in X.` states
   `[In(a, X), In(b, X)]`; a declaration of several clauses states the facts of every
   clause.
3. The two proofs of #171 are accepted: `exists u, In(u, A)` and
   `forall S, (In(S, F) -> S subseteq A)`, each by `Reiteration from 1`. If the kernel's
   `Reiteration` needs the names of bound variables to be those of the issue, state the
   facts with `u` and `S`, and report it.
4. Not in this job: the typed function `f: X -> Y` (the third item of #171; how a
   function is represented in set theory is the owner's open question 7 in `todos.txt`),
   and `a partition of A` and `a set of sets`, which #171 says are in the same state and
   about which the owner has not been asked. Report in the PR what each of the three
   states today, and change nothing.

**Allowed scope:** `source/SetTheory.py` (`FiniteInfiniteSetDeclarationRecipe`, which
already loops over the names of a clause, and the new recipes), and the clause parser in
`source/ProofParser.py` only as far as the plural descriptors need it to reach a recipe;
`docs/PROOF_FILE_FORMAT.md` (the declaration phrases); the entries for #171 and #181 in
`todos.txt`; new `pytest_tests/test_declaration_facts.py` and enforced fixture
`tests/testSetTheory/declaration_facts.txt`. Not `source/ProofLogic.py` or
`source/ProofJustification.py`.

**Tests:** every row through `pp.parse_proof_text` (the formulas the line states), with
its singular or sibling twin; the two proofs of #171 and the proof of #181 through the
full pipeline; a declaration with several clauses (`Let A, B be sets, C be a nonempty
set.`). The fixture has at least four valid proofs that use the stated facts (an element
of a nonempty set named by `Existence from 1`; a member of a family used as a subset;
`Finite(B)` for the second name of a plural declaration) and four invalid ones, each
refused for its reason and not for a parse error (`exists u, In(u, B)` from
`Let A be a nonempty set.`; `A` nonempty from `Let A be a set.`; `Finite(B)` from
`Let A be a finite set, B be a set.`). Run `tools/mutation_check.py` over the new recipe
code and report mutants made and survivors.

**Done when:** every row states what it says; the three declarations that #171 leaves
open are reported and unchanged; the tests above pass; `./run_tests.sh` and
`./run_tests.sh --suite extended` pass on Python 3.12 and 3.13; the PR report is as for
J36.

Status: implemented in the project worktree; the owner confirmed `nonempty` and
`family of subsets` on 2026-11-23; unblocked; pending normal review and merge.

Disposition (archived 2026-12-03): merged, PRs #196 and #199 (2026-11-26).

# Jobs J38, J40 and J42 (retired by the owner, archived 2026-12-04)

The owner retired these three jobs on 2026-12-04, without any of them having started: set
operations belong in the corpus (`todos.txt`, Owner decisions, 2026-12-01), and these jobs put
their definitions in a Python module. The text is as it stood in the tracker under "Held
jobs"; the only additions are a "Disposition" line under each job's status and the changes
in the paragraph that introduced the held jobs, which follows.

These jobs were held from 2026-12-01 until the owner retired them. The owner decided on
2026-12-01 that set operations belong in the corpus ([todos.txt](../../todos.txt), Owner
decisions). J38 and J42 add their definitions to a Python module, and J40 needs J38.
Their text is kept as it was written, with these notes:

- "As for J36" and "as for J39" refer to the specifications above in this file. The rule
  for a PR report is in [AGENT_COLLABORATION.md](../../AGENT_COLLABORATION.md), "Reporting".
- #203 split `source/SetTheory.py`. `try_parse_set_term` and `SET_DEFINITIONS` are now in
  `source/NaiveSetTheory.py`, the axiom rules (`SeparationSchemaRule`, `PairingAxiomRule`)
  are in `source/ZFC.py`, and `SetTheory.py` only re-exports. A path below that names
  `SetTheory.py` means the file that now holds the code.
- A retired job is not restarted; work of this kind is specified afresh, as corpus entries.

### J38 — Set difference

**Goal:** Define the relative difference `Difference(A, B)` with the definition
facility. Today `x is in A setminus B` and `x is in Difference(A, B)` are refused
(there is no such symbol), and a difference exists only as the theorem "The difference
of two sets exists" (proof 4 of the informational
`tests/setTheoryProofs/set_operation_foundations.txt`), so `A setminus B subseteq A`
or De Morgan's laws cannot be stated in a proof.

**Decisions already made:**

1. One new entry in `SET_DEFINITIONS`: `set_definition("Definition of difference",
   "Difference", ("A", "B"), <In(u, A) and not In(u, B)>, ByRule(SeparationSchemaRule()))`.
   Checked in a scratch copy at 742d2d3: the facility accepts this evidence, and the
   claim it derives is `exists Y, forall u, (In(u, Y) iff (In(u, A) and not In(u, B)))`.
   The entry declares `Difference`, registers the rule and makes
   `(Definition of difference)` citable; this job adds no rule class and does not touch
   `source/ProofJustification.py`.
2. Surface: `A setminus B` (one entry in the operator table of J36, so it nests) and
   `Difference(A, B)`. Not `minus` (integer subtraction will want it, as `cross` is not
   `times`), not `\`, and no complement: an absolute complement needs a universe and ZF
   has none. The complement of B in A is `A setminus B`.

**Allowed scope:** `source/SetTheory.py` (the entry and the operator-table entry);
`pytest_tests/test_set_operation_definitions.py`: add an `Operation` for the difference
(and its entry in `NEAR_MISSES` and `SYMBOLS_OF_THE_DEFINITIONS`), so that its generic
parametrised tests cover the new definition, and update the tests that pin the exact
list of definitions on purpose, so that adding one is a decision:
`test_set_theory_defines_the_union_the_intersection_and_the_power_set`,
`test_each_definition_is_the_sentence_that_says_which_objects_are_members`,
`test_each_definition_shows_that_there_is_a_set_with_exactly_those_members`,
`test_the_evidence_for_each_definition_is_an_axiom_or_a_proof_from_the_axioms` (it
unpacks exactly three) and
`test_the_product_and_the_ordered_pair_are_declared_and_have_no_definition_yet`; new
`parse_oracle/set_difference.txt`, `pytest_tests/test_set_difference.py`, enforced
fixture `tests/testSetTheory/set_difference_definition.txt`; the definitions table in
`docs/PROOF_FILE_FORMAT.md`; `todos.txt`.

**Tests:** the generic tests accept the sentence with and without `forall`, in both
biconditional orders, for any terms, and refuse a cited line. Add near misses for the
difference (each its own test): `or` for `and`, `not` on the first operand, the
operands swapped, one direction only, and a true sentence that is not the definition
(`In(x, Difference(A, B)) iff (not In(x, B) and In(x, A))`). Also the oracle cases for
`A setminus B` and `Difference(A, B)` in phrases, and a test that a proof cannot
declare `Difference` again. The fixture has at least five valid proofs (the
definition in each accepted form, `A setminus B subseteq A`, `A setminus A = EmptySet`,
a promoted theorem reused by title) and ten invalid ones, each refused by the
definition rule. Run `tools/mutation_check.py` over the new code.

**Done when:** `x is in A setminus B` reads `In(x, Difference(A, B))`; the rule accepts
and refuses as listed; every invalid fixture proof is refused by the definition rule;
both suites pass on Python 3.12 and 3.13; the PR report is as for J36.

Status: queued; needs J36 (#167 has merged); not started. Held: the owner decided on
2026-12-01 that set operations belong in the corpus (`todos.txt`, Owner decisions);
whether this job is retired or re-specified for the corpus has not been decided.

Disposition (archived 2026-12-04): retired by the owner on 2026-12-04, never started. Set
operations belong in the corpus (owner, 2026-12-01), so a difference, if wanted, is
defined there. No code, test or fixture was written for this job.

### J40 — Laws of set algebra, batch 2: difference and power set

**Goal:** The same, appended to `tests/testSetTheory/set_algebra_laws.txt` (the
numbering continues, so that these proofs can cite the laws of J39 by title) and to the
title list of `pytest_tests/test_set_algebra_laws.py`, for:

- `A setminus B subseteq A`; `A setminus A = EmptySet`; `A setminus EmptySet = A`;
- De Morgan's laws: `A setminus (B union C) = (A setminus B) intersection
  (A setminus C)` and `A setminus (B intersection C) = (A setminus B) union
  (A setminus C)`;
- `A setminus (A setminus B) = A intersection B`;
- `A subseteq B` implies `PowerSet(A) subseteq PowerSet(B)`, and
  `PowerSet(A intersection B) = PowerSet(A) intersection PowerSet(B)`.

Laws of the product wait until `CartesianProduct` has a definition (see Planned).

**Allowed scope, tests, findings and done when:** as for J39, with the false laws
`A setminus (B setminus C) = (A setminus B) setminus C`,
`PowerSet(A union B) = PowerSet(A) union PowerSet(B)`, and `A subseteq B` implies
`PowerSet(B) subseteq PowerSet(A)` as the invalid proofs.

Status: queued; needs J38 and J39 (#167 has merged; J39 has merged, #209); not started.
Held with J38 (see there).

Disposition (archived 2026-12-04): retired by the owner on 2026-12-04 with J38, on which it
depended; never started. The laws of the difference and the power set are, if wanted,
theorems of the corpus.

### J42 — The singleton and the unordered pair

**Goal:** Define the singleton `{a}` and the unordered pair `{a, b}` as sets, with the
Axiom of pairing behind them: `Singleton(a)` and `UnorderedPair(a, b)`. They are the
first two steps to the ordered pair `{{a}, {a, b}}`, which is the owner's decision for
`(a, b)`. This job gives them meaning and nothing more; `{a}` and `{a, b}` as terms
come later (see Planned).

**Decisions already made:**

1. `set_definition("Definition of unordered pair", "UnorderedPair", ("a", "b"),
   <u = a or u = b>, ByRule(PairingAxiomRule()))`. Checked in a scratch copy at
   742d2d3: the facility accepts this evidence.
2. `set_definition("Definition of singleton", "Singleton", ("a",), <u = a>,
   ByProof(SINGLETON_EXISTENCE_PROOF))`. `PairingAxiomRule` refuses the claim
   `exists Y, forall u, (In(u, Y) iff u = a)` (checked), so the evidence is a proof
   from Pairing with `b := a`. The facility accepted this proof (checked); use it as it
   is. It is also the first proof of the new fixture (the theorem is its last line,
   `exists Y, forall x, (In(x, Y) iff x = a)`), and a test pins that the evidence is that
   proof, as `test_the_evidence_for_the_union_is_the_proof_that_the_union_of_two_sets_exists`
   does for the union:

```text
1. Let a be any set. (Declaration)
2. Exists P, forall u, (In(u, P) iff (u = a or u = a)). (Axiom of pairing)
3. Let P be such a set. (Existence from 2)
4. forall x, (In(x, P) iff x = a). (Universal Generalization from subproof below)
begin subproof
 4.0. let c be arbitrary. (Arbitrary)
 4.1. In(c, P) -> c = a. (Conditional Introduction from subproof below)
  4.1.1. In(c, P). (Assumption for Conditional Introduction)
  4.1.2. c = a or c = a. (Set property, 3, 4.1.1)
  4.1.3. c = a. (Proof by Cases from 4.1.2, subproofs below)
  begin subproof
   4.1.3.1. c = a. (Case)
  end subproof
  begin subproof
   4.1.3.1. c = a. (Case)
  end subproof
 4.2. c = a -> In(c, P). (Conditional Introduction from subproof below)
  4.2.1. c = a. (Assumption for Conditional Introduction)
  4.2.2. c = a or c = a. (Disjunction Introduction from 4.2.1)
  4.2.3. In(c, P). (Set property, 3, 4.2.2)
 4.3. In(c, P) iff c = a. (Biconditional Introduction from 4.1, 4.2)
end subproof
5. Exists Y, forall x, (In(x, Y) iff x = a). (Existential Introduction from 4)
```

3. Both go in `SET_DEFINITIONS`. There is no new surface syntax: `Singleton(a)` and
   `UnorderedPair(a, b)` are ordinary function terms. `Pair` and `pair(...)` are not
   touched. The owner approved the names on #168 (2026-11-17: "Your names are good.").

**Allowed scope:** `source/SetTheory.py` (the two entries and the proof text);
`pytest_tests/test_set_operation_definitions.py`: `Operation` entries for both (with
`NEAR_MISSES` and `SYMBOLS_OF_THE_DEFINITIONS`) and the tests that pin the list of
definitions, which J38 names (by now they list four definitions); new
`pytest_tests/test_singleton_and_pair.py`, enforced fixture
`tests/testSetTheory/singleton_and_pair_definitions.txt`; the definitions table in
`docs/PROOF_FILE_FORMAT.md`; `todos.txt` (Current known gaps).

**Tests:** as for J38: the generic tests cover the sentences, and near misses are added
(the pair's sentence with `and`; the singleton's with `or`; the second element dropped;
operands swapped for the pair). The fixture has at least six valid proofs
(`a is in Singleton(a)`; `x is in UnorderedPair(a, b)` implies `x = a or x = b`;
`Singleton(a) = UnorderedPair(a, a)`; `UnorderedPair(a, b) = UnorderedPair(b, a)`;
`Singleton(a) subseteq UnorderedPair(a, b)`; `Union(Singleton(a), Singleton(b)) =
UnorderedPair(a, b)`) and six invalid ones, among them `Singleton(a) = Singleton(b)`
for constants with no premise, `a is in Singleton(b)` and
`UnorderedPair(a, b) = Singleton(a)`. Mutation-check the new code.

**Done when:** both definitions are citable by title and refuse what the tests list; the
fixture proofs pass and fail as stated; both suites pass on Python 3.12 and 3.13; the PR
report is as for J36.

Status: queued; needs J38 (#167 has merged; both change the tests that pin the list of
definitions); not started. Held with J38 (see there).

Disposition (archived 2026-12-04): retired by the owner on 2026-12-04 with J38; never started.
The items under Planned in the tracker that waited on J42 now wait on corpus entries.
