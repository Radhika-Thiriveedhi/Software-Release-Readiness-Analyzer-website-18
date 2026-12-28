"""Database operations for release approval sign-offs."""

from __future__ import annotations

import sqlite3
from typing import Any, Dict, List, Optional


def create_approval(
    conn: sqlite3.Connection,
    release_id: int,
    reviewer_name: str,
    reviewer_role: str,
    decision: str = "pending",
    comments: str = "",
    checklist_confirmed: int = 0,
    analysis_result_id: Optional[int] = None,
) -> int:
    """Create a release approval record."""
    decided_at = "" if decision == "pending" else "datetime('now')"
    if decided_at:
        cur = conn.execute(
            """
            INSERT INTO approvals (
                release_id, analysis_result_id, reviewer_name, reviewer_role,
                decision, comments, checklist_confirmed, decided_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, datetime('now'))
            """,
            (
                release_id,
                analysis_result_id,
                reviewer_name,
                reviewer_role,
                decision,
                comments,
                1 if checklist_confirmed else 0,
            ),
        )
    else:
        cur = conn.execute(
            """
            INSERT INTO approvals (
                release_id, analysis_result_id, reviewer_name, reviewer_role,
                decision, comments, checklist_confirmed
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                release_id,
                analysis_result_id,
                reviewer_name,
                reviewer_role,
                decision,
                comments,
                1 if checklist_confirmed else 0,
            ),
        )
    conn.commit()
    return int(cur.lastrowid)


def get_approval_by_id(conn: sqlite3.Connection, approval_id: int) -> Optional[Dict[str, Any]]:
    """Fetch a single approval record joined with release and project info."""
    row = conn.execute(
        """
        SELECT
            a.*,
            r.version AS release_version,
            r.title AS release_title,
            r.status AS release_status,
            r.target_date,
            p.id AS project_id,
            p.name AS project_name,
            p.code AS project_code
        FROM approvals a
        JOIN releases r ON r.id = a.release_id
        JOIN projects p ON p.id = r.project_id
        WHERE a.id = ?
        """,
        (approval_id,),
    ).fetchone()
    return dict(row) if row else None


def list_approvals(
    conn: sqlite3.Connection, release_id: Optional[int] = None
) -> List[Dict[str, Any]]:
    """List approval sign-off entries for a release or across all releases."""
    query = """
        SELECT
            a.*,
            r.version AS release_version,
            r.title AS release_title,
            r.status AS release_status,
            p.id AS project_id,
            p.name AS project_name,
            p.code AS project_code
        FROM approvals a
        JOIN releases r ON r.id = a.release_id
        JOIN projects p ON p.id = r.project_id
    """
    params: List[Any] = []
    if release_id is not None:
        query += " WHERE a.release_id = ?"
        params.append(release_id)
    query += " ORDER BY a.created_at DESC, a.id DESC"
    rows = conn.execute(query, params).fetchall()
    return [dict(row) for row in rows]


def update_approval_decision(
    conn: sqlite3.Connection,
    approval_id: int,
    decision: str,
    comments: str,
    checklist_confirmed: int,
    analysis_result_id: Optional[int] = None,
) -> bool:
    """Record or update a reviewer's approval decision."""
    cur = conn.execute(
        """
        UPDATE approvals
        SET decision = ?, comments = ?, checklist_confirmed = ?,
            analysis_result_id = COALESCE(?, analysis_result_id),
            decided_at = CASE WHEN ? = 'pending' THEN '' ELSE datetime('now') END
        WHERE id = ?
        """,
        (
            decision,
            comments,
            1 if checklist_confirmed else 0,
            analysis_result_id,
            decision,
            approval_id,
        ),
    )
    conn.commit()
    return cur.rowcount > 0


def delete_approval(conn: sqlite3.Connection, approval_id: int) -> bool:
    """Delete an approval entry."""
    cur = conn.execute("DELETE FROM approvals WHERE id = ?", (approval_id,))
    conn.commit()
    return cur.rowcount > 0
