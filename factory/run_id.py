"""Run ID generation for the Code Factory."""

from __future__ import annotations

import uuid
from datetime import datetime


class RunIDGenerator:
    """Generate unique run IDs."""

    @staticmethod
    def generate() -> str:
        """Generate a new run ID."""
        return uuid.uuid4().hex[:12]

    @staticmethod
    def format(run_id: str, timestamp: datetime | None = None) -> str:
        """Format run ID with timestamp."""
        ts = timestamp or datetime.utcnow()
        ts_str = ts.strftime("%Y%m%d_%H%M%S")
        return f"{run_id[:8]}-{ts_str}"

    @staticmethod
    def parse(run_id_str: str) -> tuple[str, datetime | None]:
        """Parse formatted run ID string into ID and timestamp."""
        # Try to extract timestamp from formatted string
        parts = run_id_str.rsplit("_", 1)
        if len(parts) == 2 and len(parts[1]) == 8:
            try:
                ts = datetime.strptime(parts[1], "%Y%m%d_%H%M%S")
                return parts[0][:8], ts
            except ValueError:
                pass

        return run_id_str, None


def generate_run_id() -> str:
    """Generate and return a new run ID."""
    return RunIDGenerator.generate()


def format_run_id(run_id: str, timestamp: datetime | None = None) -> str:
    """Format run ID with timestamp for display."""
    return RunIDGenerator.format(run_id, timestamp)
