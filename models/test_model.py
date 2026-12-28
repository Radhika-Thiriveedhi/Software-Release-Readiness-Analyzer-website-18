"""Database operations for test cases."""

from __future__ import annotations

import sqlite3
from typing import Any, Dict, List, Optional


def create_test_case(
    conn: sqlite3.Connection,
    release_id: int,
    test_code: str,
    title: str,
    requirement_id: Optional[int] = None,
    suite: str = "regression",
    priority: str = "high",
    status: str = "pending",
    executed_by: str = "",
    duration_seconds: float = 0.0,
    last_run_at: str = "",
    notes: str = "",
) -> int:
    """Create a test case."""
    cur = conn.execute(
        """
        INSERT INTO test_cases (
            release_id, requirement_id, test_code, title, suite, priority,
            status, executed_by, duration_seconds, last_run_at, notes
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            release_id,
            requirement_id,
            test_code,
            title,
            suite,
            priority,
            status,
            executed_by,
            duration_seconds,
            last_run_at,
            notes,
        ),
    )
    conn.commit()
    return int(cur.lastrowid)


def get_test_case_by_id(conn: sqlite3.Connection, test_id: int) -> Optional[Dict[str, Any]]:
    """Fetch a test case by ID."""
    row = conn.execute("SELECT * FROM test_cases WHERE id = ?", (test_id,)).fetchone()
    return dict(row) if row else None


def list_test_cases(
    conn: sqlite3.Connection,
    release_id: int,
    status: Optional[str] = None,
    suite: Optional[str] = None,
    requirement_id: Optional[int] = None,
) -> List[Dict[str, Any]]:
    """List test cases for a release joined with linked requirement code."""
    query = """
        SELECT tc.*, req.req_code, req.title AS requirement_title
        FROM test_cases tc
        LEFT JOIN requirements req ON req.id = tc.requirement_id
        WHERE tc.release_id = ?
    """
    params: List[Any] = [release_id]
    if status:
        query += " AND tc.status = ?"
        params.append(status)
    if suite:
        query += " AND tc.suite = ?"
        params.append(suite)
    if requirement_id is not None:
        query += " AND tc.requirement_id = ?"
        params.append(requirement_id)
    query += " ORDER BY tc.test_code ASC"
    rows = conn.execute(query, params).fetchall()
    return [dict(row) for row in rows]


def update_test_case_status(
    conn: sqlite3.Connection,
    test_id: int,
    status: str,
    executed_by: str = "QA Engineer",
) -> bool:
    """Update execution status of a test case."""
    cur = conn.execute(
        """
        UPDATE test_cases
        SET status = ?, executed_by = ?, last_run_at = datetime('now')
        WHERE id = ?
        """,
        (status, executed_by, test_id),
    )
    conn.commit()
    return cur.rowcount > 0


def delete_test_case(conn: sqlite3.Connection, test_id: int) -> bool:
    """Delete a test case."""
    cur = conn.execute("DELETE FROM test_cases WHERE id = ?", (test_id,))
    conn.commit()
    return cur.rowcount > 0
