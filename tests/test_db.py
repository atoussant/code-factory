"""Tests for the database store."""

import pytest

from factory.db import is_valid_transition, RunState


def test_is_valid_transition() -> None:
    """Test transition validation."""
    # Valid transitions
    assert is_valid_transition(RunState.PROPOSED, RunState.QUEUED)
    assert is_valid_transition(RunState.QUEUED, RunState.CLAIMED)
    assert is_valid_transition(RunState.CLAIMED, RunState.IMPLEMENTING)
    assert is_valid_transition(RunState.IMPLEMENTING, RunState.GATING)
    assert is_valid_transition(RunState.GATING, RunState.PR_OPEN)
    assert is_valid_transition(RunState.GATING, RunState.FIXING)
    # Implementing -> needs_human is valid (worker exhaustion)
    assert is_valid_transition(RunState.IMPLEMENTING, RunState.NEEDS_HUMAN)

    # Invalid transitions
    assert not is_valid_transition(RunState.CLAIMED, RunState.PR_OPEN)
