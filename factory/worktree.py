"""Git worktree management for the Code Factory."""

from __future__ import annotations

import os
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from factory.config import FactoryConfig


@dataclass
class WorktreeConfig:
    """Configuration for a single worktree."""

    repo_path: str
    issue_number: int
    base_branch: str = "main"
    worktree_branch: str = "agent/issue-{issue_number}"

    @property
    def worktree_path(self) -> Path:
        """Get the path to the worktree."""
        return Path(self.repo_path) / f".worktrees/issue-{self.issue_number}"

    @property
    def branch_name(self) -> str:
        """Get the branch name for this worktree."""
        return self.worktree_branch.format(issue_number=self.issue_number)

    @property
    def base_sha(self) -> str | None:
        """Get the base SHA for this issue."""
        try:
            result = subprocess.run(
                ["git", "merge-base", self.base_branch, self.branch_name],
                capture_output=True,
                text=True,
                check=True,
                cwd=str(self.worktree_path),
                timeout=30,
            )
            return result.stdout.strip()
        except subprocess.CalledProcessError:
            return None


class WorktreeManager:
    """Manage git worktrees for issue implementation."""

    def __init__(self, repo_path: str | Path):
        """Initialize worktree manager.

        Args:
            repo_path: Path to the repository root
        """
        self.repo_path = Path(repo_path)

    def create_worktree(self, issue_number: int) -> WorktreeConfig:
        """Create a new worktree for an issue.

        Args:
            issue_number: The GitHub issue number

        Returns:
            WorktreeConfig for the created worktree

        Raises:
            RuntimeError: If worktree creation fails
        """
        worktree_path = self.repo_path / ".worktrees" / f"issue-{issue_number}"

        # Check if worktree already exists
        if worktree_path.exists():
            raise RuntimeError(f"Worktree already exists for issue {issue_number}")

        # Create the worktree
        subprocess.run(
            ["git", "worktree", "add", str(worktree_path), "-b", self._branch_name(issue_number)],
            capture_output=True,
            text=True,
            check=True,
            timeout=60,
        )

        return WorktreeConfig(
            repo_path=str(self.repo_path),
            issue_number=issue_number,
        )

    def _branch_name(self, issue_number: int) -> str:
        """Generate the branch name for an issue."""
        return f"agent/issue-{issue_number}"

    def get_base_sha(self, worktree_config: WorktreeConfig) -> str | None:
        """Get the merge base SHA for a worktree.

        Args:
            worktree_config: Worktree configuration

        Returns:
            Base SHA or None if not available
        """
        result = subprocess.run(
            ["git", "merge-base", worktree_config.base_branch, worktree_config.branch_name],
            capture_output=True,
            text=True,
            cwd=worktree_config.worktree_path,
            timeout=30,
        )

        if result.returncode != 0:
            return None

        return result.stdout.strip()

    def checkout_worktree(
        self,
        worktree_config: WorktreeConfig,
        commit: str,
    ) -> None:
        """Checkout a specific commit in a worktree.

        Args:
            worktree_config: Worktree configuration
            commit: Commit SHA to checkout
        """
        subprocess.run(
            ["git", "checkout", commit],
            capture_output=True,
            text=True,
            cwd=worktree_config.worktree_path,
            timeout=30,
        )

    def commit_to_worktree(
        self,
        worktree_config: WorktreeConfig,
        message: str,
        files: list[str] | None = None,
    ) -> tuple[bool, str]:
        """Commit changes to a worktree.

        Args:
            worktree_config: Worktree configuration
            message: Commit message
            files: Optional list of files to include (None = all changes)

        Returns:
            Tuple of (success, commit_sha)
        """
        worktree_path = worktree_config.worktree_path

        # Stage changes
        if files:
            subprocess.run(
                ["git", "add"] + files,
                capture_output=True,
                text=True,
                cwd=worktree_path,
                timeout=30,
            )
        else:
            subprocess.run(
                ["git", "add", "-A"],
                capture_output=True,
                text=True,
                cwd=worktree_path,
                timeout=30,
            )

        # Check if there are any changes
        result = subprocess.run(
            ["git", "diff", "--cached", "--stat"],
            capture_output=True,
            text=True,
            cwd=worktree_path,
            timeout=30,
        )

        if not result.stdout.strip():
            return False, ""

        # Commit
        commit_result = subprocess.run(
            ["git", "commit", "-m", message],
            capture_output=True,
            text=True,
            cwd=worktree_path,
            timeout=30,
        )

        if commit_result.returncode != 0:
            return False, commit_result.stderr

        # Get commit SHA
        result = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            capture_output=True,
            text=True,
            cwd=worktree_path,
            timeout=30,
        )

        if result.returncode != 0:
            return False, ""

        return True, result.stdout.strip()

    def push_worktree(
        self,
        worktree_config: WorktreeConfig,
        remote: str = "origin",
        branch: str | None = None,
    ) -> bool:
        """Push a worktree to the remote repository.

        Args:
            worktree_config: Worktree configuration
            remote: Remote name
            branch: Branch to push to (defaults to worktree branch name)

        Returns:
            True if push was successful
        """
        worktree_path = worktree_config.worktree_path

        if branch is None:
            branch = worktree_config.branch_name

        result = subprocess.run(
            ["git", "push", remote, branch],
            capture_output=True,
            text=True,
            cwd=worktree_path,
            timeout=120,
        )

        return result.returncode == 0

    def remove_worktree(self, worktree_config: WorktreeConfig) -> bool:
        """Remove a worktree.

        Args:
            worktree_config: Worktree configuration

        Returns:
            True if removal was successful
        """
        worktree_path = worktree_config.worktree_path

        if not worktree_path.exists():
            return True

        try:
            subprocess.run(
                ["git", "worktree", "remove", str(worktree_path)],
                capture_output=True,
                text=True,
                check=True,
                timeout=60,
            )
            return True
        except subprocess.CalledProcessError:
            # Try manual removal if git command fails
            shutil.rmtree(worktree_path, ignore_errors=True)
            return True

    def list_worktrees(self) -> list[WorktreeConfig]:
        """List all existing worktrees.

        Returns:
            List of WorktreeConfig for each worktree
        """
        worktrees: list[WorktreeConfig] = []
        worktrees_dir = self.repo_path / ".worktrees"

        if not worktrees_dir.exists():
            return worktrees

        for item in worktrees_dir.iterdir():
            if item.is_dir():
                # Extract issue number from directory name
                issue_num_str = item.name.replace("issue-", "")
                try:
                    issue_number = int(issue_num_str)
                    worktrees.append(
                        WorktreeConfig(repo_path=str(self.repo_path), issue_number=issue_number)
                    )
                except ValueError:
                    continue

        return worktrees

    def get_worktree_path(self, issue_number: int) -> Path | None:
        """Get the path to a worktree by issue number.

        Args:
            issue_number: The GitHub issue number

        Returns:
            Path to worktree or None if not found
        """
        worktrees_dir = self.repo_path / ".worktrees"
        worktree_path = worktrees_dir / f"issue-{issue_number}"

        if worktree_path.exists():
            return worktree_path

        return None
