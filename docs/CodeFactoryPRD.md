# Python Code Factory: PRD, Project Plan and Waterfall Schedule

Draft v0.1, 30 Nov 2026. Scope: the Python factory for any project going forward. The TypeScript and design factories are separate later projects.

## 1. Product Requirements Document

### 1.1 Overview

The Python Code Factory turns GitHub issues into reviewed pull requests with minimal human involvement. It claims labeled issues, has an AI worker implement them in an isolated git worktree, checks the result with a deterministic quality gate, and, when the gate fails, escalates the failure to a different model to repair. Anything it cannot fix within a fixed budget is handed back to a human with a clear failure summary. A human always does the final review and merge.

### 1.2 Problem

The run tracker is mid-refactor (Garmin FIT import and processing into SQLite). There is more well-specified work than one person can do in the time available, and idle time between tasks is wasted. Ad hoc use of AI coding tools is manual, unrepeatable, and has no guarantee that output actually passes checks.

### 1.3 Goals

- **G1.** There is always a queue of ready work, and agents pick it up without prompting.
- **G2.** No PR is opened unless it passes the same gate that CI runs.
- **G3.** Failures loop automatically to a second model before a human is involved.
- **G4.** Agents cannot make the gate pass by weakening or deleting tests.
- **G5.** Cost, attempts, and outcomes are visible for every run.
- **G6.** The orchestrator is generic and config-driven, so a TypeScript or design factory later is mostly new config, prompts, and gate commands.

### 1.4 Non-goals

- Auto-merging PRs. A human merges every PR.
- TypeScript, frontend, or design work (separate factory).
- A web UI or dashboard (CLI status report only).
- Multi-repo or multi-user support.
- Training or fine-tuning models.

### 1.5 Users and assumptions

- **User:** a single developer who writes issues, reviews PRs, and handles `agent:needs-human` escalations.
- **Environment:** the factory runs on a machine the user controls, with git, the `gh` CLI or a GitHub token, and credentials for at least two model providers or runtimes.
- **Work style:** one developer, one task per day, five working days per sprint.
- **Stack:** Python 3.11+, pytest, ruff, mypy, SQLite for run state.
- **Issue quality:** issues follow the agent task template (acceptance criteria and a test command). Vague issues are expected to fail more often.

### 1.6 Functional requirements

| ID | Requirement |
| --- | --- |
| FR-1 | **Issue intake.** Issues labeled `agent:ready` and `python` form the queue. A task template captures summary, acceptance criteria, files in scope, and the test command. |
| FR-2 | **Claiming.** The dispatcher claims an issue by moving it to `agent:in-progress` and commenting with a run ID. Claiming is idempotent and safe against double pickup. |
| FR-3 | **Isolation.** Each run gets its own git worktree and branch (`agent/issue-<n>`), cleaned up when the run ends. |
| FR-4 | **Worker.** A worker model implements the issue inside the worktree and commits the result. |
| FR-5 | **Quality gate.** A single gate runs ruff, mypy, and pytest, plus a test-integrity check. It exits 0 or non-zero and produces a trimmed failure summary. |
| FR-6 | **Fix loop.** On gate failure, the failure summary and current diff go to a fixer. The worker gets N attempts, then a different fixer model gets M attempts (both configurable). After that the run ends as needs-human. |
| FR-7 | **Pull requests.** A passing run pushes its branch and opens a PR linked to the issue, with a summary and gate results, labeled `agent:review`. |
| FR-8 | **Needs-human handoff.** An exhausted run comments the last failure summary on the issue, labels it `agent:needs-human`, releases the claim, and cleans up. |
| FR-9 | **Backlog planner.** A planner scans for candidate work (starting with TODO comments) and files issues as `agent:proposed`, deduplicated. A human promotes them to `agent:ready`. |
| FR-10 | **Run log.** Every run and state transition is stored in SQLite with attempts, models used, token usage, cost, and outcome. A `factory status` command reports it. |
| FR-11 | **Safety controls.** Per-issue and daily cost caps, a concurrency cap, per-step timeouts, and a kill switch that stops new claims. |
| FR-12 | **Notifications.** The user is notified when a PR opens and when a run needs a human. |
| FR-13 | **Configuration.** Labels, models, attempt caps, gate commands, protected paths, and budgets live in a validated YAML config. |

### 1.7 Non-functional requirements

- **Determinism where possible.** Orchestration, gating, and state transitions are plain code, with no model involved.
- **Testability.** The factory itself has unit tests and an end-to-end test that uses a fake model provider.
- **Security.** Agents work only inside their worktree. Secrets are read from the environment and never written to logs, comments, or PRs.
- **Recoverability.** If the factory crashes mid-run, a restart detects orphaned `in-progress` runs and resolves them (resume or release), and never leaves an issue stuck.
- **Portability.** Model providers sit behind one interface, so swapping or adding a model is a config change.

### 1.8 Success metrics (initial targets, to be tuned after a baseline)

| Metric | Target |
| --- | --- |
| Well-specified issues reaching a green PR with no human help | 60% or more |
| PRs that pass the gate but weaken or delete tests | 0 |
| Issues ending as needs-human | Under 30% |
| Median attempts per successful run | 2 or fewer |
| Runs hitting the cost cap | Under 5% |
| Cost per merged PR | Tracked, with a ceiling set after the first 10 runs |

### 1.9 Risks and mitigations

| Risk | Mitigation |
| --- | --- |
| Agents weaken tests to go green | Test-integrity check in the gate; protected paths; `tests-ok` label as an explicit human override |
| Runaway cost or infinite loops | Hard attempt caps, per-issue and daily budgets, timeouts, kill switch |
| Vague issues cause thrash | Required issue template; planner output starts as `agent:proposed` |
| Merge conflicts between parallel runs | Low default concurrency; one worktree per issue; rebase before PR |
| Both models make the same mistake | Use different providers or model families for worker and fixer |
| Factory bug corrupts the repo | Agents only touch worktrees and branches; never push to the default branch; no auto-merge |

### 1.10 Open questions (resolved in Sprint 0)

- GitHub access: `gh` CLI or PyGithub.
- Agent runtime for each tier: headless coding agent, direct API, or a local model.
- Which model is the worker and which is the fixer.
- Where the factory runs and how it is supervised (systemd or container).
- Notification channel.
- Default concurrency (suggested: 1 at first).

## 2. Project Plan

### 2.1 Approach

The project follows a waterfall structure: requirements and design are completed before implementation starts, and each phase ends at a gate that must pass before the next begins. Implementation is organized into one-week sprints. Every task below is one feature, completable in one working day, and has a concrete done-when condition. Task and sprint capacity is five tasks per sprint.

### 2.2 Definition of done (every task)

- The feature works as described in its done-when condition.
- It has automated tests, and they pass in the gate.
- It is merged to the main branch through a PR with CI green.
- Any new config option or command is documented in the README.

### 2.3 Sprint 0: Requirements and Design (Week 1)

Goal: every decision needed to start coding is made and written down.

| ID | Task | Done when |
| --- | --- | --- |
| T0.1 | Finalize PRD and label taxonomy | PRD approved; labels (`agent:proposed`, `agent:ready`, `agent:in-progress`, `agent:review`, `agent:needs-human`, `python`, `tests-ok`) created in the repo |
| T0.2 | Agent task issue template | `.github/ISSUE_TEMPLATE/agent-task.yml` exists with required fields: summary, acceptance criteria, files in scope, test command |
| T0.3 | State machine design | Transition table and diagram committed under `docs/factory/` covering claimed, implementing, gating, fixing, pr\_open, needs\_human, and orphan recovery |
| T0.4 | Gate and protected-paths spec | Document lists exact commands, exit-code rules, test-integrity rules (removed tests, removed asserts, added skip or xfail), and protected paths |
| T0.5 | Architecture decisions | Short ADRs committed for: GitHub client, agent runtime per tier, worker and fixer model pairing, config format, hosting |

Phase gate: all five outputs reviewed; open questions in 1.10 closed.

### 2.4 Sprint 1: Foundation (Week 2)

Goal: a tested skeleton that can talk to GitHub and track runs.

| ID | Task | Done when |
| --- | --- | --- |
| T1.1 | Repo scaffold and CI | Package layout, `pyproject.toml`, ruff, mypy, and pytest configured; CI workflow green on a placeholder test |
| T1.2 | Config loader | YAML config parses into typed objects; invalid or missing fields raise clear errors; unit tests cover both |
| T1.3 | GitHub client: list issues | Function returns issues filtered by label; tested against mocked or recorded responses |
| T1.4 | Claim issue | Swaps `agent:ready` to `agent:in-progress` and comments the run ID; claiming an already-claimed issue is a no-op; tested |
| T1.5 | Run-state store | SQLite `runs` and `transitions` tables; illegal state transitions are rejected; tested |

Phase gate: CI green; the factory can claim a real test issue from the command line.

### 2.5 Sprint 2: Execution Core (Week 3)

Goal: everything a run needs except the models themselves.

| ID | Task | Done when |
| --- | --- | --- |
| T2.1 | Worktree manager | Creates and removes a worktree and branch per issue; cleanup works after success, failure, and crash; tested |
| T2.2 | Gate runner | Runs configured commands in a worktree with timeouts; returns exit code and captured output; tested with passing and failing fixtures |
| T2.3 | Failure summarizer | Reduces raw gate output to failing tests and errors within a configurable size budget; tested on real pytest, ruff, and mypy output samples |
| T2.4 | Test-integrity check | Gate fails when a diff removes test functions or assertions or adds skip or xfail, unless the issue has `tests-ok`; tested on sample diffs |
| T2.5 | Model interface | One `run_agent()` interface with per-tier model config, timeout, and token and cost logging; a fake provider is used in tests |

Phase gate: a hand-written patch in a worktree can be gated end to end, producing a pass or a trimmed failure summary.

### 2.6 Sprint 3: Agent Loop (Week 4)

Goal: issue in, PR or handoff out.

| ID | Task | Done when |
| --- | --- | --- |
| T3.1 | Worker step | Builds a prompt from the issue, runs the worker in the worktree, and commits; tested with the fake provider |
| T3.2 | Fix step | Builds a prompt from failure summary and diff, runs the fixer, and commits; tested with the fake provider |
| T3.3 | Loop controller | Applies worker attempts, then fixer attempts, per config; ends in gate pass or needs-human; tested for each path |
| T3.4 | PR opener | Pushes the branch and opens a PR linked to the issue with a summary and gate results; labels it `agent:review`; tested against a sandbox repo |
| T3.5 | Needs-human handler | Comments the last failure summary, applies `agent:needs-human`, releases the claim, and cleans up; tested |

Phase gate: one real issue on a sandbox repo goes from `agent:ready` to a PR, and one forced failure goes to needs-human.

### 2.7 Sprint 4: Dispatcher, Planner and Safety (Week 5)

Goal: unattended operation with guardrails.

| ID | Task | Done when |
| --- | --- | --- |
| T4.1 | Dispatcher loop | Polls the queue, respects the concurrency cap, and picks the oldest ready issue; recovers orphaned `in-progress` runs on startup; tested |
| T4.2 | Budget caps and kill switch | Per-issue and daily cost caps stop runs; a kill-switch file or label stops new claims; tested |
| T4.3 | Backlog planner (TODO scan) | Scans the repo for TODO comments and files deduplicated `agent:proposed` issues using the task template; tested for dedupe |
| T4.4 | Notifications | Sends a message when a PR opens or a run needs a human, via a configurable channel; tested with a stub |
| T4.5 | Status command | `factory status` lists recent runs with state, attempts, models used, cost, and outcome |

Phase gate: the factory runs unattended on the sandbox repo for a full day without a stuck issue.

### 2.8 Sprint 5: Verification and Deployment (Week 6)

Goal: prove it works on the real repo and put it into service.

| ID | Task | Done when |
| --- | --- | --- |
| T5.1 | End-to-end test | Automated test runs issue to PR on a fixture repo using the fake provider |
| T5.2 | Failure-injection test | Automated test forces repeated gate failures and verifies escalation to the fixer and the final needs-human handoff |
| T5.3 | Dry run on the run tracker repo | Three low-risk issues (for example, golden-file tests for FIT import) are run through the factory; results and metrics recorded against the targets in 1.8 |
| T5.4 | Deploy as a service | Factory runs as a supervised service with restart on failure, log rotation, and secrets from the environment |
| T5.5 | Runbook and retrospective | Operating guide (start, stop, tune caps, handle needs-human, kill switch) committed; retrospective lists what to change for the TypeScript and design factories |

Phase gate (project exit): metrics from T5.3 recorded, service running, runbook complete.

## 3. Waterfall Schedule

Assumes six consecutive working weeks with one task per day. Dates shift if work starts later; the sequence does not.

| Phase | Sprint | Week | Tasks | Exit gate |
| --- | --- | --- | --- | --- |
| 1. Requirements | Sprint 0 | 1 | T0.1 to T0.2 | PRD approved; labels and template exist |
| 2. Design | Sprint 0 | 1 | T0.3 to T0.5 | State machine, gate spec, and ADRs reviewed; open questions closed |
| 3. Implementation | Sprint 1 | 2 | T1.1 to T1.5 | CI green; real issue can be claimed |
| 3. Implementation | Sprint 2 | 3 | T2.1 to T2.5 | Patch gated end to end in a worktree |
| 3. Implementation | Sprint 3 | 4 | T3.1 to T3.5 | Issue to PR and issue to needs-human both demonstrated on a sandbox |
| 3. Implementation | Sprint 4 | 5 | T4.1 to T4.5 | Unattended full day on sandbox without stuck issues |
| 4. Verification | Sprint 5 | 6 | T5.1 to T5.3 | Automated tests green; dry-run metrics recorded |
| 5. Deployment | Sprint 5 | 6 | T5.4 to T5.5 | Service running; runbook and retrospective done |

### 3.1 Dependencies

- T0.3, T0.4, and T0.5 feed everything in Sprints 1 to 4; none of those start until Sprint 0 closes.
- T1.5 (run-state store) is required by T3.3, T4.1, and T4.5.
- T2.2 to T2.4 (gate pieces) are required by T3.3.
- T2.5 (model interface) is required by T3.1 and T3.2.
- T3.4 and T3.5 depend on T1.3 (GitHub client) and T2.1 (worktrees).
- T4.2 depends on cost logging from T2.5.
- T5.3 depends on all of Sprints 1 to 4.

### 3.2 Milestones

| Milestone | After | Meaning |
| --- | --- | --- |
| M1: Design locked | Sprint 0 | All decisions recorded; no open questions |
| M2: Skeleton alive | Sprint 1 | Factory can read and claim issues |
| M3: Gate works | Sprint 2 | Any patch can be objectively pass or fail |
| M4: Loop closes | Sprint 3 | Issue to PR, with fix loop and handoff |
| M5: Unattended | Sprint 4 | Safe to leave running |
| M6: In service | Sprint 5 | Verified on the real repo and deployed |

### 3.3 Change control

Because scope is frozen at the end of Sprint 0, any new requirement during implementation goes into a backlog for a later release (for example, coverage-based planning, parallel runs above one, or a dashboard) unless it fixes a gate-failing defect in the plan itself.
