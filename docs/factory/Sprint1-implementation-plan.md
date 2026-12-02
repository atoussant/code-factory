# Sprint 1: Foundation Implementation Plan

## Overview
Build a tested skeleton that can talk to GitHub and track runs.

## Tasks

### T1.1: Repo scaffold and CI

**Done when:**
- `pyproject.toml` exists with project metadata, dependencies (pytest, ruff, mypy)
- `.ruff.toml` configured with linting rules
- `.github/workflows/ci.yml` runs ruff, mypy, pytest on push
- All tests pass in CI

**Files to create:**
- `pyproject.toml` - Project configuration
- `.ruff.toml` - Linting configuration
- `.github/workflows/ci.yml` - CI workflow
- `tests/test_placeholder.py` - Placeholder test

### T1.2: Config loader

**Done when:**
- `factory/config.py` loads YAML config into typed objects
- `factory/models/Config` class represents validated configuration
- Invalid or missing fields raise clear errors
- Unit tests cover valid and invalid configs

**Files to create:**
- `factory/config.py` - Config loader and models
- `factory/config_schema.yaml` - Default configuration
- `tests/test_config.py` - Config loader tests

### T1.3: GitHub client: list issues

**Done when:**
- `factory/github/client.py` returns issues filtered by label
- Tested against mocked GitHub API responses
- Supports filtering by labels (`agent:ready`, `python`)

**Files to create:**
- `factory/github/client.py` - GitHub API client
- `factory/github/models.py` - GitHub response models
- `tests/test_github_client.py` - Client tests with mocks

### T1.4: Claim issue

**Done when:**
- `factory/github/claim.py` swaps `agent:ready` to `agent:in-progress`
- Comments run ID on issue
- Claiming already-claimed issue is a no-op
- Tested with real GitHub API or sandbox

**Files to create:**
- `factory/github/claim.py` - Issue claiming logic
- `factory/run_id.py` - Run ID generation

### T1.5: Run-state store

**Done when:**
- SQLite `runs` table stores run metadata
- SQLite `transitions` table stores state transitions
- Illegal state transitions are rejected
- Tested with in-memory SQLite

**Files to create:**
- `factory/db.py` - Database models and queries
- `tests/test_db.py` - Database tests

## Project Structure

```
code-factory/
├── factory/
│   ├── __init__.py
│   ├── config.py          # Config loader
│   ├── config_schema.yaml # Default config
│   ├── github/
│   │   ├── __init__.py
│   │   ├── client.py      # GitHub API client
│   │   ├── claim.py       # Issue claiming
│   │   └── models.py      # GitHub models
│   └── db.py              # SQLite store
├── tests/
│   ├── __init__.py
│   ├── test_config.py
│   ├── test_github_client.py
│   └── test_db.py
├── pyproject.toml
├── .ruff.toml
├── .github/
│   └── workflows/
│       └── ci.yml
└── docs/
    └── factory/
        └── Sprint1-implementation-plan.md
```

## Dependencies
- Python 3.11+
- pytest
- ruff
- mypy
- PyGithub (for GitHub API)

## Tests
All tests use mocks for GitHub API (never call real API in tests).
