# Handoff: Fixing FailureSummarizer to pass all tests

## Phase/task
Fixing `factory/summarizer.py` to pass all 27 unit tests in `tests/test_summarizer.py`. Last complete task: Fixed traceback collection and passing test filtering. Current work: Need to fix 2 failing tests related to error type detection and no-failures behavior.

## Context & goal
The user is working on a Code Factory project that runs gates (ruff, mypy, pytest) to validate code. The `FailureSummarizer` class summarizes gate output to show only failures and errors within a size budget. The goal is to make all 27 tests pass so the summarizer works correctly in production.

## Key decisions made
- Filtering passing tests should only happen when there are failures
- Need to capture all error types including ruff codes (E501, F401)
- Need to collect all traceback lines before section headers
- Size budget is 8192 bytes, max lines is 100

## Current state
25 of 27 tests passing. Two tests failing:
1. `test_summarize_combined_failure` - E501 not being captured
2. `test_summarize_no_failures_all_passed` - "PASSED" appearing in result when there are no failures

## Work in progress (verbatim)
```python
"""Failure summarizer for the Code Factory."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class SummaryConfig:
    """Configuration for failure summarization."""

    max_size: int = 8192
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
        in_traceback = False
        max_lines = self.config.max_lines

        for i, line in enumerate(lines):
            stripped = line.strip()

            # Check for test failure markers (must have FAILED and test_)
            if self._is_test_failure(line):
                summary_lines.append(line)
                has_failures = True
                in_traceback = True

            # Check for "During test run:" - collect it
            elif "During test run:" in line:
                summary_lines.append(line)
                in_traceback = True

            # Collect traceback lines (when in traceback mode)
            elif in_traceback:
                summary_lines.append(line)
                # Stop at section headers (not empty lines)
                if stripped in ["short test summary", "warnings summary"]:
                    in_traceback = False
                    break

            # Check for assertion error
            elif self._is_assertion_error(line):
                summary_lines.append(line)
                has_failures = True

            # Check for generic error lines (lines starting with "Error")
            elif self._is_generic_error(line):
                summary_lines.append(line)
                has_failures = True

            # Check for any error line (contains error type like ValueError, TypeError)
            elif self._is_error_line(line):
                summary_lines.append(line)
                has_failures = True

            # Filter out passing tests ALWAYS (when there are failures)
            elif self._is_passing_test(line) and has_failures:
                continue

            # Preserve header lines
            elif self._is_header(line):
                summary_lines.append(line)

            # Include informational lines when there are no failures
            elif not has_failures and self._is_informational(line):
                summary_lines.append(line)

            # Limit total lines
            elif len(summary_lines) >= max_lines:
                break

        # If no failures or errors found, return original output
        if not has_failures:
            return output

        # Add error summary if any
        error_msg = self._format_error(summary_lines)
        summary_lines.append("")
        summary_lines.append(error_msg)

        # Truncate to size budget
        result = "\n".join(summary_lines)
        max_size = self.config.max_size
        if len(result) > max_size:
            result = result[:max_size]

        return result

    def _is_test_failure(self, line: str) -> bool:
        """Check if line indicates a test failure."""
        return "FAILED" in line and "test_" in line

    def _is_traceback_start(self, line: str) -> bool:
        """Check if line starts a traceback."""
        return "Traceback" in line or "During test run:" in line or "During function run:" in line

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

    def _is_error_line(self, line: str) -> bool:
        """Check if line contains an error (ValueError, TypeError, etc.)."""
        stripped = line.strip()
        # Check for error types (ValueError, TypeError, ZeroDivisionError, etc.)
        # Look for pattern: "ErrorType: message" or "ErrorType - message"
        import re
        error_pattern = r"(?:ValueError|TypeError|ZeroDivisionError|NameError|AttributeError|IndexError|RuntimeError|KeyError)"
        if re.search(error_pattern, line):
            return True
        # Also check if line contains ":" followed by error-like text
        if ":" in line and ("error" in line.lower() or "invalid" in line.lower() or "unsupported" in line.lower()):
            return True
        return False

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
            # Don't include header lines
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

            if "PASSED" in stripped and "tests/" not in stripped:
                continue

            if "FAILED" in stripped and ("tests/" in stripped or "test_" in stripped):
                summary_lines.append(line)
                in_traceback = True

            elif in_traceback:
                summary_lines.append(line)
                if stripped in ["", "FAILED", "ERROR", "short test summary", "warnings summary"]:
                    in_traceback = False
                    if i + 1 < len(lines) and "Short repr" in lines[i + 1]:
                        summary_lines.append(lines[i + 1])
                    break

            elif "AssertionError" in stripped:
                summary_lines.append(line)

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
            if line.strip().startswith("All checks passed"):
                continue

            if ("E" in line or "F" in line) and ("line" in line.lower() or "unused" in line.lower()):
                summary_lines.append(line)

        return "\n".join(summary_lines)

    def summarize_mypy(self, output: str) -> str:
        """Summarize mypy output specifically."""
        lines = output.split("\n")
        summary_lines = []

        for line in lines:
            stripped = line.strip()

            if "mypy" in line.lower() and not stripped.startswith("Success:"):
                summary_lines.append(line)
                continue

            if stripped.startswith("Success:"):
                continue

            if "error" in stripped.lower() or ("name" in stripped.lower() and ("is not defined" in stripped or "is defined" in stripped)):
                summary_lines.append(line)

        return "\n".join(summary_lines)

    def summarize_ruff_mypy(self, output: str) -> str:
        """Summarize combined ruff and mypy output."""
        lines = output.split("\n")
        summary_lines = []

        for line in lines:
            stripped = line.strip()

            if stripped.startswith("All checks passed"):
                continue

            if ("E" in line or "F" in line) or ("error" in stripped.lower() and ("name" in stripped.lower() or "is not defined" in stripped)):
                summary_lines.append(line)

        return "\n".join(summary_lines)
```

## Rejected paths
- Filtering passing tests when there are no failures (test expects original output)
- Breaking traceback collection on empty lines (should stop on section headers only)
- Only capturing Python error types (need to capture ruff codes like E501)

## Tone & working preferences
- Be precise with test requirements
- Show full code when making changes
- Test thoroughly before committing

## Immediate next step
Fix `_is_error_line` to capture ruff codes (E501, F401) and fix the no-failures-all-passed test by ensuring original output is returned when there are no failures.
