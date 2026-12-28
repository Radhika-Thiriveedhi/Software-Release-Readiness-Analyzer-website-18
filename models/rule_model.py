"""Database operations for configurable release rules."""

from __future__ import annotations

import sqlite3
from typing import Any, Dict, List, Optional


def create_rule(
    conn: sqlite3.Connection,
    name: str,
    rule_key: str,
    category: str,
    metric: str,
    operator: str,
    threshold_value: float,
    weight: float = 10.0,
    is_blocker: int = 0,
    is_active: int = 1,
    description: str = "",
    release_id: Optional[int] = None,
) -> int:
    """Create a global or release-specific release gate rule."""
    cur = conn.execute(
        """
        INSERT INTO release_rules (
            release_id, rule_key, name, category, metric, operator,
            threshold_value, weight, is_blocker, is_active, description
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            release_id,
            rule_key,
            name,
            category,
            metric,
            operator,
            float(threshold_value),
            float(weight),
            1 if is_blocker else 0,
            1 if is_active else 0,
            description,
        ),
    )
    conn.commit()
    return int(cur.lastrowid)


def get_rule_by_id(conn: sqlite3.Connection, rule_id: int) -> Optional[Dict[str, Any]]:
    """Fetch a rule by ID."""
    row = conn.execute("SELECT * FROM release_rules WHERE id = ?", (rule_id,)).fetchone()
    return dict(row) if row else None


def list_rules(
    conn: sqlite3.Connection,
    release_id: Optional[int] = None,
    include_global: bool = True,
) -> List[Dict[str, Any]]:
    """List configured rules ordered by blocker status and category."""
    if release_id is not None and include_global:
        rows = conn.execute(
            """
            SELECT rr.*, r.version AS release_version, p.code AS project_code
            FROM release_rules rr
            LEFT JOIN releases r ON r.id = rr.release_id
            LEFT JOIN projects p ON p.id = r.project_id
            WHERE rr.release_id IS NULL OR rr.release_id = ?
            ORDER BY rr.is_active DESC, rr.is_blocker DESC, rr.category ASC, rr.id ASC
            """,
            (release_id,),
        ).fetchall()
    elif release_id is not None:
        rows = conn.execute(
            """
            SELECT rr.*, r.version AS release_version, p.code AS project_code
            FROM release_rules rr
            LEFT JOIN releases r ON r.id = rr.release_id
            LEFT JOIN projects p ON p.id = r.project_id
            WHERE rr.release_id = ?
            ORDER BY rr.is_active DESC, rr.is_blocker DESC, rr.id ASC
            """,
            (release_id,),
        ).fetchall()
    else:
        rows = conn.execute(
            """
            SELECT rr.*, r.version AS release_version, p.code AS project_code
            FROM release_rules rr
            LEFT JOIN releases r ON r.id = rr.release_id
            LEFT JOIN projects p ON p.id = r.project_id
            ORDER BY rr.release_id IS NOT NULL, rr.is_active DESC, rr.is_blocker DESC, rr.category ASC, rr.id ASC
            """
        ).fetchall()
    return [dict(row) for row in rows]


def get_active_rules_for_release(
    conn: sqlite3.Connection, release_id: int
) -> List[Dict[str, Any]]:
    """Fetch active rules applicable to a release; release-specific overrides global rule_key."""
    rows = conn.execute(
        """
        SELECT * FROM release_rules
        WHERE is_active = 1 AND (release_id IS NULL OR release_id = ?)
        ORDER BY release_id IS NOT NULL ASC, is_blocker DESC, id ASC
        """,
        (release_id,),
    ).fetchall()
    by_key: Dict[str, Dict[str, Any]] = {}
    for row in rows:
        item = dict(row)
        by_key[item["rule_key"]] = item
    return list(by_key.values())


def update_rule(
    conn: sqlite3.Connection,
    rule_id: int,
    name: str,
    category: str,
    metric: str,
    operator: str,
    threshold_value: float,
    weight: float,
    is_blocker: int,
    is_active: int,
    description: str,
    release_id: Optional[int] = None,
) -> bool:
    """Update an existing release rule."""
    cur = conn.execute(
        """
        UPDATE release_rules
        SET release_id = ?, name = ?, category = ?, metric = ?, operator = ?,
            threshold_value = ?, weight = ?, is_blocker = ?, is_active = ?,
            description = ?, updated_at = datetime('now')
        WHERE id = ?
        """,
        (
            release_id,
            name,
            category,
            metric,
            operator,
            float(threshold_value),
            float(weight),
            1 if is_blocker else 0,
            1 if is_active else 0,
            description,
            rule_id,
        ),
    )
    conn.commit()
    return cur.rowcount > 0


def toggle_rule_active(conn: sqlite3.Connection, rule_id: int) -> Optional[int]:
    """Flip active flag of a rule and return new state."""
    row = conn.execute("SELECT is_active FROM release_rules WHERE id = ?", (rule_id,)).fetchone()
    if not row:
        return None
    new_state = 0 if row["is_active"] else 1
    conn.execute(
        "UPDATE release_rules SET is_active = ?, updated_at = datetime('now') WHERE id = ?",
        (new_state, rule_id),
    )
    conn.commit()
    return new_state


def delete_rule(conn: sqlite3.Connection, rule_id: int) -> bool:
    """Delete a rule."""
    cur = conn.execute("DELETE FROM release_rules WHERE id = ?", (rule_id,))
    conn.commit()
    return cur.rowcount > 0
