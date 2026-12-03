"""SQLite database store for run state."""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from pathlib import Path

from factory.config import FactoryConfig


class RunState(Enum):
    """Run states."""

    PROPOSED = "proposed"
    QUEUED = "queued"
    CLAIMED = "claimed"
    IMPLEMENTING = "implementing"
    GATING = "gating"
    FIXING = "fixing"
    PR_OPEN = "pr_open"
    NEEDS_HUMAN = "needs_human"


@dataclass
class RunTransition:
    """A state transition in a run."""

    from_state: RunState
    to_state: RunState
    timestamp: datetime = field(default_factory=datetime.utcnow)
    details: str = ""


@dataclass
class RunAttempt:
    """An attempt at fixing/gating."""

    run_id: str
    step: str  # "worker", "fixer", "gate"
    attempt_number: int
    model: str | None
    status: str  # "success", "failed", "timeout"
    output: str
    cost_usd: float
    timestamp: datetime = field(default_factory=datetime.utcnow)


@dataclass
class Run:
    """A run record."""

    id: int
    run_id: str
    issue_number: int
    state: RunState
    issue_title: str
    issue_body: str | None
    base_sha: str | None
    current_sha: str | None
    worker_model: str | None
    fixer_model: str | None
    worker_attempts: int = 0
    fixer_attempts: int = 0
    total_cost_usd: float = 0.0
    status: str = "running"  # "running", "completed", "failed"
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)
    transitions: list[RunTransition] = field(default_factory=list)
    attempts: list[RunAttempt] = field(default_factory=list)
    failure_summary: str | None = None


def get_db_path(config: FactoryConfig) -> Path:
    """Get the database file path."""
    # Default to .factory directory in project root
    project_root = Path(config.github.token_env).resolve().parent
    db_path = project_root / ".factory" / "runs.db"
    return db_path


def get_connection(db_path: Path | None = None) -> sqlite3.Connection:
    """Get a database connection."""
    if db_path is None:
        db_path = get_db_path(FactoryConfig())

    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    return conn


def init_database(conn: sqlite3.Connection) -> None:
    """Initialize database tables."""
    cursor = conn.cursor()

    # Runs table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS runs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        run_id TEXT UNIQUE NOT NULL,
        issue_number INTEGER NOT NULL,
        state TEXT NOT NULL,
        issue_title TEXT NOT NULL,
        issue_body TEXT,
        base_sha TEXT,
        current_sha TEXT,
        worker_model TEXT,
        fixer_model TEXT,
        worker_attempts INTEGER DEFAULT 0,
        fixer_attempts INTEGER DEFAULT 0,
        total_cost_usd REAL DEFAULT 0.0,
        status TEXT DEFAULT 'running',
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL,
        failure_summary TEXT
    )
    """)

    # Transitions table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS transitions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        run_id TEXT NOT NULL,
        from_state TEXT NOT NULL,
        to_state TEXT NOT NULL,
        details TEXT,
        timestamp TEXT NOT NULL,
        FOREIGN KEY (run_id) REFERENCES runs(run_id)
    )
    """)

    # Attempts table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS attempts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        run_id TEXT NOT NULL,
        step TEXT NOT NULL,
        attempt_number INTEGER NOT NULL,
        model TEXT,
        status TEXT NOT NULL,
        output TEXT,
        cost_usd REAL DEFAULT 0.0,
        timestamp TEXT NOT NULL,
        FOREIGN KEY (run_id) REFERENCES runs(run_id)
    )
    """)

    conn.commit()


def create_run(
    run_id: str,
    issue_number: int,
    issue_title: str,
    issue_body: str | None,
    base_sha: str | None = None,
) -> Run:
    """Create a new run record."""
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        """
    INSERT INTO runs (
        run_id, issue_number, state, issue_title, issue_body,
        base_sha, created_at, updated_at
    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """,
        (
            str(run_id),
            issue_number,
            RunState.CLAIMED.value,
            issue_title,
            issue_body,
            base_sha,
            datetime.utcnow().isoformat(),
            datetime.utcnow().isoformat(),
        ),
    )

    run_id_int = cursor.lastrowid or 0
    conn.commit()

    return Run(
        id=run_id_int,
        run_id=str(run_id_int),
        issue_number=issue_number,
        state=RunState.CLAIMED,
        issue_title=issue_title,
        issue_body=issue_body,
        base_sha=base_sha,
        current_sha=None,
        worker_model=None,
        fixer_model=None,
        status="running",
    )


def get_run(run_id: str) -> Run | None:
    """Get a run by ID."""
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM runs WHERE run_id = ?", (run_id,))
    row = cursor.fetchone()

    if row is None:
        return None

    return row_to_run(row)


def get_run_by_issue_number(issue_number: int) -> Run | None:
    """Get a run by issue number."""
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM runs WHERE issue_number = ?", (issue_number,))
    row = cursor.fetchone()

    if row is None:
        return None

    return row_to_run(row)


def row_to_run(row: sqlite3.Row) -> Run:
    """Convert database row to Run object."""
    if row is None:
        return None

    return Run(
        id=row["id"],
        run_id=row["run_id"],
        issue_number=row["issue_number"],
        state=RunState(row["state"]),
        issue_title=row["issue_title"],
        issue_body=row["issue_body"],
        base_sha=row["base_sha"],
        current_sha=row["current_sha"],
        worker_model=row["worker_model"],
        fixer_model=row["fixer_model"],
        worker_attempts=row["worker_attempts"],
        fixer_attempts=row["fixer_attempts"],
        total_cost_usd=row["total_cost_usd"],
        status=row["status"],
        created_at=datetime.fromisoformat(row["created_at"]),
        updated_at=datetime.fromisoformat(row["updated_at"]),
        failure_summary=row["failure_summary"],
    )


def update_run_state(
    run_id: int,
    state: RunState,
    details: str | None = None,
) -> None:
    """Update run state."""
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        """
    UPDATE runs
    SET state = ?, updated_at = ?
    WHERE id = ?
    """,
        (state.value, datetime.utcnow().isoformat(), run_id),
    )

    conn.commit()


def transition_run_state(
    run_id: int,
    from_state: RunState,
    to_state: RunState,
    details: str | None = None,
) -> None:
    """Record and apply a state transition."""
    conn = get_connection()
    cursor = conn.cursor()

    # Check for illegal transition
    if not is_valid_transition(from_state, to_state):
        conn.rollback()
        raise ValueError(f"Illegal state transition: {from_state} -> {to_state}")

    # Record transition
    cursor.execute(
        """
    INSERT INTO transitions (run_id, from_state, to_state, details, timestamp)
    VALUES (?, ?, ?, ?, ?)
    """,
        (run_id, from_state.value, to_state.value, details or "", datetime.utcnow().isoformat()),
    )

    # Update run state
    update_run_state(run_id, to_state, details)

    conn.commit()


def is_valid_transition(from_state: RunState, to_state: RunState) -> bool:
    """Check if a state transition is valid."""
    # Terminal states
    terminal_states = [RunState.PR_OPEN, RunState.NEEDS_HUMAN]

    if from_state in terminal_states:
        return False

    # Valid transitions
    valid_transitions = {
        RunState.PROPOSED: [RunState.QUEUED],
        RunState.QUEUED: [RunState.CLAIMED],
        RunState.CLAIMED: [RunState.IMPLEMENTING],
        RunState.IMPLEMENTING: [RunState.GATING, RunState.IMPLEMENTING, RunState.NEEDS_HUMAN],
        RunState.GATING: [RunState.PR_OPEN, RunState.FIXING, RunState.NEEDS_HUMAN],
        RunState.FIXING: [RunState.GATING, RunState.NEEDS_HUMAN],
    }

    return to_state in valid_transitions.get(from_state, [])


def add_attempt(
    run_id: int,
    step: str,
    attempt_number: int,
    model: str | None,
    status: str,
    output: str,
    cost_usd: float,
) -> None:
    """Record a run attempt."""
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        """
    INSERT INTO attempts (
        run_id, step, attempt_number, model, status, output, cost_usd, timestamp
    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """,
        (
            run_id,
            step,
            attempt_number,
            model,
            status,
            output,
            cost_usd,
            datetime.utcnow().isoformat(),
        ),
    )

    conn.commit()


def get_attempts(run_id: int) -> list[RunAttempt]:
    """Get all attempts for a run."""
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        """
    SELECT * FROM attempts
    WHERE run_id = ?
    ORDER BY attempt_number
    """,
        (run_id,),
    )

    rows = cursor.fetchall()
    return [row_to_attempt(row) for row in rows]


def row_to_attempt(row: sqlite3.Row) -> RunAttempt:
    """Convert database row to RunAttempt object."""
    if row is None:
        return None

    return RunAttempt(
        run_id=row["run_id"],
        step=row["step"],
        attempt_number=row["attempt_number"],
        model=row["model"],
        status=row["status"],
        output=row["output"],
        cost_usd=row["cost_usd"],
        timestamp=datetime.fromisoformat(row["timestamp"]),
    )


def get_transitions(run_id: int) -> list[RunTransition]:
    """Get all transitions for a run."""
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        """
    SELECT * FROM transitions
    WHERE run_id = ?
    ORDER BY timestamp
    """,
        (run_id,),
    )

    rows = cursor.fetchall()
    return [row_to_transition(row) for row in rows]


def row_to_transition(row: sqlite3.Row) -> RunTransition:
    """Convert database row to RunTransition object."""
    if row is None:
        return None

    return RunTransition(
        from_state=RunState(row["from_state"]),
        to_state=RunState(row["to_state"]),
        details=row["details"],
        timestamp=datetime.fromisoformat(row["timestamp"]),
    )


def get_runs(limit: int = 100) -> list[Run]:
    """Get recent runs."""
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        """
    SELECT * FROM runs
    ORDER BY created_at DESC
    LIMIT ?
    """,
        (limit,),
    )

    rows = cursor.fetchall()
    return [row_to_run(row) for row in rows]


def get_runs_by_state(state: RunState, limit: int = 100) -> list[Run]:
    """Get runs by state."""
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        """
    SELECT * FROM runs
    WHERE state = ?
    ORDER BY created_at DESC
    LIMIT ?
    """,
        (state.value, limit),
    )

    rows = cursor.fetchall()
    return [row_to_run(row) for row in rows]


def get_orphaned_runs() -> list[Run]:
    """Get runs that might be orphaned (in-progress but no worktree)."""
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        """
    SELECT * FROM runs
    WHERE state IN (?, ?, ?, ?)
    ORDER BY created_at
    """,
        (
            RunState.CLAIMED.value,
            RunState.IMPLEMENTING.value,
            RunState.GATING.value,
            RunState.FIXING.value,
        ),
    )

    rows = cursor.fetchall()
    return [row_to_run(row) for row in rows]


def update_run_cost(run_id: int, cost_usd: float) -> None:
    """Update run total cost."""
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        """
    UPDATE runs
    SET total_cost_usd = total_cost_usd + ?,
        updated_at = ?
    WHERE id = ?
    """,
        (cost_usd, datetime.utcnow().isoformat(), run_id),
    )

    conn.commit()


def add_failure_summary(run_id: int, summary: str) -> None:
    """Add failure summary to a run."""
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        """
    UPDATE runs
    SET failure_summary = ?,
        updated_at = ?
    WHERE id = ?
    """,
        (summary, datetime.utcnow().isoformat(), run_id),
    )

    conn.commit()
