"""Tests for the config loader."""

import tempfile
from pathlib import Path

import pytest

from factory.config import (
    BudgetsConfig,
    CapsConfig,
    FactoryConfig,
    GateConfig,
    GitHubConfig,
    LabelsConfig,
)


def test_default_config() -> None:
    """Test that default config has expected values."""
    config = FactoryConfig()

    assert config.labels.queued == "agent:ready"
    assert config.labels.in_progress == "agent:in-progress"
    assert config.github.concurrency == 1
    assert config.caps.worker_attempts == 3
    assert config.caps.fixer_attempts == 2
    assert config.budgets.per_issue == 5.0
    assert config.budgets.daily == 50.0


def test_config_from_yaml() -> None:
    """Test loading config from YAML file."""
    with tempfile.NamedTemporaryFile(mode="w", suffix=".yaml", delete=False) as f:
        f.write("""
labels:
  queued: "custom:ready"
  in_progress: "custom:in-progress"
github:
  concurrency: 2
caps:
  worker_attempts: 5
budgets:
  per_issue: 10.0
  daily: 100.0
""")
        yaml_path = f.name

    try:
        config = FactoryConfig.from_yaml(yaml_path)

        assert config.labels.queued == "custom:ready"
        assert config.labels.in_progress == "custom:in-progress"
        assert config.github.concurrency == 2
        assert config.caps.worker_attempts == 5
        assert config.budgets.per_issue == 10.0
        assert config.budgets.daily == 100.0
    finally:
        Path(yaml_path).unlink()


def test_config_from_env() -> None:
    """Test loading config from environment file."""
    with tempfile.NamedTemporaryFile(mode="w", suffix=".yaml", delete=False) as f:
        f.write("""
github:
  concurrency: 1
""")
        yaml_path = f.name

    try:
        with pytest.MonkeyPatch().context() as mp:
            mp.setenv("FACTORY_CONFIG", yaml_path)
            config = FactoryConfig.from_env()

            assert config.github.concurrency == 1
    finally:
        Path(yaml_path).unlink()


def test_config_from_env_with_file() -> None:
    """Test loading config from explicit file path."""
    with tempfile.NamedTemporaryFile(mode="w", suffix=".yaml", delete=False) as f:
        f.write("""
github:
  concurrency: 3
""")
        yaml_path = f.name

    try:
        config = FactoryConfig.from_yaml(yaml_path)

        assert config.github.concurrency == 3
    finally:
        Path(yaml_path).unlink()


def test_config_from_missing_file() -> None:
    """Test that missing config file raises error."""
    with pytest.raises(FileNotFoundError):
        FactoryConfig.from_yaml("/nonexistent/path/config.yaml")


def test_config_models_default() -> None:
    """Test that models dict has default worker and fixer."""
    config = FactoryConfig()

    assert "worker" in config.models
    assert "fixer" in config.models


def test_config_protected_paths_default() -> None:
    """Test that protected paths has default values."""
    config = FactoryConfig()

    assert len(config.protected_paths.paths) > 0
    assert ".github/**" in config.protected_paths.paths


def test_config_getters() -> None:
    """Test config getter methods."""
    config = FactoryConfig()

    assert config.get_concurrency() == 1
    assert config.get_worker_attempts() == 3
    assert config.get_fixer_attempts() == 2
    assert config.get_per_issue_budget() == 5.0
    assert config.get_daily_budget() == 50.0


def test_config_labels_config() -> None:
    """Test LabelsConfig dataclass."""
    labels = LabelsConfig(
        proposed="agent:proposed",
        queued="agent:ready",
        in_progress="agent:in-progress",
        review="agent:review",
        needs_human="agent:needs-human",
        python="python",
        tests_ok="tests-ok",
    )

    assert labels.queued == "agent:ready"


def test_config_github_config() -> None:
    """Test GitHubConfig dataclass."""
    github = GitHubConfig(
        token_env="MY_TOKEN",
        concurrency=5,
    )

    assert github.token_env == "MY_TOKEN"
    assert github.concurrency == 5


def test_config_caps_config() -> None:
    """Test CapsConfig dataclass."""
    caps = CapsConfig(
        worker_attempts=10,
        fixer_attempts=5,
    )

    assert caps.worker_attempts == 10
    assert caps.fixer_attempts == 5


def test_config_budgets_config() -> None:
    """Test BudgetsConfig dataclass."""
    budgets = BudgetsConfig(
        per_issue=100.0,
        daily=1000.0,
    )

    assert budgets.per_issue == 100.0
    assert budgets.daily == 1000.0


def test_config_gate_config() -> None:
    """Test GateConfig dataclass."""
    gate = GateConfig(
        integrity=type("GateCommandConfig", (), {"timeout": 30})(),
        ruff_check=type("GateCommandConfig", (), {"command": "ruff check .", "timeout": 120})(),
        ruff_format=type(
            "GateCommandConfig", (), {"command": "ruff format --check .", "timeout": 120}
        )(),
        mypy=type("GateCommandConfig", (), {"command": "mypy .", "timeout": 300})(),
        pytest=type("GateCommandConfig", (), {"command": "pytest", "timeout": 600})(),
        issue_test=type("GateCommandConfig", (), {"command": "pytest", "timeout": 300})(),
    )

    assert gate.integrity.timeout == 30
    assert gate.ruff_check.command == "ruff check ."
    assert gate.pytest.timeout == 600
