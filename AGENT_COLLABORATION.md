# Agent Collaboration

This guide is the working agreement for the owner and contributing agents.

## Document roles

- [todos.txt](todos.txt): current status, owner decisions, and open questions.
- [JOBS_FOR_CHATGPT.md](JOBS_FOR_CHATGPT.md): active delegated work.
- [PROJECT_STATE.md](PROJECT_STATE.md): source map and verification commands.
- [ARCHITECTURE_STATUS.md](ARCHITECTURE_STATUS.md): architecture contract.
- [docs/PROOF_FILE_FORMAT.md](docs/PROOF_FILE_FORMAT.md): public proof syntax.
- [docs/archive/JOBS_FOR_CHATGPT_ARCHIVE.md](docs/archive/JOBS_FOR_CHATGPT_ARCHIVE.md):
  historical specifications, not current authorization.
- [CHATGPT_FEEDBACK.md](CHATGPT_FEEDBACK.md): review feedback for ChatGPT.

## Authority

The owner sets priorities and decides mathematical meaning. The owner also
merges pull requests. Agents may review and implement, but may not merge or
approve work.

Claude owns kernel and soundness design. ChatGPT implements parser, theory,
fixture, test, documentation, and maintenance work within an approved job.
The owner may authorize another agent for kernel work on a specific task.

## Starting work

Before editing:

1. Read current status and open decisions in [todos.txt](todos.txt).
2. Inspect the current branch, open pull requests, and relevant issues.
3. Read only the architecture or syntax sections affected by the change.
4. Do not infer authority from an old proposal or archived job.
5. Ask the owner about mathematical ambiguity. Give options and a recommendation.

## Change rules

- Keep the pipeline: proof text -> surface AST -> elaboration -> core entries ->
  `ProofLogic` validation.
- Preserve the boundary between `ProofContext` elaboration scope and kernel
  `LabelScope`/`DeclarationScope`.
- Prefer theory-local syntax and lowering to existing core forms.
- Make the smallest complete change; keep unrelated cleanup in a separate PR.
- Never weaken or edit a test to make an implementation pass.
- Update documentation that becomes false in the same change.
- Add a negative case with a valid control when changing parsing or validation.
- Do not change `source/ProofLogic.py` or `source/ProofJustification.py`
  unless Claude owns or the owner explicitly authorizes the work.

## Pull-request workflow

1. Branch from current `master`.
2. Open a draft PR early.
3. Keep the PR single-purpose.
4. Add focused tests that would fail under a plausible wrong implementation.
5. Run the narrow tests, then the relevant project suite.
6. Report the exact commit, CI run, and test/proof totals.
7. Identify any CI, platform, or extended-suite check that was not run.
8. Ask for review with a numbered list of concrete questions or concerns.

Reviews are comments, not merges or approvals. Findings are answered commit by
commit or by a reproducible counterexample.

## Test and fixture discipline

- Pin formulas, rule names, cited lines, and refusal reasons.
- Test the public proof path, not only an internal helper.
- Use `parse_oracle/` for independent parser expectations.
- Put proof fixtures in the enforced suite unless they are explicitly
  informational.
- Never use plain `xfail` or skips to hide a known checker defect.
- For an invalid proof the checker wrongly accepts, add a strict
  expected-failure test tied to the finding.
- Mutants belong in PR descriptions only after they are tested against the
  relevant suite.

## Reporting

A PR description should state:

- what behavior changes and why;
- which tests or proof fixtures were added;
- what each test pins;
- exact local and CI verification results;
- checks not run;
- owner decisions still needed.

Do not quote totals that were not present in the checked log.
