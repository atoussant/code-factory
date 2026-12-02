"""Tests for the worktree manager."""

from pathlib import Path
from unittest.mock import Mock, patch

import pytest

from factory.worktree import WorktreeConfig, WorktreeManager


@pytest.fixture
def mock_config():
    """Mock factory config."""
    config = Mock()
    config.github.token_env = "/tmp/test-repo"
    return config


@pytest.fixture
def worktree_manager():
    """Create a worktree manager."""
    return WorktreeManager("/tmp/test-repo")


@pytest.fixture
def worktree_config():
    """Sample worktree configuration."""
    return WorktreeConfig(
        repo_path="/tmp/test-repo",
        issue_number=42,
        base_branch="main",
    )


def test_worktree_config_properties(worktree_config: WorktreeConfig):
    """Test worktree config properties."""
    assert worktree_config.worktree_path == Path("/tmp/test-repo/.worktrees/issue-42")
    assert worktree_config.branch_name == "agent/issue-42"


def test_worktree_manager_create_worktree(
    worktree_manager: WorktreeManager, worktree_config: WorktreeConfig
):
    """Test creating a worktree."""
    with patch("subprocess.run") as mock_run:
        mock_run.return_value.returncode = 0
        mock_run.return_value.stdout = ""

        result = worktree_manager.create_worktree(issue_number=42)

        assert result.issue_number == 42
        mock_run.assert_called_once()


def test_worktree_manager_create_worktree_already_exists(worktree_manager: WorktreeManager):
    """Test creating a worktree that already exists."""
    with patch("subprocess.run") as mock_run:
        mock_run.side_effect = RuntimeError("Worktree already exists")

        with pytest.raises(RuntimeError, match="Worktree already exists"):
            worktree_manager.create_worktree(issue_number=42)


def test_worktree_manager_get_base_sha(
    worktree_manager: WorktreeManager, worktree_config: WorktreeConfig
):
    """Test getting base SHA."""
    with patch("subprocess.run") as mock_run:
        mock_result = Mock()
        mock_result.returncode = 0
        mock_result.stdout = "abc123"
        mock_run.return_value = mock_result

        sha = worktree_manager.get_base_sha(worktree_config)

        assert sha == "abc123"


def test_worktree_manager_get_base_sha_failure(
    worktree_manager: WorktreeManager, worktree_config: WorktreeConfig
):
    """Test getting base SHA when merge-base fails."""
    with patch("subprocess.run") as mock_run:
        mock_result = Mock()
        mock_result.returncode = 1
        mock_run.return_value = mock_result

        sha = worktree_manager.get_base_sha(worktree_config)

        assert sha is None


def test_worktree_manager_checkout_worktree(
    worktree_manager: WorktreeManager, worktree_config: WorktreeConfig
):
    """Test checking out a worktree."""
    with patch("subprocess.run") as mock_run:
        mock_run.return_value.returncode = 0

        worktree_manager.checkout_worktree(worktree_config, "abc123")

        mock_run.assert_called_once_with(
            ["git", "checkout", "abc123"],
            capture_output=True,
            text=True,
            cwd=worktree_config.worktree_path,
            timeout=30,
        )


def test_worktree_manager_commit_to_worktree_success(
    worktree_manager: WorktreeManager,
    worktree_config: WorktreeConfig,
):
    """Test committing to a worktree successfully."""
    with patch("subprocess.run") as mock_run:
        # Mock git add -A
        mock_run.side_effect = [
            Mock(returncode=0, stdout=""),  # git add -A
            Mock(returncode=0, stdout="file1.txt"),  # git diff --cached --stat (non-empty)
            Mock(returncode=0, stdout=""),  # git commit
            Mock(returncode=0, stdout="abc123"),  # git rev-parse HEAD
        ]

        success, sha = worktree_manager.commit_to_worktree(worktree_config, "Test commit")

        assert success is True
        assert sha == "abc123"


def test_worktree_manager_commit_to_worktree_no_changes(
    worktree_manager: WorktreeManager,
    worktree_config: WorktreeConfig,
):
    """Test committing when there are no changes."""
    with patch("subprocess.run") as mock_run:
        # Mock git add and empty diff
        mock_run.side_effect = [
            Mock(returncode=0, stdout=""),  # git add -A
            Mock(returncode=0, stdout=""),  # git diff --cached --stat (empty)
            Mock(returncode=1, stderr=""),  # git commit fails
            Mock(returncode=0, stdout=""),  # git rev-parse
        ]

        success, sha = worktree_manager.commit_to_worktree(worktree_config, "Test commit")

        assert success is False
        assert sha == ""


def test_worktree_manager_push_worktree_success(
    worktree_manager: WorktreeManager,
    worktree_config: WorktreeConfig,
):
    """Test pushing a worktree successfully."""
    with patch("subprocess.run") as mock_run:
        mock_result = Mock()
        mock_result.returncode = 0
        mock_run.return_value = mock_result

        result = worktree_manager.push_worktree(worktree_config)

        assert result is True
        mock_run.assert_called_once_with(
            ["git", "push", "origin", "agent/issue-42"],
            capture_output=True,
            text=True,
            cwd=worktree_config.worktree_path,
            timeout=120,
        )


def test_worktree_manager_push_worktree_failure(
    worktree_manager: WorktreeManager,
    worktree_config: WorktreeConfig,
):
    """Test pushing a worktree that fails."""
    with patch("subprocess.run") as mock_run:
        mock_result = Mock()
        mock_result.returncode = 1
        mock_run.return_value = mock_result

        result = worktree_manager.push_worktree(worktree_config)

        assert result is False


def test_worktree_manager_remove_worktree(
    worktree_manager: WorktreeManager, worktree_config: WorktreeConfig
):
    """Test removing a worktree."""
    # First create the worktree directory so it exists
    worktree_path = worktree_config.worktree_path
    worktree_path.mkdir(parents=True, exist_ok=True)

    with patch("subprocess.run") as mock_run:
        mock_result = Mock()
        mock_result.returncode = 0
        mock_run.return_value = mock_result

        result = worktree_manager.remove_worktree(worktree_config)

        assert result is True
        mock_run.assert_called_once_with(
            ["git", "worktree", "remove", str(worktree_path)],
            capture_output=True,
            text=True,
            check=True,
            timeout=60,
        )


def test_worktree_manager_remove_worktree_nonexistent(
    worktree_manager: WorktreeManager,
    worktree_config: WorktreeConfig,
):
    """Test removing a non-existent worktree."""
    # No mock needed - function should return True for non-existent worktrees

    result = worktree_manager.remove_worktree(worktree_config)

    assert result is True


def test_worktree_manager_list_worktrees(worktree_manager: WorktreeManager):
    """Test listing worktrees."""
    # Create mock worktree directories
    import tempfile

    with tempfile.TemporaryDirectory() as tmpdir:
        worktrees_dir = Path(tmpdir) / ".worktrees"
        worktrees_dir.mkdir()
        (worktrees_dir / "issue-1").mkdir()
        (worktrees_dir / "issue-2").mkdir()

        # Patch the repo_path
        worktree_manager.repo_path = Path(tmpdir)

        worktrees = worktree_manager.list_worktrees()

        assert len(worktrees) == 2
        assert worktrees[0].issue_number == 1
        assert worktrees[1].issue_number == 2


def test_worktree_manager_get_worktree_path(worktree_manager: WorktreeManager):
    """Test getting worktree path."""
    with patch("pathlib.Path.exists", return_value=True):
        worktree_path = worktree_manager.get_worktree_path(42)

        assert worktree_path is not None
        assert worktree_path == Path("/tmp/test-repo/.worktrees/issue-42")


def test_worktree_manager_get_worktree_path_not_found(worktree_manager: WorktreeManager):
    """Test getting worktree path when not found."""
    with patch("pathlib.Path.exists", return_value=False) as mock_exists:
        worktree_path = worktree_manager.get_worktree_path(999)

        assert worktree_path is None
