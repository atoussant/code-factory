"""GitHub API response models."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any


@dataclass
class GitHubLabel:
    """GitHub label."""

    id: int
    node_id: str
    url: str
    name: str
    color: str
    default: bool
    description: str | None = None


@dataclass
class GitHubIssue:
    """GitHub issue."""

    id: int | str
    node_id: str
    url: str
    repository_url: str
    labels_url: str
    comments_url: str
    events_url: str
    html_url: str
    number: int | str
    title: str
    user: dict[str, Any]
    state: str
    locked: bool
    assignee: dict[str, Any] | None = None
    assignees: list[dict[str, Any]] = field(default_factory=list)
    milestone: dict[str, Any] | None = None
    comments: int | str = 0
    created_at: datetime | str = field(default_factory=datetime.utcnow)
    updated_at: datetime | str = field(default_factory=datetime.utcnow)
    closed_at: datetime | str | None = None
    author_association: str = "NONE"
    active_lock_reason: str | None = None
    body: str | None = None
    labels: list[GitHubLabel] = field(default_factory=list)

    def has_label(self, label_name: str) -> bool:
        """Check if issue has a specific label."""
        return any(label.name == label_name for label in self.labels)

    def has_labels(self, *labels: str) -> bool:
        """Check if issue has all specified labels."""
        return all(self.has_label(label) for label in labels)

    def get_labels(self) -> list[str]:
        """Get list of label names."""
        return [label.name for label in self.labels]

    def add_label(self, label_name: str) -> None:
        """Add a label to the issue."""
        if label_name not in self.get_labels():
            self.labels.append(
                GitHubLabel(
                    id=0,
                    node_id="",
                    url="",
                    name=label_name,
                    color="000000",
                    default=False,
                    description=None,
                )
            )

    def remove_label(self, label_name: str) -> None:
        """Remove a label from the issue."""
        self.labels = [label for label in self.labels if label.name != label_name]

    def get_labels_as_list(self) -> list[str]:
        """Get labels as a list of strings."""
        return [label.name for label in self.labels]

    def __str__(self) -> str:
        """String representation."""
        return f"Issue #{self.number}: {self.title}"


@dataclass
class GitHubComment:
    """GitHub comment."""

    id: int
    node_id: str
    url: str
    html_url: str
    user: dict[str, Any]
    created_at: datetime
    updated_at: datetime
    author_association: str
    body: str
