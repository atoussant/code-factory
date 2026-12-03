"""GitHub API client for the Code Factory."""

from __future__ import annotations

import os
from dataclasses import dataclass
from datetime import datetime
from typing import Any, cast

from factory.github.models import GitHubIssue, GitHubLabel


@dataclass
class GitHubClientConfig:
    """GitHub client configuration."""

    base_url: str = "https://api.github.com"
    token_env: str = "GITHUB_TOKEN"


class GitHubClient:
    """Client for interacting with GitHub API."""

    def __init__(self, config: GitHubClientConfig | None = None) -> None:
        """Initialize GitHub client."""
        self.config = config or GitHubClientConfig()
        self.base_url = self.config.base_url
        self.token = os.environ.get(self.config.token_env)

        if not self.token:
            raise RuntimeError(
                f"GitHub token not found in environment variable: {self.config.token_env}"
            )

        self.headers = {
            "Accept": "application/vnd.github.v3+json",
            "Authorization": f"token {self.token}",
        }

    def get_issue(self, repo: str, issue_number: int | str) -> GitHubIssue:
        """Get a single issue by number."""
        url = f"{self.base_url}/repos/{repo}/issues/{issue_number}"
        response = self._request("GET", url)

        data = response.json()
        return GitHubIssue(**self._parse_issue_data(data))

    def list_issues(
        self,
        repo: str,
        labels: list[str] | None = None,
        state: str = "open",
        per_page: int = 30,
    ) -> list[GitHubIssue]:
        """List issues with optional label filters."""
        url = f"{self.base_url}/repos/{repo}/issues"
        params = {"state": state, "per_page": per_page}

        if labels:
            params["labels"] = ",".join(labels)

        response = self._request("GET", url, params=params)
        issues_data = response.json()

        issues = []
        for data in issues_data:
            issues.append(GitHubIssue(**self._parse_issue_data(data)))

        return issues

    def list_labels(self, repo: str) -> list[GitHubLabel]:
        """List all labels for a repository."""
        url = f"{self.base_url}/repos/{repo}/labels"
        response = self._request("GET", url)
        labels_data = response.json()

        return [GitHubLabel(**label) for label in labels_data]

    def add_labels(self, repo: str, issue_number: int | str, labels: list[str]) -> None:
        """Add labels to an issue."""
        url = f"{self.base_url}/repos/{repo}/issues/{issue_number}/labels"
        self._request("PUT", url, json={"names": labels})

    def remove_labels(self, repo: str, issue_number: int | str, labels: list[str]) -> None:
        """Remove labels from an issue."""
        url = f"{self.base_url}/repos/{repo}/issues/{issue_number}/labels"
        self._request("DELETE", url, json={"names": labels})

    def create_comment(
        self,
        repo: str,
        issue_number: int | str,
        body: str,
    ) -> None:
        """Create a comment on an issue."""
        url = f"{self.base_url}/repos/{repo}/issues/{issue_number}/comments"
        self._request("POST", url, json={"body": body})

    def update_issue(
        self,
        repo: str,
        issue_number: int,
        labels: list[str] | None = None,
        state: str | None = None,
    ) -> None:
        """Update an issue's labels or state."""
        url = f"{self.base_url}/repos/{repo}/issues/{issue_number}"
        payload: dict[str, Any] = {}

        if labels is not None:
            payload["labels"] = labels
        if state is not None:
            payload["state"] = state

        self._request("PATCH", url, json=payload)

    def create_pull_request(
        self,
        repo: str,
        title: str,
        head: str,
        base: str,
        body: str,
        issue_number: int | None = None,
        labels: list[str] | None = None,
    ) -> dict[str, Any]:
        """Create a pull request."""
        url = f"{self.base_url}/repos/{repo}/pulls"
        payload: dict[str, Any] = {
            "title": title,
            "head": head,
            "base": base,
            "body": body,
        }

        if issue_number is not None:
            payload["issue_number"] = str(issue_number)
        if labels is not None:
            payload["labels"] = ",".join(labels)

        response = self._request("POST", url, json=payload)
        return cast("dict[str, Any]", response.json())

    def get_pull_request(self, repo: str, pr_number: int) -> dict[str, Any]:
        """Get a pull request by number."""
        url = f"{self.base_url}/repos/{repo}/pulls/{pr_number}"
        response = self._request("GET", url)
        return cast("dict[str, Any]", response.json())

    def update_pull_request(
        self,
        repo: str,
        pr_number: int,
        state: str | None = None,
        labels: list[str] | None = None,
    ) -> None:
        """Update a pull request's state or labels."""
        url = f"{self.base_url}/repos/{repo}/pulls/{pr_number}"
        payload: dict[str, Any] = {}

        if state is not None:
            payload["state"] = state
        if labels is not None:
            payload["labels"] = labels

        self._request("PATCH", url, json=payload)

    def _request(
        self,
        method: str,
        url: str,
        params: dict[str, Any] | None = None,
        json: dict[str, Any] | None = None,
    ) -> Any:
        """Make an HTTP request to GitHub API."""
        import requests

        response = requests.request(
            method=method,
            url=url,
            headers=self.headers,
            params=params,
            json=json,
        )

        response.raise_for_status()
        return response

    def _parse_issue_data(self, data: dict[str, Any]) -> dict[str, Any]:
        """Parse GitHub issue data into a dictionary."""
        return {
            **data,
            "id": int(data["id"]),
            "number": int(data["number"]),
            "comments": int(data.get("comments", 0)),
        }

    def _parse_datetime(self, dt_str: str | None) -> datetime | None:
        """Parse ISO format datetime string."""
        if not dt_str:
            return None

        from datetime import datetime as dt

        try:
            return dt.fromisoformat(dt_str.replace("Z", "+00:00"))
        except ValueError:
            return None
