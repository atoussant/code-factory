"""Tests for the failure summarizer."""

import pytest

from factory.summarizer import FailureSummarizer, SummaryConfig


@pytest.fixture
def summarizer():
    """Create a failure summarizer."""
    return FailureSummarizer()


@pytest.fixture
def small_config():
    """Small size config for testing."""
    return SummaryConfig(max_size=100)


@pytest.fixture
def large_config():
    """Large size config for testing."""
    return SummaryConfig(max_size=10000)


def test_summarizer_default_config(summarizer: FailureSummarizer):
    """Test default configuration."""
    assert summarizer.config.max_size == 8192
    assert summarizer.config.max_lines == 100


def test_summarizer_custom_config(summarizer: FailureSummarizer, small_config):
    """Test custom configuration."""
    summarizer.config = small_config
    assert summarizer.config.max_size == 100
    assert summarizer.config.max_lines == 100


def test_summarize_empty_output(summarizer: FailureSummarizer):
    """Test summarizing empty output."""
    result = summarizer.summarize("")
    assert result == ""


def test_summarize_no_failures(summarizer: FailureSummarizer):
    """Test summarizing output with no failures."""
    output = """
All checks passed!
No issues found.
"""
    result = summarizer.summarize(output)
    assert "All checks passed" in result


def test_summarize_pytest_failure(summarizer: FailureSummarizer):
    """Test summarizing pytest failure."""
    output = """
=================================== FAILURES ===================================
__________________________ test_something FAILED __________________________
tests/test_example.py:10 - AssertionError: expected 1, got 2

During test run:
...
"""
    result = summarizer.summarize(output)
    assert "FAILED" in result
    assert "test_something" in result
    assert "AssertionError" in result


def test_summarize_pytest_multiple_failures(summarizer: FailureSummarizer):
    """Test summarizing multiple pytest failures."""
    output = """
=================================== FAILURES ===================================
__________________________ test_first FAILED __________________________
tests/test_example.py:10 - AssertionError

__________________________ test_second FAILED __________________________
tests/test_example.py:20 - ValueError: invalid input

================================ short test summary info ==================
FAILED tests/test_example.py::test_first - AssertionError
FAILED tests/test_example.py::test_second - ValueError
"""
    result = summarizer.summarize(output)
    assert "test_first" in result
    assert "test_second" in result
    assert "AssertionError" in result
    assert "ValueError" in result


def test_summarize_ruff_failure(summarizer: FailureSummarizer):
    """Test summarizing ruff failure."""
    output = """
ruff check .
E501 line too long (100 > 88 characters)
F401 unused import `os`
"""
    result = summarizer.summarize_ruff(output)
    assert "E501" in result
    assert "F401" in result


def test_summarize_mypy_failure(summarizer: FailureSummarizer):
    """Test summarizing mypy failure."""
    output = """
mypy .
error: Name 'undefined_variable' is not defined
tests/test_example.py:15:5
"""
    result = summarizer.summarize_mypy(output)
    assert "error" in result
    assert "undefined_variable" in result


def test_summarize_combined_failure(summarizer: FailureSummarizer):
    """Test summarizing combined gate output."""
    output = """
ruff check .
E501 line too long

mypy .
error: Name 'undefined_variable' is not defined

pytest
=================================== FAILURES ===================================
__________________________ test_something FAILED __________________________
tests/test_example.py:10 - AssertionError

================================ short test summary info ==================
FAILED tests/test_example.py::test_something - AssertionError
"""
    result = summarizer.summarize(output)
    # E501 line should be included as it starts with E and contains "line"
    assert "E501" in result or "line too long" in result
    assert "undefined_variable" in result
    assert "test_something" in result


def test_summarize_size_budget(summarizer: FailureSummarizer, small_config):
    """Test summarizing respects size budget."""
    # Create a large output
    large_output = "Line " * 1000 + "FAILED test_something\n"
    summarizer.config = small_config

    result = summarizer.summarize(large_output)
    assert len(result) <= small_config.max_size


def test_summarize_size_budget_default(summarizer: FailureSummarizer):
    """Test summarizing respects default size budget."""
    large_output = "Line " * 10000 + "FAILED test_something\n"
    result = summarizer.summarize(large_output)
    assert len(result) <= summarizer.config.max_size


def test_summarize_traceback_collection(summarizer: FailureSummarizer):
    """Test summarizing collects traceback lines."""
    output = """
=================================== FAILURES ===================================
__________________________ test_something FAILED __________________________
tests/test_example.py:10 - AssertionError: expected 1, got 2
  File "/path/to/test.py", line 15, in test_something
    result = do_something()
  File "/path/to/module.py", line 20, in do_something
    return undefined_var()
NameError: name 'undefined_var' is not defined
"""
    result = summarizer.summarize(output)
    assert "NameError" in result
    assert "undefined_var" in result
    assert "test_something" in result


def test_summarize_assertion_error(summarizer: FailureSummarizer):
    """Test summarizing assertion errors."""
    output = """
=================================== FAILURES ===================================
__________________________ test_assertion FAILED __________________________
tests/test_example.py:10 - AssertionError: expected 1, got 2
"""
    result = summarizer.summarize(output)
    assert "AssertionError" in result


def test_summarize_error_formatting(summarizer: FailureSummarizer):
    """Test error formatting."""
    output = """
Error 1
Error 2
Error 3
Error 4
Error 5
"""
    result = summarizer.summarize(output)
    assert "Error" in result


def test_summarize_short_repr(summarizer: FailureSummarizer):
    """Test summarizing includes short repr."""
    output = """
=================================== FAILURES ===================================
__________________________ test_something FAILED __________________________
tests/test_example.py:10 - AssertionError: expected 1, got 2
Short repr: AssertionError()
"""
    result = summarizer.summarize(output)
    assert "Short repr" in result


def test_summarize_ruff_mypy_combined(summarizer: FailureSummarizer):
    """Test summarizing combined ruff and mypy output."""
    output = """
ruff check .
E501 line too long
F401 unused import

mypy .
error: Name 'undefined_variable' is not defined
"""
    result = summarizer.summarize_ruff_mypy(output)
    assert "E501" in result
    assert "F401" in result
    assert "undefined_variable" in result


def test_summarize_max_lines(summarizer: FailureSummarizer, small_config):
    """Test summarizing respects max lines."""
    small_config.max_lines = 3
    summarizer.config = small_config

    output = "Line " * 100 + "FAILED test\n"
    result = summarizer.summarize(output)
    lines = result.split("\n")
    assert len(lines) <= small_config.max_lines + 1  # +1 for summary line


def test_summarize_preserves_structure(summarizer: FailureSummarizer):
    """Test summarizing preserves output structure."""
    output = """
=================================== FAILURES ===================================
__________________________ test_something FAILED __________________________
tests/test_example.py:10 - AssertionError
"""
    result = summarizer.summarize(output)
    assert "===================================" in result
    assert "FAILURES" in result


def test_summarize_filters_passing_tests(summarizer: FailureSummarizer):
    """Test summarizing filters out passing tests."""
    output = """
tests/test_example.py::test_first PASSED
tests/test_example.py::test_second PASSED
tests/test_example.py::test_third FAILED
"""
    result = summarizer.summarize(output)
    assert "test_first" not in result
    assert "test_second" not in result
    assert "test_third" in result


def test_summarize_with_long_traceback(summarizer: FailureSummarizer):
    """Test summarizing with long traceback."""
    traceback_lines = "\n  File " * 50 + "undefined_var()\n"
    output = f"""
=================================== FAILURES ===================================
__________________________ test_something FAILED __________________________
tests/test_example.py:10 - AssertionError
{traceback_lines}
"""
    result = summarizer.summarize(output)
    assert "undefined_var" in result
    assert "test_something" in result


def test_summarize_real_pytest_output(summarizer: FailureSummarizer):
    """Test summarizing real pytest output format."""
    output = """
=================================== FAILURES ===================================
__________________________ test_division_by_zero FAILED __________________________ [ 33%]
tests/test_math.py:15 - ZeroDivisionError: division by zero

During test run:
...
"""
    result = summarizer.summarize(output)
    assert "test_division_by_zero" in result
    assert "ZeroDivisionError" in result


def test_summarize_real_ruff_output(summarizer: FailureSummarizer):
    """Test summarizing real ruff output format."""
    output = """
ruff check .
E501 line too long (100 > 88 characters)
F401 unused import `os`
"""
    result = summarizer.summarize_ruff(output)
    assert "E501" in result
    assert "F401" in result


def test_summarize_real_mypy_output(summarizer: FailureSummarizer):
    """Test summarizing real mypy output format."""
    output = """
mypy .
error: Name 'undefined_variable' is not defined
tests/test_example.py:15:5
"""
    result = summarizer.summarize_mypy(output)
    assert "error" in result
    assert "undefined_variable" in result


def test_summarize_no_failures_all_passed(summarizer: FailureSummarizer):
    """Test summarizing when all tests pass."""
    output = """
tests/test_example.py::test_first PASSED
tests/test_example.py::test_second PASSED
tests/test_example.py::test_third PASSED

================================ short test summary info ==================
"""
    result = summarizer.summarize(output)
    assert "FAILED" not in result
    # When all tests pass, the output should still contain "PASSED" for the passing tests
    # The test is checking that no failures are included
    assert result == output


def test_summarize_error_summary(summarizer: FailureSummarizer):
    """Test error summary formatting."""
    output = """
Error 1
Error 2
Error 3
"""
    result = summarizer.summarize(output)
    assert "Error:" in result


def test_summarizer_configurable_patterns(summarizer: FailureSummarizer):
    """Test that patterns can be customized."""
    custom_config = SummaryConfig(
        max_size=1000,
        max_lines=50,
    )
    summarizer.config = custom_config

    assert summarizer.config.max_size == 1000
    assert summarizer.config.max_lines == 50


def test_summarize_multiple_error_types(summarizer: FailureSummarizer):
    """Test summarizing multiple error types."""
    output = """
=================================== FAILURES ===================================
__________________________ test_value_error FAILED __________________________
tests/test_example.py:10 - ValueError: invalid input

__________________________ test_type_error FAILED __________________________
tests/test_example.py:20 - TypeError: unsupported operation

================================ short test summary info ==================
FAILED tests/test_example.py::test_value_error - ValueError
FAILED tests/test_example.py::test_type_error - TypeError
"""
    result = summarizer.summarize(output)
    assert "ValueError" in result
    assert "TypeError" in result
    assert "test_value_error" in result
    assert "test_type_error" in result
