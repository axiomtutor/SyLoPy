# Delegated Job Tracker

Stable rules are in [AGENT_COLLABORATION.md](AGENT_COLLABORATION.md).
Current status and owner decisions are in [todos.txt](todos.txt). Historical
task specifications remain in [docs/archive/JOBS_FOR_CHATGPT_ARCHIVE.md](docs/archive/JOBS_FOR_CHATGPT_ARCHIVE.md).

## Live queue

No delegated job is currently active.

- J36, J37, J39, J41 and J43-J46 have merged. Their specifications are in
  [the archive](docs/archive/JOBS_FOR_CHATGPT_ARCHIVE.md), and the Completion record
  below lists them.
- J38, J40 and J42 were retired by the owner on 2026-12-04, without being started. The
  owner decided on 2026-12-01 that set operations belong in the corpus
  ([todos.txt](todos.txt), Owner decisions), and these jobs put their definitions in a
  Python module. Their specifications are in
  [the archive](docs/archive/JOBS_FOR_CHATGPT_ARCHIVE.md).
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

Retired by the owner on 2026-12-04, never started (set operations belong in the corpus):

| Jobs | Area |
| --- | --- |
| J38 | Set difference |
| J40 | Laws of set algebra, batch 2 |
| J42 | The singleton and the unordered pair |

## Planned, not yet specified

Each waits for the jobs or corpus entries it names, and is specified when they exist:

- **Set displays as terms** (after J37, and after the corpus defines the singleton and the
  unordered pair; J42 is retired): `{a}` and `{a, b}` read
  `Singleton(a)` and `UnorderedPair(a, b)`, so that `x is in {a, b}` is the atom
  `In(x, UnorderedPair(a, b))` and no longer `x = a or x = b`, and `Y = {a, b}` reads
  `Y = UnorderedPair(a, b)`. Three or more elements and the builders
  `{u in X: P(u)}` need a decision first (nested unions of singletons; a binder term,
  which is a kernel change).
- **The ordered pair** (after the corpus defines the singleton and the unordered pair;
  J42 is retired): `(a, b)` reads `{{a}, {a, b}}`, the theorem
  `(a, b) = (c, d) iff a = c and b = d` is proved, and the abstract `Pair` and
  `pair(...)` go away.
- **The Cartesian product**: the facility must first allow evidence and sentences that
  use earlier definitions (`todos.txt`, Development plan, step 3; mine), and the ordered pair must
  exist. Then `A cross B` is defined by Separation over a power set, and its laws are
  added to the laws of J39 (`tests/testSetTheory/set_algebra_laws.txt`).
- **Difference, the singleton, the unordered pair and their laws** (the content of the
  retired J38, J40 and J42): written in the corpus, as definitions with existence proofs
  and theorems, once the owner has decided who writes corpus entries (`todos.txt`, Open
  owner questions, question 1). The specifications in
  [the archive](docs/archive/JOBS_FOR_CHATGPT_ARCHIVE.md) keep the sentences, the
  evidence that the definition facility accepted, and the laws and counterexamples that
  were listed.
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
- **J38, J40 and J42:** retired by the owner on 2026-12-04, never started: set operations belong in the
  corpus (`todos.txt`, Owner decisions, 2026-12-01). Their specifications are in the archive.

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
