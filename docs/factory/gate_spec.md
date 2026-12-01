# 3. Gate spec — `docs/factory/gate-spec.md`

## Purpose and invocation

The gate is the single, deterministic pass/fail check for any patch. It runs inside the agent's worktree at the tip of the branch (`agent/issue-<n>`), compared against the default branch base (`git merge-base`). It is invoked by the orchestrator, not by the worker or fixer. The gate never edits code outside the worktree.

## Commands

Defaults (all configurable in validated YAML config; see T1.2):

| Command | Default | Timeout |
| :--- | :--- | :--- |
| Ruff lint | `ruff check .` | 120 s |
| Ruff format | `ruff format --check .` | 120 s |
| mypy | `mypy .` | 300 s |
| pytest | `pytest` | 600 s |
| Issue test command | `<issue test command>` | 300 s |
| Integrity check | `git diff <base>...HEAD` evaluated by gate | 60 s |

**Order:** Integrity check runs first (cheap, guards test integrity). Then lint, type, test, and the issue's test command. Any command failure marks the gate failed; no later command is run after a failure except the integrity check (which always runs).

## Exit-code rules

- `0` = pass. Eligible for PR.
- Non-zero = fail. The run does not proceed to PR regardless of which command failed.
- Integrity failure = gate failure even if `ruff`/`mypy`/`pytest` all pass.
- Timeout counts as failure.
- If the issue test command is missing or not a single shell line, the gate fails closed before running any command.

## Test-integrity check

Computed against `git diff <base>...HEAD`. The gate fails if the diff does any of:

- Deletes a test file under `tests/` or matching `test_*.py` / `*_test.py`
- Deletes a test function or class
- Deletes an `assert` statement
- Adds a `@pytest.mark.skip` / `xfail` / `skipif` marker that is not already present at the base
- Modifies or deletes `conftest.py`, `pytest.ini`, `pyproject.toml`, `ruff.toml`, `mypy.ini`, or `tests/` config files in a way that weakens the suite (e.g. narrowing collected paths or removing markers)

**Exception:** If the issue carries the `tests-ok` label, the integrity check is advisory only — the gate logs the findings in the summary but does not fail. `tests-ok` must be human-applied and the PR must note the override.

## Protected paths

The agent must never modify these, and the gate fails on any such change:

```text
.github/**
.factory/**
pyproject.toml
ruff.toml
mypy.ini
pytest.ini
setup.cfg
```

Everything else is changeable, but any change to `tests/**` is subject to the integrity check above. New files outside files in scope fail the gate.

## Failure summary

On failure, the gate produces a trimmed summary of at most 8 KiB: which command failed, which tests/files failed, and the first error lines from output. The summary is stored in the run record and is what the fixer prompt receives. It is never the full raw output.

## What the gate does not do

- It does not run the full CI pipeline; it runs the issue-verification subset.
- It does not decide whether the PR should be merged — that is still the human's call.
- It does not re-gate after a PR is opened.
