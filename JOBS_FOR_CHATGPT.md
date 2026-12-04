# Delegated Job Tracker

Stable rules are in [AGENT_COLLABORATION.md](AGENT_COLLABORATION.md).
Current status and owner decisions are in [todos.txt](todos.txt). Historical
task specifications remain in [docs/archive/JOBS_FOR_CHATGPT_ARCHIVE.md](docs/archive/JOBS_FOR_CHATGPT_ARCHIVE.md).

## Live queue

No delegated job is currently active.

- J36, J37, J39, J41 and J43-J46 have merged. Their specifications are in
  [the archive](docs/archive/JOBS_FOR_CHATGPT_ARCHIVE.md), and the Completion record
  below lists them.
- J38, J40, and J42 are held (see Held jobs below). The owner decided on 2026-12-01 that
  set operations belong in the corpus ([todos.txt](todos.txt), Owner decisions); J38 and
  J42 add their definitions to a Python module, and J40 needs J38. Whether they are
  retired or re-specified has not been decided.
- J35 (number theory) is deferred while set theory remains the priority.
- J1-J34 and completed J16-J20 specifications are historical; do not restart
  them unless the owner re-queues the work.

## Starting a job

The owner creates or authorizes the task. A job must have:

1. an observable goal and allowed file scope;
2. focused tests or fixtures;
3. an explicit "done" condition;
4. owner decisions resolved before implementation begins.

ChatGPT starts only after the owner merges the job entry. Claude reviews and
rechecks implementation. The owner alone merges pull requests.

## Completion record

The following jobs have merged and are no longer live work:

| Jobs | Area |
| --- | --- |
| J36 | Nested set-operation terms |
| J37 | Unified membership phrases |
| J39 | Union and intersection laws |
| J41 | Unicode symbol notation |
| J43 | Core red-team coverage |
| J44 | Declaration-vs-formula dispatch |
| J45 | Typed declaration recipes |
| J46 | Declaration facts |

## Held jobs

These jobs are not authorized to start. The owner decided on 2026-12-01 that set
operations belong in the corpus ([todos.txt](todos.txt), Owner decisions). J38 and J42
add their definitions to a Python module, and J40 needs J38; whether they are retired
or re-specified for the corpus has not been decided. Their text is kept as it was
written, with these notes:

- "As for J36" and "as for J39" refer to the specifications in
  [the archive](docs/archive/JOBS_FOR_CHATGPT_ARCHIVE.md). The rule for a PR report is in
  [AGENT_COLLABORATION.md](AGENT_COLLABORATION.md), "Reporting".
- #203 split `source/SetTheory.py`. `try_parse_set_term` and `SET_DEFINITIONS` are now in
  `source/NaiveSetTheory.py`, the axiom rules (`SeparationSchemaRule`, `PairingAxiomRule`)
  are in `source/ZFC.py`, and `SetTheory.py` only re-exports. A path below that names
  `SetTheory.py` means the file that now holds the code.
- A held job is re-specified before it starts.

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

### Planned, not yet specified

Each waits for the jobs named, and is specified when they have merged:

- **Set displays as terms** (after J37 and J42): `{a}` and `{a, b}` read
  `Singleton(a)` and `UnorderedPair(a, b)`, so that `x is in {a, b}` is the atom
  `In(x, UnorderedPair(a, b))` and no longer `x = a or x = b`, and `Y = {a, b}` reads
  `Y = UnorderedPair(a, b)`. Three or more elements and the builders
  `{u in X: P(u)}` need a decision first (nested unions of singletons; a binder term,
  which is a kernel change).
- **The ordered pair** (after J42): `(a, b)` reads `{{a}, {a, b}}`, the theorem
  `(a, b) = (c, d) iff a = c and b = d` is proved, and the abstract `Pair` and
  `pair(...)` go away.
- **The Cartesian product**: the facility must first allow evidence and sentences that
  use earlier definitions (`todos.txt`, Development plan, step 3; mine), and the ordered pair must
  exist. Then `A cross B` is defined by Separation over a power set, and its laws are
  added to the library of J39 and J40.
- **Owner questions, not jobs:** see Open owner questions and Owner decisions in
  `todos.txt`. A proof file that defines a symbol of its own, and what the declaration
  of a typed function states, are listed there under Current known gaps.

## Deferred queue

Set theory is the current development priority until it is fully functional.
J35 remains in this file with its full specification, but is paused during that
work. Do not begin it unless the owner changes the priority or explicitly
re-queues it.

Start a job only after the pull request that adds it has merged, so the
instructions and implementation can be read together. Do not resume completed
or archived tasks unless the owner re-queues them.

### J35 — Basic divisibility identity proofs

**Goal:** Add checked proof examples for four elementary divisibility facts using only the
integer laws already present in `source/NumberTheory.py`:

1. If `Int(a)`, then `a|a`.
2. If `Int(a)`, then `One|a`.
3. If `Int(a)`, then `a|Zero`.
4. If `Int(a)` and `a|b`, then `a|Neg(b)`.

These correspond to the four candidates in [issue #98](https://github.com/axiomtutor/SyLoPy/issues/98).
The missing laws listed there are now present in `INT_AXIOMS`: left/right multiplicative
identity, left/right zero annihilation, and compatibility of multiplication with additive
inversion. This job is proof coverage only; it does not authorize new axioms.

**Do:** add one enforced fixture, `tests/testNumberTheory/divisibility_basic_properties.txt`,
with one proof for each result, and a focused runner test
`pytest_tests/test_divisibility_basic_properties.py` that asserts all four proofs pass.
Use the existing integer axioms and ordinary inference rules, making the witnesses explicit.
The final proof should obtain `Neg(b)` with witness `Neg(m)` from a witness `m` for
`a|b`.

**Allowed scope:** the new fixture, the new focused pytest module, and this tracker.
Do not edit `source/NumberTheory.py`, alter existing fixtures, add axioms, or change
the meaning of divisibility. A failure that reveals a checker defect is a finding; do
not weaken the proof or tests to hide it.

**Done when:** all four proofs pass under the fixture runner; the focused pytest test
asserts the exact four proof numbers and reports any failure; the default CI suite and
all proof-fixture suites pass; and the PR confirms no production code or existing
expectations changed.

Status: Deferred by owner direction of 2026-11-05 while set theory is the
current development priority. The full job specification and proof-only scope
are retained unchanged. No pull request has been opened for it. A ChatGPT branch,
`chatgpt/j35-divisibility-basic-identities` (two commits of 2026-11-03; 89 commits
behind master on 2026-11-22), holds the two files named above; it has never been
reviewed or run by Claude, and nobody touches it. Resume only when the owner changes
the priority or explicitly re-queues J35.

## Recent dispositions

- **J31:** PR #148 closed without merge; the dedicated red-team expansion is not active.
- **J32:** relation-subset examples and their focused runner are implemented.
- **J33:** arbitrary-property WLOG implementation and focused coverage are complete; optional standalone target/twin fixtures remain.
- **J34:** closed-axiom implementation and focused coverage are complete; optional standalone red-team fixtures remain.

Original specifications and their final dispositions are preserved in the archive.

## Completed jobs

Merged, by job and PR number (titles are in the archive and in each PR): J0 #87, J1 #88, J2 #89, J3 #90, J4 #91, J5 #92, J6 #97, J7 #99, J8 #100, J9 #101, J16 #111, J17 #112, J18 #113, J19 #114, J20 #115, J21 #117, J22 #118, J23 #119, J24 #123, J25 #124, J26 #135, J27 #139, J28 #142, J29 #143, J30 #146, J36 #187, J37 #198, J39 #209, J41 #190, J43 #191/#193/#195, J44 #188/#189, J45 #186, J46 #196/#199 (2026-11-25 and 26; J39 on 2026-12-01).

## Rules for new jobs

The rules for jobs (what a job states, branch and PR size, CI reporting, kernel ownership, findings, and when a job is complete) are in `AGENT_COLLABORATION.md`, which is the single place they are kept. In short: add an explicit job here before starting delegated work; the owner merges; `source/ProofLogic.py` and `source/ProofJustification.py` are not edited by ChatGPT; a job is complete only after its PR is merged and the status table above is updated.

Historical note: this tracker replaces the former long-form queue. Archived job text is retained for provenance, but current repository guidance and explicit owner decisions take precedence.

## Current project infrastructure

- The default CI/local project run is named `default`; it runs the standard
  Python tests and all proof fixture suites.
- The slower audit/adversarial tests are named `extended`; they are not run by
  `./run_tests.sh` unless `--suite extended`, `--suite all`, or the compatibility
  flag `--extended` is requested.
- There are currently no active pytest `xfail` tests or strict expected-failure
  cases. Standalone J33/J34 fixture expansion remains optional coverage work
  rather than an unresolved correctness blocker.
