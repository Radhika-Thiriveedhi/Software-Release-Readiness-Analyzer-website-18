"""Database operations for release requirements."""

from __future__ import annotations

import sqlite3
from typing import Any, Dict, List, Optional


def create_requirement(
    conn: sqlite3.Connection,
    release_id: int,
    req_code: str,
    title: str,
    description: str = "",
    category: str = "functional",
    priority: str = "high",
    status: str = "pending",
    owner: str = "Product Team",
    is_mandatory: int = 1,
    changed_flag: int = 0,
    impact_notes: str = "",
) -> int:
    """Create a release requirement."""
    cur = conn.execute(
        """
        INSERT INTO requirements (
            release_id, req_code, title, description, category, priority,
            status, owner, is_mandatory, changed_flag, impact_notes
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            release_id,
            req_code,
            title,
            description,
            category,
            priority,
            status,
            owner,
            1 if is_mandatory else 0,
            1 if changed_flag else 0,
            impact_notes,
        ),
    )
    conn.commit()
    return int(cur.lastrowid)


def get_requirement_by_id(conn: sqlite3.Connection, req_id: int) -> Optional[Dict[str, Any]]:
    """Fetch a single requirement by ID."""
    row = conn.execute("SELECT * FROM requirements WHERE id = ?", (req_id,)).fetchone()
    return dict(row) if row else None


def get_requirement_by_code(
    conn: sqlite3.Connection, release_id: int, req_code: str
) -> Optional[Dict[str, Any]]:
    """Fetch a requirement by release and req_code."""
    row = conn.execute(
        "SELECT * FROM requirements WHERE release_id = ? AND UPPER(req_code) = UPPER(?)",
        (release_id, req_code),
    ).fetchone()
    return dict(row) if row else None


def list_requirements(
    conn: sqlite3.Connection,
    release_id: int,
    status: Optional[str] = None,
    category: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """List requirements for a release with linked test and bug counts."""
    query = """
        SELECT
            req.*,
            (SELECT COUNT(*) FROM test_cases tc WHERE tc.requirement_id = req.id) AS linked_test_count,
            (SELECT COUNT(*) FROM bugs b WHERE b.requirement_id = req.id AND b.status IN ('open', 'in_progress')) AS open_bug_count
        FROM requirements req
        WHERE req.release_id = ?
    """
    params: List[Any] = [release_id]
    if status:
        query += " AND req.status = ?"
        params.append(status)
    if category:
        query += " AND req.category = ?"
        params.append(category)
    query += " ORDER BY req.is_mandatory DESC, req.req_code ASC"
    rows = conn.execute(query, params).fetchall()
    return [dict(row) for row in rows]


def update_requirement_status(
    conn: sqlite3.Connection, req_id: int, status: str, clear_changed: bool = False
) -> bool:
    """Update requirement status and optionally clear changed_flag when re-verified."""
    if clear_changed:
        cur = conn.execute(
            """
            UPDATE requirements
            SET status = ?, changed_flag = 0, updated_at = datetime('now')
            WHERE id = ?
            """,
            (status, req_id),
        )
    else:
        cur = conn.execute(
            "UPDATE requirements SET status = ?, updated_at = datetime('now') WHERE id = ?",
            (status, req_id),
        )
    conn.commit()
    return cur.rowcount > 0


def toggle_changed_flag(
    conn: sqlite3.Connection, req_id: int, changed_flag: int, impact_notes: str = ""
) -> bool:
    """Mark or clear a requirement as changed for change impact analysis."""
    cur = conn.execute(
        """
        UPDATE requirements
        SET changed_flag = ?, impact_notes = ?, updated_at = datetime('now')
        WHERE id = ?
        """,
        (1 if changed_flag else 0, impact_notes, req_id),
    )
    conn.commit()
    return cur.rowcount > 0


def delete_requirement(conn: sqlite3.Connection, req_id: int) -> bool:
    """Delete a requirement."""
    cur = conn.execute("DELETE FROM requirements WHERE id = ?", (req_id,))
    conn.commit()
    return cur.rowcount > 0
