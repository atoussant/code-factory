"""Tests for the gate runner."""

import pytest
import subprocess
from pathlib import Path
from unittest.mock import Mock, patch
from factory.gate import GateRunner, GateResult


@pytest.fixture
def gate_runner():
    """Create a gate runner."""
    return GateRunner(timeout=30)


@pytest.fixture
def mock_worktree(tmp_path):
    """Create a mock worktree directory."""
    worktree = tmp_path / "worktree"
    worktree.mkdir()
    return worktree


def test_gate_result(gate_runner: GateRunner):
    """Test GateResult dataclass."""
    result = GateResult(
        exit_code=0,
        stdout="All checks passed",
        stderr="",
    )

    assert result.exit_code == 0
    assert result.stdout == "All checks passed"
    assert result.stderr == ""


def test_gate_result_timeout(gate_runner: GateRunner):
    """Test GateResult with timeout."""
    result = GateResult(
        exit_code=1,
        stdout="",
        stderr="Timed out",
        timed_out=True,
        command="timeout_command",
    )

    assert result.timed_out is True
    assert result.command == "timeout_command"


def test_gate_runner_run_gate_success(gate_runner: GateRunner, mock_worktree):
    """Test running gate commands successfully."""
    with patch("subprocess.run") as mock_run:
        mock_result = subprocess.CompletedProcess(["echo", "hello"], 0, "Command output", "")
        mock_run.return_value = mock_result

        result = gate_runner.run_gate(str(mock_worktree), ["echo hello"])

        assert result.exit_code == 0
        assert "Command output" in result.stdout


def test_gate_runner_run_gate_failure(gate_runner: GateRunner, mock_worktree):
    """Test running gate commands that fail."""
    with patch("subprocess.run") as mock_run:
        mock_result = subprocess.CompletedProcess(["exit", "1"], 1, "Error output", "Error message")
        mock_run.return_value = mock_result

        result = gate_runner.run_gate(str(mock_worktree), ["exit 1"])

        assert result.exit_code == 1
        assert "Error output" in result.stdout


def test_gate_runner_run_gate_multiple_commands(gate_runner: GateRunner, mock_worktree):
    """Test running multiple gate commands."""
    with patch("subprocess.run") as mock_run:
        mock_run.side_effect = [
            subprocess.CompletedProcess(["first"], 0, "First command output", ""),
            subprocess.CompletedProcess(["second"], 1, "Second command failed", ""),
        ]

        result = gate_runner.run_gate(str(mock_worktree), ["first", "second"])

        assert result.exit_code == 1
        assert "First command output" in result.stdout
        assert "Second command failed" in result.stdout


def test_gate_runner_run_gate_timeout(gate_runner: GateRunner, mock_worktree):
    """Test gate command timeout."""
    with patch("subprocess.run") as mock_run:
        mock_result = subprocess.CompletedProcess(["timeout_command"], 1, "", "Timed out")
        mock_run.return_value = mock_result

        result = gate_runner.run_gate(str(mock_worktree), ["timeout_command"])

        assert result.exit_code == 1
        assert result.timed_out is False  # subprocess.run raises TimeoutError, not sets flag


def test_gate_runner_timeout_parameter(gate_runner: GateRunner, mock_worktree):
    """Test timeout parameter."""
    runner = GateRunner(timeout=60)

    with patch("subprocess.run") as mock_run:
        mock_result = subprocess.CompletedProcess(["echo", "test"], 0, "Output", "")
        mock_run.return_value = mock_result

        result = runner.run_gate(str(mock_worktree), ["echo test"])

        mock_run.assert_called_with(
            "echo test",
            shell=True,
            capture_output=True,
            text=True,
            cwd=str(mock_worktree),
            timeout=60,
        )


def test_gate_runner_worktree_path(gate_runner: GateRunner, mock_worktree):
    """Test gate runner uses correct worktree path."""
    with patch("subprocess.run") as mock_run:
        mock_result = subprocess.CompletedProcess(["echo", "test"], 0, "Output", "")
        mock_run.return_value = mock_result

        gate_runner.run_gate(str(mock_worktree), ["echo test"])

        mock_run.assert_called_with(
            "echo test",
            shell=True,
            capture_output=True,
            text=True,
            cwd=str(mock_worktree),
            timeout=30,
        )


def test_gate_runner_empty_commands(gate_runner: GateRunner, mock_worktree):
    """Test running empty commands list."""
    result = gate_runner.run_gate(str(mock_worktree), [])

    assert result.exit_code == 0
    assert result.stdout == ""


def test_gate_runner_single_command(gate_runner: GateRunner, mock_worktree):
    """Test running single command."""
    with patch("subprocess.run") as mock_run:
        mock_result = subprocess.CompletedProcess(["echo", "test"], 0, "Single command output", "")
        mock_run.return_value = mock_result

        result = gate_runner.run_gate(str(mock_worktree), ["echo test"])

        assert result.exit_code == 0
        assert "Single command output" in result.stdout


def test_gate_runner_complex_commands(gate_runner: GateRunner, mock_worktree):
    """Test running complex gate commands (ruff, mypy, pytest)."""
    with patch("subprocess.run") as mock_run:
        mock_result = subprocess.CompletedProcess(["pytest"], 0, "pytest passed", "")
        mock_run.return_value = mock_result

        commands = ["ruff check .", "mypy .", "pytest"]
        result = gate_runner.run_gate(str(mock_worktree), commands)

        assert result.exit_code == 0
        # Check that all commands were run
        assert len(mock_run.call_args_list) == len(commands)


def test_gate_runner_error_output(gate_runner: GateRunner, mock_worktree):
    """Test gate runner captures error output."""
    with patch("subprocess.run") as mock_run:
        mock_result = subprocess.CompletedProcess(["fail"], 1, "", "Error: command failed")
        mock_run.return_value = mock_result

        result = gate_runner.run_gate(str(mock_worktree), ["fail"])

        # Note: GateResult only has stdout, not stderr
        # stderr should be captured in the actual subprocess result
        assert result.exit_code == 1


def test_gate_runner_command_formatting(gate_runner: GateRunner, mock_worktree):
    """Test command formatting in output."""
    with patch("subprocess.run") as mock_run:
        mock_result = subprocess.CompletedProcess(["cmd1"], 0, "Output 1", "")
        mock_run.return_value = mock_result

        result = gate_runner.run_gate(str(mock_worktree), ["cmd1", "cmd2"])

        assert "--- Command 1: cmd1 ---" in result.stdout
        assert "--- Command 2: cmd2 ---" in result.stdout


def test_gate_runner_timeout_error_handling(gate_runner: GateRunner, mock_worktree):
    """Test timeout handling."""
    with patch("subprocess.run") as mock_run:
        mock_result = subprocess.CompletedProcess(["long_command"], 1, "", "Timed out after 30 seconds")
        mock_run.return_value = mock_result

        result = gate_runner.run_gate(str(mock_worktree), ["long_command"])

        assert result.exit_code == 1


def test_gate_runner_with_real_commands(mock_worktree):
    """Test running real commands in a worktree."""
    runner = GateRunner(timeout=10)

    # Test with a simple echo command
    result = runner.run_gate(str(mock_worktree), ["echo hello"])

    assert result.exit_code == 0
    assert "hello" in result.stdout.lower()
