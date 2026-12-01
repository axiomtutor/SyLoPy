# Delegated Job Tracker

Stable rules are in [AGENT_COLLABORATION.md](AGENT_COLLABORATION.md).
Current status and owner decisions are in [todos.txt](todos.txt). Historical
task specifications remain in [docs/archive/JOBS_FOR_CHATGPT_ARCHIVE.md](docs/archive/JOBS_FOR_CHATGPT_ARCHIVE.md).

## Live queue

No delegated job is currently active.

- J36-J37 and J39-J46: disposition and merge status are recorded in
  [todos.txt](todos.txt).
- J38, J40, and J42 remain on hold until the owner decides whether set
  operations are defined in the Python modules or in the set-theory corpus.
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
| J41 | Unicode symbol notation |
| J43 | Core red-team coverage |
| J44 | Declaration-vs-formula dispatch |
| J45 | Typed declaration recipes |
| J46 | Declaration facts |

PR reports and implementation details belong in the merged PR and the current
status ledger, not in this live queue.
