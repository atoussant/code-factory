# Python Code Factory: Handoff

Status as of 30 Nov 2026: planning and design. Sprint 0 (Requirements and Design) is in progress. No factory code exists yet.

## Project in one paragraph

A factory that turns GitHub issues into reviewed PRs for the run tracker repo. A dispatcher claims labeled issues, a worker model implements them in an isolated git worktree, and a deterministic gate (ruff, mypy, pytest, plus a test-integrity check) decides pass or fail. Failures loop to a different fixer model, and anything unresolved within the caps is handed to a human. A human always reviews and merges. This is the Python factory only. TypeScript and design factories come later and should reuse the same orchestrator with different config, prompts, and gate commands.

## Context

- The run tracker is mid-refactor: Garmin FIT import and processing into SQLite. That refactor is the first real workload for the factory.
- Good first issues for the dry run (T5.3) are low-risk ones such as golden-file tests for FIT import (import 2 or 3 small real `.fit` files into a temp SQLite DB and compare to snapshots), idempotency (importing twice creates no duplicates), unit conversions, and clean failure on corrupt files.

## Files created

| File                                                                                                 | What it is                                                                                                                                                             | Status                                  |
| ---------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------- |
| PRD / project plan / waterfall doc ("Python Code Factory: PRD, Project Plan and Waterfall Schedule") | Claude Doc with requirements (FR-1 to FR-13), success metrics, risks, 30 one-day tasks across Sprints 0 to 5, phase gates, dependencies, milestones.[[CodeFactoryPRD]] | Draft v0.1                              |
| `state-machine.md`                                                                                   | States and labels table, Mermaid diagram, 13-row transition table, hard rules. This is the T0.3 output                                                                 | Written; diagram not yet render-checked |
| `handoff.md`                                                                                         | This file                                                                                                                                                              | Current                                 |

Files the plan says will exist: `.github/ISSUE_TEMPLATE/agent-task.yml` (T0.2), gate and protected-paths spec (T0.4), ADRs (T0.5), then the Python package starting in T1.1.

## Decisions made

- **Deliverables:** a PRD, project plan, and waterfall schedule come before any code.
- **Planning rules:** tasks are concrete, one feature each, completable in one working day, organized into sprints (five tasks per sprint, six sprints, about six weeks).
- **Structure:** waterfall phases with a gate at the end of each. Scope freezes at the end of Sprint 0.
- **No auto-merge.** A human merges every PR.
- **Gate is the source of truth.** Orchestration, gating, and state transitions are plain code. Models only write and repair code. The same gate runs locally and in CI.
- **Fix loop:** worker gets N attempts, then a different fixer model gets M attempts (both configurable), then the run ends as `needs_human`.
- **Test protection:** the gate fails if a diff removes tests or assertions or adds skip/xfail, unless the issue has the `tests-ok` label.
- **One worktree and branch per issue** (`agent/issue-<n>`).
- **State machine:** states are proposed, queued, claimed, implementing, gating, fixing, pr_open, needs_human. `pr_open` and `needs_human` are terminal for the run. Only transition 2 (queued to claimed) creates a run record and claims the issue. Orphan recovery never auto-resumes a worker step.
- **Labels:** `agent:proposed`, `agent:ready`, `agent:in-progress`, `agent:review`, `agent:needs-human`, plus `python` and `tests-ok`. The States table uses full labels. The transition table and hard rules use the short names with the `agent:` prefix implied (noted in the file).
- **Planner output starts as `agent:proposed`;** a human promotes it to `agent:ready`. This keeps the queue full without agents inventing unchecked work.

## Recommended but not yet formally decided

These came up in discussion and are the leading options, but should be recorded as ADRs in T0.5.

- **Python for the orchestrator rather than n8n.** The reasoning: retry and escalation state, git and subprocess work, testability, and reuse for the next factories are all easier in code. n8n could be used at the edges (webhooks, notifications) if wanted, but a poll loop plus a SQLite run log covers most of it.
- **Polling dispatcher instead of webhooks,** since this runs on a machine the user controls.
- **Different model families for worker and fixer,** because they fail differently. A cheaper or local model could be tier one with a stronger model as the escalation tier, or the reverse.

## Open questions (all due in Sprint 0)

1. GitHub access: `gh` CLI or PyGithub. Answer: gh cli has been chosen but not implemented yet.
2. Agent runtime per tier: headless coding agent, direct API, or local model. Answer: local models ( coder and reviewer)
3. Which model is worker and which is fixer. coder is coder and fixer is reviewer
4. Hosting and supervision: systemd or container. A: systemd, no containers
5. Notification channel. A: telegram is a good option, email is second
6. Default concurrency (suggested: 1 at first). A: 1 will likely be concurrency, though maybe higher if we can offload some coding to the server.

## Known issues in the current docs

- `state-machine.md`, row 13 (orphan recovery): the "To" column says `queued`, but the side effects can end in `needs-human`. The diagram shows both branches. Consider splitting the row into 13a and 13b.
- `pr_open` has no outgoing transition. If runs should reach a final state when the PR is merged or closed, add a `merged`/`closed` state or decide it is out of scope.
- The PRD's FR-8 and transition 12 cover handoff, but the PRD's label list and the state-machine labels should be re-checked against each other once the issue template (T0.2) exists.
- The Mermaid diagram has not been rendered. If it fails to parse, simplify the `claimed --> queued` label first.

## Suggested next steps

1. Close Sprint 0: ~~T0.2 issue template~~, T0.4 gate and protected-paths spec, T0.5 ADRs covering the open questions above.
2. Resolve the row 13 split and the `pr_open` question in `state-machine.md`
3. Hold the Sprint 0 phase gate (all five outputs reviewed, open questions closed) before starting T1.1.
4. Then proceed in order. Sprint 1 builds the skeleton (config loader, GitHub client, claim, run-state store). Sprint 2 builds the gate pieces and model interface. Sprint 3 closes the loop.

## General thoughts

- ==🟡**Issue quality drives agent success more than model choice.**== The issue template with acceptance criteria and an explicit test command is worth getting right early.
- Keep the orchestrator generic from day one (config-driven labels, gate commands, models, caps) so the TypeScript and design factories are mostly new config and prompts.
- Treat the initial success targets in the PRD (for example, 60% or more of well-specified issues reaching a green PR unaided) as placeholders. Tune them after the T5.3 dry run produces a baseline.
- Set the cost ceiling per merged PR only after the first ten real runs.
- Parallelism is deliberately low at first. Raise concurrency only after merge conflicts and cost are understood.
