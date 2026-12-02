"""Gate runner for the Code Factory."""

from __future__ import annotations

import subprocess
from dataclasses import dataclass
from typing import Optional


@dataclass
class GateResult:
    """Result of a gate execution."""

    exit_code: int
    stdout: str
    stderr: str
    timed_out: bool = False
    command: str = ""


class GateRunner:
    """Run gate commands in a worktree."""

    def __init__(self, timeout: int = 300):
        """Initialize gate runner.

        Args:
            timeout: Command timeout in seconds (default 5 minutes)
        """
        self.timeout = timeout

    def run_gate(
        self,
        worktree_path: str,
        commands: list[str],
    ) -> GateResult:
        """Run gate commands in a worktree.

        Args:
            worktree_path: Path to the worktree
            commands: List of gate commands to run

        Returns:
            GateResult with exit code, stdout, stderr, and timeout status
        """
        all_output = ""
        exit_code = 0

        for i, cmd in enumerate(commands):
            output = self._run_command(cmd, worktree_path)
            all_output += f"\n--- Command {i + 1}: {cmd} ---\n"
            all_output += output.stdout

            if output.returncode != 0:
                exit_code = output.returncode

        return GateResult(
            exit_code=exit_code,
            stdout=all_output,
            stderr="",
        )

    def _run_command(
        self,
        command: str,
        worktree_path: str,
    ) -> subprocess.CompletedProcess:
        """Run a single command.

        Args:
            command: Command to run
            worktree_path: Working directory

        Returns:
            CompletedProcess with output

        Raises:
            TimeoutError: If command times out
        """
        result = subprocess.run(
            command,
            shell=True,
            capture_output=True,
            text=True,
            cwd=worktree_path,
            timeout=self.timeout,
        )

        return result
