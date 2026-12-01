# AGENTS.md

Shared language and ground rules for the Python Code Factory. Read this before touching the repo. Humans and agents use the same terms.

## What this project is

A factory that turns GitHub issues into reviewed pull requests for the run tracker repo. A dispatcher claims labeled issues, a worker model implements each one in an isolated git worktree, and a deterministic gate decides pass or fail. Failures loop to a different fixer model. Anything unresolved within the caps goes to a human. A human always reviews and merges.

This repo is the Python factory only. TypeScript and design factories come later and will reuse the same orchestrator with different config, prompts, and gate commands, so keep the core generic.

## Glossary

|Term|Meaning|
|---|---|
|**Factory**|This system: dispatcher, planner, loop controller, gate runner, and supporting code|
|**Target repo**|The repo the factory works on (the run tracker). Not this repo|
|**Issue**|A GitHub issue written from the agent task template|
|**Queue**|Open issues labeled `agent:ready` and `python`|
|**Dispatcher**|The poll loop that claims the oldest queued issue, within the concurrency cap|
|**Claim**|Moving an issue to `agent:in-progress` and commenting a run ID. Idempotent|
|**Run**|One end-to-end attempt to resolve one issue. Has a SQLite run record|
|**Worktree**|The isolated git worktree and branch (`agent/issue-<n>`) for a run|
|**Worker**|The model tier that implements the issue first|
|**Fixer**|The different model tier that repairs gate failures after the worker's attempts are used|
|**Attempt**|One model invocation that ends in a commit or a failure to commit. Capped at N for the worker and M for the fixer|
|**Escalation**|Handing a failing run from the worker to the fixer|
|**Gate**|The single deterministic check: ruff, mypy, pytest, and the test-integrity check. Exit 0 means pass|
|**Failure summary**|Gate output trimmed to the failing tests and errors within a size budget. This is what the fixer sees|
|**Test-integrity check**|Gate rule that fails a diff removing tests or assertions or adding skip/xfail|
|**Protected paths**|Files agents must not modify (tests and gate config, among others, per the gate spec)|
|**`tests-ok`**|Human-applied label that lets a diff change tests despite the integrity check|
|**Needs human**|Terminal state for a run that exhausted its caps or hit a terminal failure|
|**Orphan**|A run left active by a crash. Recovered on startup, never auto-resumed|
|**Planner**|Scans for candidate work and files issues as `agent:proposed`|
|**Run log**|SQLite record of runs, transitions, attempts, models, cost, and outcome|
|**Kill switch**|File or label that stops new claims|

## States and labels

|State|Label|Terminal for the run|
|---|---|---|
|proposed|`agent:proposed`|No|
|queued|`agent:ready`|No|
|claimed, implementing, gating, fixing|`agent:in-progress`|No|
|pr_open|`agent:review`|Yes|
|needs_human|`agent:needs-human`|Yes|

The full transition table and diagram live in `docs/factory/state-machine.md`. That file is the source of truth for state behavior. If code and that file disagree, fix one of them in the same PR.

## Hard rules

These are non-negotiable. A change that violates one is wrong even if the gate passes.

1. **Never push to the default branch.** Agents work on branches and open PRs. There is no auto-merge.
2. **Never weaken tests to pass the gate.** Do not delete tests, remove assertions, or add skip/xfail unless the issue has `tests-ok`.
3. **Do not edit protected paths** unless the issue explicitly puts them in scope.
4. **Illegal state transitions are rejected** by the run-state store before any side effect happens.
5. **Only the queued to claimed transition creates a run record and claims an issue.** Everything else happens under an existing run.
6. **Orphan recovery never resumes a worker step.** It releases the claim and re-queues or hands off. It never reports an issue as done.
7. **Orchestration is plain code.** Models write and repair code. They do not decide state transitions, caps, or gate results.
8. **Secrets come from the environment** and never appear in logs, comments, PRs, or committed files.
9. **Stay in scope.** Change only the files named in the issue unless the fix clearly requires more, and say so in the PR.
10. **Never leave an issue stuck.** Every failure path ends in a PR, a re-queue, or `needs_human`.

## How work flows

1. A human writes an issue from the template and applies `agent:ready` (or promotes a planner-filed `agent:proposed` issue).
2. The dispatcher claims it and creates a worktree.
3. The worker implements and commits. The gate runs.
4. On a pass, the factory pushes the branch and opens a PR labeled `agent:review`.
5. On a failure, the failure summary and diff go to the fixer, then back to the gate. Caps apply.
6. On exhaustion, the factory comments the last failure summary, labels the issue `agent:needs-human`, releases the claim, and cleans up.

## Working on this repo

The package layout, exact commands, and config schema are set in T1.1 and T1.2. Until then, treat anything below as intent, not fact.

- **Gate commands (intended):** `ruff`, `mypy`, `pytest`. The gate config is YAML and the same gate runs in CI.
- **Language and tooling:** Python 3.11+, SQLite for run state.
- **Tests:** the factory is unit-tested with a fake model provider. No test may call a real model.
- **Config:** labels, models, attempt caps, gate commands, protected paths, and budgets live in validated YAML, not in code.
- **Model access:** all providers sit behind one `run_agent()` interface. Adding or swapping a model is a config change.

## Conventions

- One task, one feature, one PR. Tasks are sized to finish in a day.
- Every task has a done-when condition in its issue. Meet it exactly, no more and no less.
- A task is done when the feature works, tests pass in the gate, the PR is merged with CI green, and any new config option or command is in the README.
- Prefer targeted changes over rewrites. Do not reformat or refactor code unrelated to the issue.
- Use the glossary terms above in code, comments, commit messages, and PRs. Do not invent synonyms (for example, say "run", not "job" or "session").

## Decisions

**Decided:** waterfall with a gate at each phase end, scope frozen after Sprint 0; no auto-merge; gate as source of truth; worker then different fixer then human; test-integrity protection; one worktree per issue; the state machine and label set above.

**Recommended, to be recorded as ADRs (T0.5):** Python orchestrator; polling dispatcher; different model families for worker and fixer; `gh` CLI; worker model is unsloth/Qwen3.5-9B-MTP-GGUF with MTP; reviewer/fixer model is Inkling-2-mini with dspark. notification will be through email and github; concurrency set to 1.


Check `docs/adr/` for the current state of these before assuming either way.

## Plan and docs

- `docs/factory/state-machine.md`: states, labels, transitions, hard rules
- `docs/factory/handoff_###.md`: project context and current status
- PRD and project plan: six one-week sprints, 30 one-day tasks, T0.1 to T5.5. Sprint 0 is requirements and design, Sprints 1 to 4 build, Sprint 5 verifies and deploys

If you are unsure what to work on, the sprint plan defines task order and dependencies. Do not start a later sprint's task before its dependencies are merged.