# Python Code Factory

A factory that turns GitHub issues into reviewed pull requests with minimal human involvement.

## Overview

The Python Code Factory automates the process of implementing GitHub issues:

1. **Dispatcher** claims labeled issues from the queue
2. **Worker** implements the issue in an isolated git worktree
3. **Gate** verifies the changes pass ruff, mypy, pytest, and a test-integrity check
4. **Fixer** repairs gate failures (if attempts remain)
5. **Human** reviews and merges the final PR

## Quick Start

### Prerequisites

- Python 3.11+
- GitHub token (`GITHUB_TOKEN` environment variable)
- Git installed
- `gh` CLI or GitHub API access

### Installation

```bash
pip install -e ".[dev]"
```

### Configuration

Create or edit `factory/config_schema.yaml`:

```yaml
github:
  token_env: "GITHUB_TOKEN"
  concurrency: 1

models:
  worker:
    provider: "ollama"
    model: "qwen3.5-9b-mtp-gguf"
    timeout: 300
    cost_per_million_tokens: 0.001

  fixer:
    provider: "ollama"
    model: "inkling-2-mini"
    timeout: 300
    cost_per_million_tokens: 0.002

caps:
  worker_attempts: 3
  fixer_attempts: 2

budgets:
  per_issue: 5.0
  daily: 50.0
```

### Environment Setup

```bash
export GITHUB_TOKEN=your_github_token_here
export FACTORY_CONFIG=factory/config_schema.yaml
```

## Usage

### Running the Factory

The factory runs as a dispatcher loop that:
1. Polls for issues with `agent:ready` and `python` labels
2. Creates a git worktree for each issue
3. Implements the issue using the configured worker model
4. Runs the gate (ruff, mypy, pytest, test-integrity)
5. Escalates to the fixer model on gate failures
6. Opens a PR or hands off to human when exhausted

### Status Command

```bash
factory status
```

Lists recent runs with state, attempts, models used, cost, and outcome.

## Labels

| Label | Description |
|-------|-------------|
| `agent:proposed` | Human-promoted candidate issues |
| `agent:ready` | Queue - ready to be claimed |
| `agent:in-progress` | Currently being worked on |
| `agent:review` | PR opened, awaiting human review |
| `agent:needs-human` | Exhausted - needs human intervention |
| `python` | Language filter for factory issues |
| `tests-ok` | Override for test-integrity check |

## Issue Template

Issues should use the template at `.github/ISSUE_TEMPLATE/agent-task.yml`:

- **Summary**: One paragraph describing the change
- **Acceptance criteria**: Bulleted, testable checklist
- **Files in scope**: Paths or globs the agent may modify
- **Test command**: Copy-paste runnable command to verify the fix

## State Machine

See `docs/factory/state-machine.md` for the complete state transition table.

### States

| State | Label | Terminal |
|-------|-------|----------|
| proposed | `agent:proposed` | No |
| queued | `agent:ready` | No |
| claimed | `agent:in-progress` | No |
| implementing | `agent:in-progress` | No |
| gating | `agent:in-progress` | No |
| fixing | `agent:in-progress` | No |
| pr_open | `agent:review` | Yes |
| needs_human | `agent:needs-human` | Yes |

## Gate Specification

The gate runs in this order:

1. **Integrity check** - Fails if tests/assertions are removed or skip/xfail added
2. **ruff check** - Linting
3. **ruff format** - Code formatting
4. **mypy** - Type checking
5. **pytest** - Unit tests
6. **Issue test command** - Issue-specific verification

See `docs/factory/gate_spec.md` for full details.

## Protected Paths

Agents must never modify these files:

- `.github/**`
- `.factory/**`
- `pyproject.toml`
- `ruff.toml`
- `mypy.ini`
- `pytest.ini`
- `setup.cfg`

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                      Code Factory Orchestrator               │
├─────────────────────────────────────────────────────────────┤
│  Dispatcher  │  Worker  │  Gate  │  Fixer  │  Run State     │
│  (Polls)     │  (Implements) │ (Verifies) │ (Repairs) │ (SQLite)│
└─────────────────────────────────────────────────────────────┘
                              ↓
                    Git Worktree Isolation
                              ↓
                      GitHub API (gh CLI)
```

## Safety Controls

- **Attempt caps**: Worker (3), Fixer (2)
- **Cost caps**: Per-issue ($5), Daily ($50)
- **Concurrency**: Configurable (default: 1)
- **Timeouts**: Per command (configurable)
- **Kill switch**: Stop new claims via file or label

## Project Structure

```
code-factory/
├── factory/
│   ├── __init__.py
│   ├── config.py          # Config loader
│   ├── config_schema.yaml # Default configuration
│   ├── db.py              # SQLite store
│   ├── github/
│   │   ├── __init__.py
│   │   ├── client.py      # GitHub API client
│   │   ├── claim.py       # Issue claiming
│   │   ├── models.py      # GitHub models
│   │   └── agent-task.yml # Issue template
│   └── run_id.py          # Run ID generation
├── tests/
│   ├── __init__.py
│   ├── test_claim.py
│   ├── test_config.py
│   ├── test_db.py
│   ├── test_github_client.py
│   └── test_placeholder.py
├── .github/
│   └── workflows/
│       └── ci.yml
├── .ruff.toml
├── pyproject.toml
└── docs/
    ├── factory/
    │   ├── state-machine.md
    │   └── gate_spec.md
    └── handoffs/
        ├── handoff_001.md
        └── handoff_002.md
```

## Testing

```bash
# Run all tests
pytest tests/ -v

# Run with coverage
pytest tests/ --cov=factory --cov-report=html
```

## Worktree Manager

The `WorktreeManager` class manages isolated git worktrees for issue implementation:

```python
from factory.worktree import WorktreeManager

manager = WorktreeManager("/path/to/repo")

# Create a worktree for an issue
worktree = manager.create_worktree(issue_number=42)

# Get the base SHA for merging
base_sha = manager.get_base_sha(worktree)

# Commit changes to the worktree
success, sha = manager.commit_to_worktree(worktree, "Fix bug")

# Push to remote
manager.push_worktree(worktree)

# Remove when done
manager.remove_worktree(worktree)
```

## Gate Runner

The `GateRunner` class executes gate commands (ruff, mypy, pytest) in a worktree:

```python
from factory.gate import GateRunner, GateResult

runner = GateRunner(timeout=300)

result = runner.run_gate(
    worktree_path="/path/to/worktree",
    commands=["ruff check .", "mypy .", "pytest"],
)

if result.exit_code == 0:
    print("Gate passed!")
else:
    print(f"Gate failed with exit code {result.exit_code}")
    print(result.stdout)
```

**Features:**
- Runs multiple commands in sequence
- Captures exit codes and stdout for each command
- Configurable timeout per command
- Formatted output showing each command's output


## CI/CD

The factory runs its own CI:

1. Install dependencies
2. Run ruff (linting)
3. Run mypy (type checking)
4. Run pytest (tests)

## License

MIT License

## Contributing

See `AGENTS.md` for development guidelines and conventions.
