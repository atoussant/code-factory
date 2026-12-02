"""Failure summarizer for the Code Factory."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class SummaryConfig:
    """Configuration for failure summarization."""

    max_size: int = 8192  # Default 8KiB
    max_lines: int = 100


class FailureSummarizer:
    """Summarize gate failures within size budget."""

    def __init__(self, config: SummaryConfig | None = None):
        """Initialize failure summarizer.

        Args:
            config: Optional summary configuration
        """
        self.config = config or SummaryConfig()

    def summarize(self, output: str) -> str:
        """Summarize gate output to failing tests and errors.

        Args:
            output: Raw gate output (stdout from gate commands)

        Returns:
            Summarized output within size budget
        """
        if not output:
            return output

        lines = output.split("\n")
        summary_lines = []
        has_failures = False
        has_errors = False
        total_lines = len(lines)
        max_index = min(self.config.max_lines, total_lines)

        for i, line in enumerate(lines):
            stripped = line.strip()

            # Check for test failure markers (must have FAILED and test_)
            if self._is_test_failure(line):
                summary_lines.append(line)
                has_failures = True

            # Check for traceback start
            elif self._is_traceback_start(line):
                summary_lines.append(line)
                has_failures = True

            # Collect traceback lines
            elif self._is_in_traceback(summary_lines):
                summary_lines.append(line)
                # Stop at traceback end or before size budget exceeded
                if self._is_traceback_end(line) or len(summary_lines) >= max_index:
                    # Add a few lines after traceback end
                    for j in range(min(5, max_index - len(summary_lines))):
                        if len(summary_lines) + j < len(lines):
                            summary_lines.append(lines[len(summary_lines) + j])
                    break

            # Check for assertion error
            elif self._is_assertion_error(line):
                summary_lines.append(line)
                has_failures = True

            # Check for generic error lines (lines starting with "Error")
            elif self._is_generic_error(line):
                summary_lines.append(line)
                has_errors = True

            # Filter out passing tests (only filter if we have failures)
            elif self._is_passing_test(line) and has_failures:
                continue

            # Preserve header lines
            elif self._is_header(line):
                summary_lines.append(line)

            # Skip informational lines when there are no failures
            elif not has_failures and self._is_informational(line):
                continue

            # Limit total lines
            elif len(summary_lines) >= max_index:
                break

        # If no failures or errors found, return original output
        if not has_failures and not has_errors:
            return output

        # Add error summary if any
        if has_errors or has_failures:
            error_msg = self._format_error(summary_lines)
            summary_lines.append("")
            summary_lines.append(error_msg)

        return "\n".join(summary_lines)

    def _is_test_failure(self, line: str) -> bool:
        """Check if line indicates a test failure."""
        return "FAILED" in line and "test_" in line

    def _is_test_error(self, line: str) -> bool:
        """Check if line indicates a test error."""
        return bool("ERROR" in line and "tests/" in line)

    def _is_traceback_start(self, line: str) -> bool:
        """Check if line starts a traceback."""
        return (
            "Traceback" in line
            or "During test run:" in line
            or "During function run:" in line
        )

    def _is_in_traceback(self, lines: list[str]) -> bool:
        """Check if we're currently in a traceback."""
        for line in lines:
            if self._is_traceback_start(line):
                return True
        return False

    def _is_traceback_end(self, line: str) -> bool:
        """Check if line ends a traceback."""
        return line.strip() in ["", "FAILED", "ERROR", "short test summary", "warnings summary"]

    def _is_assertion_error(self, line: str) -> bool:
        """Check if line is an assertion error."""
        return bool("AssertionError" in line and ("tests/" in line or "test_" in line))

    def _is_passing_test(self, line: str) -> bool:
        """Check if line is a passing test."""
        return "PASSED" in line and ("tests/" in line or "test_" in line)

    def _is_generic_error(self, line: str) -> bool:
        """Check if line is a generic error."""
        return line.strip().startswith("Error")

    def _is_header(self, line: str) -> bool:
        """Check if line is a header line."""
        return line.strip().startswith("=")

    def _is_informational(self, line: str) -> bool:
        """Check if line is informational (not an error)."""
        return "All checks passed" in line.lower() or "No issues" in line.lower()

    def _format_error(self, lines: list[str]) -> str:
        """Format error lines into a summary."""
        error_lines = []
        for line in lines:
            stripped = line.strip()
            if stripped and not stripped.startswith("="):
                error_lines.append(stripped)

        seen = set()
        unique_lines = []
        for line in error_lines:
            if line not in seen:
                seen.add(line)
                unique_lines.append(line)

        return f"Error: {'; '.join(unique_lines[:10])}"

    def summarize_pytest(self, output: str) -> str:
        """Summarize pytest output specifically."""
        lines = output.split("\n")
        summary_lines = []
        in_traceback = False

        for i, line in enumerate(lines):
            stripped = line.strip()

            # Skip passing tests
            if "PASSED" in stripped and "tests/" not in stripped:
                continue

            # Check for test failure
            if "FAILED" in stripped and ("tests/" in stripped or "test_" in stripped):
                summary_lines.append(line)
                in_traceback = True

            # Collect traceback
            elif in_traceback:
                summary_lines.append(line)
                # Stop at end markers
                if stripped in ["", "FAILED", "ERROR", "short test summary", "warnings summary"]:
                    in_traceback = False
                    # Add short repr if present
                    if i + 1 < len(lines) and "Short repr" in lines[i + 1]:
                        summary_lines.append(lines[i + 1])
                    break

            # Check for assertion error
            elif "AssertionError" in stripped:
                summary_lines.append(line)

        # Add summary section if present
        if "short test summary" in " ".join(lines):
            summary_idx = lines.index("short test summary")
            for j in range(min(5, len(lines) - summary_idx)):
                if summary_idx + j < len(lines):
                    summary_lines.append(lines[summary_idx + j])

        return "\n".join(summary_lines)

    def summarize_ruff(self, output: str) -> str:
        """Summarize ruff output specifically."""
        lines = output.split("\n")
        summary_lines = []

        for line in lines:
            # Skip informational lines
            if line.strip().startswith("All checks passed"):
                continue

            # Include error lines with line numbers
            if ("E" in line or "F" in line) and ("line" in line.lower() or "unused" in line.lower()):
                summary_lines.append(line)

        return "\n".join(summary_lines)

    def summarize_mypy(self, output: str) -> str:
        """Summarize mypy output specifically."""
        lines = output.split("\n")
        summary_lines = []

        for line in lines:
            stripped = line.strip()

            # Include mypy header
            if "mypy" in line.lower() and not stripped.startswith("Success:"):
                summary_lines.append(line)
                continue

            # Skip informational lines
            if stripped.startswith("Success:"):
                continue

            # Include error lines - check for error keyword or undefined variable
            if "error" in stripped.lower() or ("name" in stripped.lower() and ("is not defined" in stripped or "is defined" in stripped)):
                summary_lines.append(line)

        return "\n".join(summary_lines)

    def summarize_ruff_mypy(self, output: str) -> str:
        """Summarize combined ruff and mypy output."""
        lines = output.split("\n")
        summary_lines = []

        for line in lines:
            stripped = line.strip()

            # Skip informational lines
            if stripped.startswith("All checks passed"):
                continue

            # Include error lines
            if ("E" in line or "F" in line) or ("error" in stripped.lower() and ("name" in stripped.lower() or "is not defined" in stripped)):
                summary_lines.append(line)

        return "\n".join(summary_lines)
