"""Configuration loader for the Code Factory."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml


@dataclass
class LabelsConfig:
    """GitHub labels configuration."""

    proposed: str = "agent:proposed"
    queued: str = "agent:ready"
    in_progress: str = "agent:in-progress"
    review: str = "agent:review"
    needs_human: str = "agent:needs-human"
    python: str = "python"
    tests_ok: str = "tests-ok"


@dataclass
class GitHubConfig:
    """GitHub API configuration."""

    token_env: str = "GITHUB_TOKEN"
    concurrency: int = 1


@dataclass
class ModelConfig:
    """Model configuration for a tier."""

    provider: str = "ollama"
    model: str = "qwen3.5-9b-mtp-gguf"
    timeout: int = 300
    cost_per_million_tokens: float = 0.001


@dataclass
class CapsConfig:
    """Attempt caps configuration."""

    worker_attempts: int = 3
    fixer_attempts: int = 2


@dataclass
class BudgetsConfig:
    """Budget configuration in USD."""

    per_issue: float = 5.0
    daily: float = 50.0


@dataclass
class GateCommandConfig:
    """Single gate command configuration."""

    command: str = ""
    timeout: int = 120


@dataclass
class GateConfig:
    """Gate command configurations."""

    integrity: GateCommandConfig = field(default_factory=lambda: GateCommandConfig(timeout=60))
    ruff_check: GateCommandConfig = field(
        default_factory=lambda: GateCommandConfig(command="ruff check .", timeout=120)
    )
    ruff_format: GateCommandConfig = field(
        default_factory=lambda: GateCommandConfig(command="ruff format --check .", timeout=120)
    )
    mypy: GateCommandConfig = field(
        default_factory=lambda: GateCommandConfig(command="mypy .", timeout=300)
    )
    pytest: GateCommandConfig = field(
        default_factory=lambda: GateCommandConfig(command="pytest", timeout=600)
    )
    issue_test: GateCommandConfig = field(
        default_factory=lambda: GateCommandConfig(command="pytest", timeout=300)
    )


@dataclass
class ProtectedPathsConfig:
    """Protected paths that agents must not modify."""

    paths: list[str] = field(default_factory=list)


@dataclass
class NotificationConfig:
    """Notification configuration."""

    channel: str = ""
    email: dict[str, Any] = field(
        default_factory=lambda: {
            "enabled": False,
            "smtp_host": "",
            "smtp_port": 587,
            "from_address": "",
            "to_address": "",
        }
    )


@dataclass
class FactoryConfig:
    """Complete factory configuration."""

    labels: LabelsConfig = field(default_factory=LabelsConfig)
    github: GitHubConfig = field(default_factory=GitHubConfig)
    models: dict[str, ModelConfig] = field(default_factory=dict)
    caps: CapsConfig = field(default_factory=CapsConfig)
    budgets: BudgetsConfig = field(default_factory=BudgetsConfig)
    gate: GateConfig = field(default_factory=GateConfig)
    protected_paths: ProtectedPathsConfig = field(default_factory=ProtectedPathsConfig)
    notifications: NotificationConfig = field(default_factory=NotificationConfig)

    def __post_init__(self) -> None:
        """Ensure models dict has worker and fixer."""
        if "worker" not in self.models:
            self.models["worker"] = ModelConfig()
        if "fixer" not in self.models:
            self.models["fixer"] = ModelConfig()

        # Ensure protected paths list is populated
        if not self.protected_paths.paths:
            self.protected_paths.paths = [
                ".github/**",
                ".factory/**",
                "pyproject.toml",
                "ruff.toml",
                "mypy.ini",
                "pytest.ini",
                "setup.cfg",
            ]

    @classmethod
    def from_yaml(cls, path: str | Path) -> FactoryConfig:
        """Load configuration from YAML file."""
        path = Path(path)
        if not path.exists():
            raise FileNotFoundError(f"Config file not found: {path}")

        with open(path, encoding="utf-8") as f:
            data = yaml.safe_load(f) or {}

        return cls._from_dict(data)

    @classmethod
    def _from_dict(cls, data: dict[str, Any]) -> FactoryConfig:
        """Create FactoryConfig from dictionary."""
        return cls(
            labels=LabelsConfig(**data.get("labels", {})),
            github=GitHubConfig(**data.get("github", {})),
            models={k: ModelConfig(**v) for k, v in data.get("models", {}).items()},
            caps=CapsConfig(**data.get("caps", {})),
            budgets=BudgetsConfig(**data.get("budgets", {})),
            gate=GateConfig(**data.get("gate", {})),
            protected_paths=ProtectedPathsConfig(paths=data.get("protected_paths", [])),
            notifications=NotificationConfig(**data.get("notifications", {})),
        )

    @classmethod
    def from_env(cls, config_path: str | Path | None = None) -> FactoryConfig:
        """Load configuration from file or environment."""
        if config_path:
            return cls.from_yaml(config_path)

        config_file = Path(os.environ.get("FACTORY_CONFIG", "factory/config_schema.yaml"))
        if config_file.exists():
            return cls.from_yaml(config_file)

        # Return default config if no file found
        return cls()

    def get_github_token(self) -> str:
        """Get GitHub token from environment."""
        return os.environ.get(self.github.token_env, "")

    def get_worker_model(self) -> ModelConfig:
        """Get worker model configuration."""
        return self.models.get("worker", ModelConfig())

    def get_fixer_model(self) -> ModelConfig:
        """Get fixer model configuration."""
        return self.models.get("fixer", ModelConfig())

    def get_concurrency(self) -> int:
        """Get concurrency limit."""
        return self.github.concurrency

    def get_worker_attempts(self) -> int:
        """Get maximum worker attempts."""
        return self.caps.worker_attempts

    def get_fixer_attempts(self) -> int:
        """Get maximum fixer attempts."""
        return self.caps.fixer_attempts

    def get_per_issue_budget(self) -> float:
        """Get per-issue cost budget."""
        return self.budgets.per_issue

    def get_daily_budget(self) -> float:
        """Get daily cost budget."""
        return self.budgets.daily

    def get_issue_test_command(self) -> str:
        """Get issue-specific test command."""
        return self.gate.issue_test.command


def load_config(config_path: str | Path | None = None) -> FactoryConfig:
    """Convenience function to load configuration."""
    return FactoryConfig.from_env(config_path)
