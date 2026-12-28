"""Database operations for bugs and defects."""

from __future__ import annotations

import sqlite3
from typing import Any, Dict, List, Optional


def create_bug(
    conn: sqlite3.Connection,
    release_id: int,
    bug_code: str,
    title: str,
    description: str = "",
    severity: str = "medium",
    priority: str = "p2",
    status: str = "open",
    component: str = "Core",
    assignee: str = "Unassigned",
    reported_by: str = "QA Engineer",
    requirement_id: Optional[int] = None,
    test_case_id: Optional[int] = None,
    resolved_at: str = "",
) -> int:
    """Insert a bug record."""
    cur = conn.execute(
        """
        INSERT INTO bugs (
            release_id, requirement_id, test_case_id, bug_code, title, description,
            severity, priority, status, component, assignee, reported_by, resolved_at
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            release_id,
            requirement_id,
            test_case_id,
            bug_code,
            title,
            description,
            severity,
            priority,
            status,
            component,
            assignee,
            reported_by,
            resolved_at,
        ),
    )
    conn.commit()
    return int(cur.lastrowid)


def get_bug_by_id(conn: sqlite3.Connection, bug_id: int) -> Optional[Dict[str, Any]]:
    """Fetch a single bug joined with release, project, requirement, and test case."""
    row = conn.execute(
        """
        SELECT
            b.*,
            r.version AS release_version,
            r.title AS release_title,
            p.id AS project_id,
            p.name AS project_name,
            p.code AS project_code,
            req.req_code,
            tc.test_code
        FROM bugs b
        JOIN releases r ON r.id = b.release_id
        JOIN projects p ON p.id = r.project_id
        LEFT JOIN requirements req ON req.id = b.requirement_id
        LEFT JOIN test_cases tc ON tc.id = b.test_case_id
        WHERE b.id = ?
        """,
        (bug_id,),
    ).fetchone()
    return dict(row) if row else None


def list_bugs(
    conn: sqlite3.Connection,
    release_id: int,
    severity: Optional[str] = None,
    status: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """List bugs for a release ordered by severity priority."""
    query = """
        SELECT
            b.*,
            req.req_code,
            tc.test_code
        FROM bugs b
        LEFT JOIN requirements req ON req.id = b.requirement_id
        LEFT JOIN test_cases tc ON tc.id = b.test_case_id
        WHERE b.release_id = ?
    """
    params: List[Any] = [release_id]
    if severity:
        query += " AND b.severity = ?"
        params.append(severity)
    if status:
        query += " AND b.status = ?"
        params.append(status)
    query += """
        ORDER BY
            CASE b.severity
                WHEN 'critical' THEN 1
                WHEN 'high' THEN 2
                WHEN 'medium' THEN 3
                ELSE 4
            END,
            b.id DESC
    """
    rows = conn.execute(query, params).fetchall()
    return [dict(row) for row in rows]


def update_bug_status(
    conn: sqlite3.Connection,
    bug_id: int,
    status: str,
    assignee: Optional[str] = None,
) -> bool:
    """Update bug status and resolved timestamp when closed."""
    resolved_expr = "datetime('now')" if status in ("resolved", "verified", "wont_fix") else "''"
    if assignee is not None:
        cur = conn.execute(
            f"UPDATE bugs SET status = ?, assignee = ?, resolved_at = {resolved_expr} WHERE id = ?",
            (status, assignee, bug_id),
        )
    else:
        cur = conn.execute(
            f"UPDATE bugs SET status = ?, resolved_at = {resolved_expr} WHERE id = ?",
            (status, bug_id),
        )
    conn.commit()
    return cur.rowcount > 0


def delete_bug(conn: sqlite3.Connection, bug_id: int) -> bool:
    """Delete a bug."""
    cur = conn.execute("DELETE FROM bugs WHERE id = ?", (bug_id,))
    conn.commit()
    return cur.rowcount > 0
