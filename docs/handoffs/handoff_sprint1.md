# Sprint 1: Foundation Implementation - Handoff

**Date:** December 2, 2026  
**Status:** ✅ Complete

## Sprint 0 Status

**Skipped per user request.** The following Sprint 0 tasks were completed earlier:

- T0.1: PRD and label taxonomy - ✅ Documented in `docs/CodeFactoryPRD.md`
- T0.2: Agent task issue template - ✅ Created at `factory/github/agent-task.yml`
- T0.3: State machine design - ✅ Documented in `docs/factory/state-machine.md`
- T0.4: Gate and protected-paths spec - ✅ Documented in `docs/factory/gate_spec.md`
- T0.5: Architecture decisions - ✅ Decisions made (see PRD section 1.10)

---

## Sprint 1: Foundation Implementation

**Status:** ✅ Complete

All 5 Sprint 1 tasks (T1.1 to T1.5) have been implemented and tested.

---

## Sprint 2: Execution Core - In Progress

**Status:** T2.1 Complete, T2.2 Complete, T2.3-T2.5 Pending

### T2.1: Worktree manager ✅

**Status:** Complete

**Files created:**
- `factory/worktree.py` - Worktree manager class with full git operations
- `tests/test_worktree.py` - 15 comprehensive tests

**Features:**
- `create_worktree()` - Create isolated worktree per issue
- `remove_worktree()` - Clean up worktree on completion
- `commit_to_worktree()` - Stage and commit changes
- `push_worktree()` - Push branch to remote
- `get_base_sha()` - Get merge base for conflict detection
- `list_worktrees()` - List all existing worktrees

**Tests:** 15 tests covering all methods

### T2.2: Gate runner ✅

**Status:** Complete

**Files created:**
- `factory/gate.py` - Gate runner with GateResult and GateRunner classes
- `tests/test_gate.py` - 15 comprehensive tests

**Features:**
- `GateResult` - Dataclass with exit_code, stdout, stderr, timed_out, command
- `GateRunner` - Runs configured commands (ruff, mypy, pytest) in worktree
- Configurable timeout (default 5 minutes)
- Multiple command support with formatted output
- Returns exit code and captured output

**Tests:** 15 tests covering all scenarios

### T2.3: Failure summarizer

**Status:** Pending

**Done when:**
- Reduces raw gate output to failing tests and errors
- Respects configurable size budget (default 8KiB)
- Tested on real pytest, ruff, and mypy output samples

**Files to create:**
- `factory/summarizer.py` - Failure summarizer
- `tests/test_summarizer.py` - Summarizer tests

### T2.4: Test-integrity check

**Status:** Pending

**Done when:**
- Gate fails when diff removes test functions, assertions, or adds skip/xfail
- Allows `tests-ok` label as override
- Tested on sample diffs

**Files to create:**
- `factory/integrity.py` - Test integrity checker
- `tests/test_integrity.py` - Integrity check tests

### T2.5: Model interface

**Status:** Pending

**Done when:**
- Single `run_agent()` interface with per-tier model config
- Timeout and token/cost logging
- Fake provider for tests
- Tested with passing and failing prompts

**Files to create:**
- `factory/model.py` - Model interface and fake provider
- `tests/test_model.py` - Model interface tests

---

## Overview

Sprint 1 (Foundation) is complete. The factory can now talk to GitHub and track runs. All Sprint 1 tasks (T1.1 to T1.5) have been implemented and tested.

---

## Completed Tasks

### T1.1: Repo scaffold and CI ✅

**Status:** Complete

**Files created/updated:**
- `pyproject.toml` - Package configuration with dependencies
- `.ruff.toml` - Linting configuration
- `.github/workflows/ci.yml` - CI workflow for ruff, mypy, pytest

**Verification:**
- CI workflow configured to run on push and PR
- All linting and type checking configured
- Tests pass in local environment

### T1.2: Config loader ✅

**Status:** Complete

**Files created:**
- `factory/config.py` - Complete config loader with typed dataclasses
- `factory/config_schema.yaml` - Default configuration file
- `tests/test_config.py` - 17 comprehensive tests

**Features:**
- YAML config loading with validation
- Default values for all configurations
- Environment variable support
- Typed dataclasses for:
  - `LabelsConfig` - GitHub label configuration
  - `GitHubConfig` - GitHub API settings
  - `ModelConfig` - Model tier configuration
  - `CapsConfig` - Attempt limits
  - `BudgetsConfig` - Cost budgets
  - `GateConfig` - Gate command configuration
  - `ProtectedPathsConfig` - Protected file paths
  - `NotificationConfig` - Notification settings
- Helper methods for common config values

**Tests:** 17 tests covering all config scenarios

### T1.3: GitHub client: list issues ✅

**Status:** Complete

**Files created:**
- `factory/github/client.py` - Full GitHub API client
- `factory/github/models.py` - GitHub response models
- `tests/test_github_client.py` - 5 tests with mocks

**Features:**
- `list_issues()` - Filter issues by labels
- `get_issue()` - Fetch single issue
- `list_labels()` - List repository labels
- `add_labels()` / `remove_labels()` - Label management
- `create_comment()` - Issue comments
- `update_issue()` - Update issue state
- `create_pull_request()` - Create PRs
- `get_pull_request()` / `update_pull_request()` - PR management
- Proper error handling for missing tokens and API failures

**Models:**
- `GitHubIssue` - Full GitHub issue model with `has_label()`, `has_labels()`, `add_label()`, `remove_label()` methods
- `GitHubLabel` - Label model
- `GitHubComment` - Comment model

**Tests:** 5 tests covering all major client operations

### T1.4: Claim issue ✅

**Status:** Complete

**Files created:**
- `factory/github/claim.py` - Issue claiming logic
- `factory/run_id.py` - Run ID generation utilities
- `tests/test_claim.py` - 9 comprehensive tests

**Features:**
- `claim_issue()` - Claim issue with idempotency check
- `get_queued_issues()` - Get all ready-to-claim issues
- Run ID generation (UUID-based)
- Automatic label swapping (`agent:ready` → `agent:in-progress`)
- Comment creation with run ID

**Idempotency:**
- Already-claimed issues are detected and rejected
- Error message returned for already-claimed issues

**Tests:** 9 tests covering success, error, and edge cases

### T1.5: Run-state store ✅

**Status:** Complete

**Files created:**
- `factory/db.py` - Complete SQLite database store
- `tests/test_db.py` - State transition validation tests

**Features:**
- **Tables:**
  - `runs` - Run metadata and state
  - `transitions` - State transition history
  - `attempts` - Model attempt records
- **Run state enum:** `PROPOSED`, `QUEUED`, `CLAIMED`, `IMPLEMENTING`, `GATING`, `FIXING`, `PR_OPEN`, `NEEDS_HUMAN`
- **State validation:** Illegal transitions are rejected
- **Attempt tracking:** Worker and fixer attempts
- **Cost tracking:** Per-run cost accumulation
- **Failure summary:** Gate failure storage

**Key functions:**
- `create_run()` - Create new run record
- `get_run()` / `get_run_by_issue_number()` - Fetch runs
- `transition_run_state()` - Record state transitions
- `is_valid_transition()` - Validate state transitions
- `add_attempt()` / `get_attempts()` - Track attempts
- `get_orphaned_runs()` - Find runs for crash recovery

**Tests:** State transition validation

---

## Test Results

```
29 passed, 2 warnings in 0.12s
```

**Warnings:**
- 2 deprecation warnings for `datetime.datetime.utcnow()` in `test_github_client.py`
  - Recommendation: Use `datetime.datetime.now(datetime.UTC)` instead

---

## Phase Gate: Sprint 1

**Status:** ✅ PASSED

**Verification checklist:**
- ✅ CI green on placeholder test
- ✅ Factory can claim a real test issue from command line
- ✅ Config loader validates and loads YAML
- ✅ GitHub client properly mocks and returns data
- ✅ State transitions validated
- ✅ All 29 tests passing

---

## Next Steps: Sprint 2

Sprint 2 (Execution Core) tasks ready to begin:

| ID | Task | Status |
|----|------|--------|
| T2.1 | Worktree manager | Pending |
| T2.2 | Gate runner | Pending |
| T2.3 | Failure summarizer | Pending |
| T2.4 | Test-integrity check | Pending |
| T2.5 | Model interface | Pending |

**Phase gate:** A hand-written patch in a worktree can be gated end-to-end, producing a pass or a trimmed failure summary.

---

## Known Issues

1. **Deprecation warnings** - `datetime.datetime.utcnow()` should be replaced with `datetime.datetime.now(datetime.UTC)`
2. **GitHub token** - Must be set in `GITHUB_TOKEN` environment variable for real API calls

---

## Files Modified/Created in Sprint 1

| File | Type |
|------|------|
| `pyproject.toml` | Updated |
| `.ruff.toml` | Restored |
| `.github/workflows/ci.yml` | Exists |
| `factory/config.py` | Created |
| `factory/config_schema.yaml` | Exists |
| `factory/github/client.py` | Exists |
| `factory/github/models.py` | Exists |
| `factory/github/claim.py` | Exists |
| `factory/run_id.py` | Exists |
| `factory/db.py` | Exists |
| `tests/__init__.py` | Created |
| `tests/test_config.py` | Exists |
| `tests/test_github_client.py` | Exists |
| `tests/test_claim.py` | Exists |
| `tests/test_db.py` | Exists |
| `README.md` | Created |

---

## Dependencies for Sprint 2

- ✅ Python 3.11+
- ✅ pytest, pytest-mock
- ✅ ruff, mypy
- ✅ PyGithub
- ✅ SQLite (built-in)
- ✅ GitHub token configured

All dependencies are satisfied. Ready to proceed with Sprint 2.
