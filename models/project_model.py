"""Database operations for projects."""

from __future__ import annotations

import sqlite3
from typing import Any, Dict, List, Optional


def create_project(
    conn: sqlite3.Connection,
    code: str,
    name: str,
    description: str = "",
    owner: str = "Engineering Lead",
    repository_url: str = "",
    environment: str = "Production",
) -> int:
    """Insert a new project and return its ID."""
    cur = conn.execute(
        """
        INSERT INTO projects (code, name, description, owner, repository_url, environment)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (code, name, description, owner, repository_url, environment),
    )
    conn.commit()
    return int(cur.lastrowid)


def get_project_by_id(conn: sqlite3.Connection, project_id: int) -> Optional[Dict[str, Any]]:
    """Fetch a project by primary key."""
    row = conn.execute("SELECT * FROM projects WHERE id = ?", (project_id,)).fetchone()
    return dict(row) if row else None


def get_project_by_code(conn: sqlite3.Connection, code: str) -> Optional[Dict[str, Any]]:
    """Fetch a project by unique code."""
    row = conn.execute("SELECT * FROM projects WHERE UPPER(code) = UPPER(?)", (code,)).fetchone()
    return dict(row) if row else None


def list_projects(conn: sqlite3.Connection) -> List[Dict[str, Any]]:
    """List all projects with release summary counts and latest readiness score."""
    rows = conn.execute(
        """
        SELECT
            p.*,
            COUNT(r.id) AS release_count,
            SUM(CASE WHEN r.status IN ('ready', 'approved', 'released') THEN 1 ELSE 0 END) AS ready_count,
            SUM(CASE WHEN r.status = 'blocked' THEN 1 ELSE 0 END) AS blocked_count,
            SUM(CASE WHEN r.status = 'at_risk' THEN 1 ELSE 0 END) AS at_risk_count
        FROM projects p
        LEFT JOIN releases r ON r.project_id = p.id
        GROUP BY p.id
        ORDER BY p.created_at DESC, p.id DESC
        """
    ).fetchall()
    return [dict(row) for row in rows]


def update_project(
    conn: sqlite3.Connection,
    project_id: int,
    name: str,
    description: str,
    owner: str,
    repository_url: str,
    environment: str,
) -> bool:
    """Update project metadata."""
    cur = conn.execute(
        """
        UPDATE projects
        SET name = ?, description = ?, owner = ?, repository_url = ?, environment = ?,
            updated_at = datetime('now')
        WHERE id = ?
        """,
        (name, description, owner, repository_url, environment, project_id),
    )
    conn.commit()
    return cur.rowcount > 0


def delete_project(conn: sqlite3.Connection, project_id: int) -> bool:
    """Delete a project and cascaded releases."""
    cur = conn.execute("DELETE FROM projects WHERE id = ?", (project_id,))
    conn.commit()
    return cur.rowcount > 0
