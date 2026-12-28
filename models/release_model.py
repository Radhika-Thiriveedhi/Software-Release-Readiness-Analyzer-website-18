"""Database operations for releases, dependencies, analysis results, and history."""

from __future__ import annotations

import json
import sqlite3
from typing import Any, Dict, List, Optional


def create_release(
    conn: sqlite3.Connection,
    project_id: int,
    version: str,
    title: str,
    target_date: str,
    release_type: str = "minor",
    environment: str = "Production",
    status: str = "planning",
    release_manager: str = "Release Manager",
    notes: str = "",
) -> int:
    """Insert a new release and return its ID."""
    cur = conn.execute(
        """
        INSERT INTO releases (
            project_id, version, title, release_type, target_date,
            environment, status, release_manager, notes
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            project_id,
            version,
            title,
            release_type,
            target_date,
            environment,
            status,
            release_manager,
            notes,
        ),
    )
    conn.commit()
    return int(cur.lastrowid)


def get_release_by_id(conn: sqlite3.Connection, release_id: int) -> Optional[Dict[str, Any]]:
    """Fetch a single release joined with project metadata."""
    row = conn.execute(
        """
        SELECT r.*, p.name AS project_name, p.code AS project_code, p.owner AS project_owner
        FROM releases r
        JOIN projects p ON p.id = r.project_id
        WHERE r.id = ?
        """,
        (release_id,),
    ).fetchone()
    return dict(row) if row else None


def get_release_by_project_version(
    conn: sqlite3.Connection, project_id: int, version: str
) -> Optional[Dict[str, Any]]:
    """Lookup release by project and version."""
    row = conn.execute(
        "SELECT * FROM releases WHERE project_id = ? AND version = ?",
        (project_id, version),
    ).fetchone()
    return dict(row) if row else None


def list_releases(
    conn: sqlite3.Connection,
    project_id: Optional[int] = None,
    status: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """List releases joined with project details and latest analysis snapshot."""
    query = """
        SELECT
            r.*,
            p.name AS project_name,
            p.code AS project_code,
            ar.readiness_score AS latest_score,
            ar.decision AS latest_decision,
            ar.risk_level AS latest_risk_level,
            ar.blocker_count AS latest_blocker_count,
            ar.analyzed_at AS latest_analyzed_at
        FROM releases r
        JOIN projects p ON p.id = r.project_id
        LEFT JOIN analysis_results ar ON ar.id = (
            SELECT ar2.id FROM analysis_results ar2
            WHERE ar2.release_id = r.id
            ORDER BY ar2.analyzed_at DESC, ar2.id DESC
            LIMIT 1
        )
        WHERE 1 = 1
    """
    params: List[Any] = []
    if project_id is not None:
        query += " AND r.project_id = ?"
        params.append(project_id)
    if status:
        query += " AND r.status = ?"
        params.append(status)
    query += " ORDER BY r.target_date ASC, r.id DESC"
    rows = conn.execute(query, params).fetchall()
    return [dict(row) for row in rows]


def update_release(
    conn: sqlite3.Connection,
    release_id: int,
    version: str,
    title: str,
    release_type: str,
    target_date: str,
    environment: str,
    status: str,
    release_manager: str,
    notes: str,
) -> bool:
    """Update release fields."""
    cur = conn.execute(
        """
        UPDATE releases
        SET version = ?, title = ?, release_type = ?, target_date = ?,
            environment = ?, status = ?, release_manager = ?, notes = ?,
            updated_at = datetime('now')
        WHERE id = ?
        """,
        (
            version,
            title,
            release_type,
            target_date,
            environment,
            status,
            release_manager,
            notes,
            release_id,
        ),
    )
    conn.commit()
    return cur.rowcount > 0


def update_release_status(conn: sqlite3.Connection, release_id: int, status: str) -> bool:
    """Update only the status column of a release."""
    cur = conn.execute(
        "UPDATE releases SET status = ?, updated_at = datetime('now') WHERE id = ?",
        (status, release_id),
    )
    conn.commit()
    return cur.rowcount > 0


def delete_release(conn: sqlite3.Connection, release_id: int) -> bool:
    """Delete a release and its child records."""
    cur = conn.execute("DELETE FROM releases WHERE id = ?", (release_id,))
    conn.commit()
    return cur.rowcount > 0


# ---- Dependencies ----

def add_dependency(
    conn: sqlite3.Connection,
    release_id: int,
    dependency_name: str,
    dependency_type: str = "service",
    required_version: str = "",
    status: str = "pending",
    owner: str = "Platform Team",
    notes: str = "",
) -> int:
    """Insert a release dependency."""
    cur = conn.execute(
        """
        INSERT INTO release_dependencies (
            release_id, dependency_name, dependency_type, required_version, status, owner, notes
        )
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (release_id, dependency_name, dependency_type, required_version, status, owner, notes),
    )
    conn.commit()
    return int(cur.lastrowid)


def list_dependencies(conn: sqlite3.Connection, release_id: int) -> List[Dict[str, Any]]:
    """List dependencies for a release."""
    rows = conn.execute(
        "SELECT * FROM release_dependencies WHERE release_id = ? ORDER BY id ASC",
        (release_id,),
    ).fetchall()
    return [dict(row) for row in rows]


def update_dependency_status(conn: sqlite3.Connection, dep_id: int, status: str) -> bool:
    """Update dependency status."""
    cur = conn.execute(
        "UPDATE release_dependencies SET status = ? WHERE id = ?",
        (status, dep_id),
    )
    conn.commit()
    return cur.rowcount > 0


def delete_dependency(conn: sqlite3.Connection, dep_id: int) -> bool:
    """Delete a dependency."""
    cur = conn.execute("DELETE FROM release_dependencies WHERE id = ?", (dep_id,))
    conn.commit()
    return cur.rowcount > 0


# ---- Analysis Results & History ----

def save_analysis_result(
    conn: sqlite3.Connection,
    release_id: int,
    report: Dict[str, Any],
    analyzed_by: str = "ReleaseGuard Engine",
    trigger_source: str = "manual",
    notes: str = "",
) -> int:
    """Persist an analysis result and append an entry to analysis_history."""
    cur = conn.execute(
        """
        INSERT INTO analysis_results (
            release_id, readiness_score, decision, risk_level, risk_score,
            blocker_count, rule_pass_count, rule_fail_count,
            requirements_summary_json, tests_summary_json, bugs_summary_json,
            docs_summary_json, dependencies_summary_json,
            rule_results_json, blockers_json, risk_factors_json, recommendations_json,
            analyzed_by
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            release_id,
            report["readiness_score"],
            report["decision"],
            report["risk_level"],
            report["risk_score"],
            report["blocker_count"],
            report["rule_pass_count"],
            report["rule_fail_count"],
            json.dumps(report["requirements_summary"]),
            json.dumps(report["tests_summary"]),
            json.dumps(report["bugs_summary"]),
            json.dumps(report["docs_summary"]),
            json.dumps(report["dependencies_summary"]),
            json.dumps(report["rule_results"]),
            json.dumps(report["blockers"]),
            json.dumps(report["risk_factors"]),
            json.dumps(report["recommendations"]),
            analyzed_by,
        ),
    )
    analysis_id = int(cur.lastrowid)

    conn.execute(
        """
        INSERT INTO analysis_history (
            release_id, analysis_result_id, readiness_score, decision, risk_level,
            blocker_count, open_critical_bugs, test_pass_rate,
            requirements_completion_rate, docs_completion_rate,
            trigger_source, notes
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            release_id,
            analysis_id,
            report["readiness_score"],
            report["decision"],
            report["risk_level"],
            report["blocker_count"],
            report["bugs_summary"].get("open_critical", 0),
            report["tests_summary"].get("pass_rate", 0.0),
            report["requirements_summary"].get("mandatory_completion_rate", 0.0),
            report["docs_summary"].get("required_completion_rate", 0.0),
            trigger_source,
            notes,
        ),
    )
    conn.commit()
    return analysis_id


def _hydrate_analysis_row(row: sqlite3.Row) -> Dict[str, Any]:
    data = dict(row)
    data["requirements_summary"] = json.loads(data.pop("requirements_summary_json", "{}") or "{}")
    data["tests_summary"] = json.loads(data.pop("tests_summary_json", "{}") or "{}")
    data["bugs_summary"] = json.loads(data.pop("bugs_summary_json", "{}") or "{}")
    data["docs_summary"] = json.loads(data.pop("docs_summary_json", "{}") or "{}")
    data["dependencies_summary"] = json.loads(data.pop("dependencies_summary_json", "{}") or "{}")
    data["rule_results"] = json.loads(data.pop("rule_results_json", "[]") or "[]")
    data["blockers"] = json.loads(data.pop("blockers_json", "[]") or "[]")
    data["risk_factors"] = json.loads(data.pop("risk_factors_json", "[]") or "[]")
    data["recommendations"] = json.loads(data.pop("recommendations_json", "[]") or "[]")
    return data


def get_latest_analysis_result(
    conn: sqlite3.Connection, release_id: int
) -> Optional[Dict[str, Any]]:
    """Return latest stored analysis result for a release."""
    row = conn.execute(
        """
        SELECT * FROM analysis_results
        WHERE release_id = ?
        ORDER BY analyzed_at DESC, id DESC
        LIMIT 1
        """,
        (release_id,),
    ).fetchone()
    return _hydrate_analysis_row(row) if row else None


def get_analysis_result_by_id(
    conn: sqlite3.Connection, analysis_id: int
) -> Optional[Dict[str, Any]]:
    """Return stored analysis result by primary key."""
    row = conn.execute("SELECT * FROM analysis_results WHERE id = ?", (analysis_id,)).fetchone()
    return _hydrate_analysis_row(row) if row else None


def list_analysis_history(
    conn: sqlite3.Connection, release_id: Optional[int] = None, limit: int = 30
) -> List[Dict[str, Any]]:
    """Return analysis history snapshots chronologically or across all releases."""
    if release_id is not None:
        rows = conn.execute(
            """
            SELECT ah.*, r.version, r.title AS release_title, p.name AS project_name, p.code AS project_code
            FROM analysis_history ah
            JOIN releases r ON r.id = ah.release_id
            JOIN projects p ON p.id = r.project_id
            WHERE ah.release_id = ?
            ORDER BY ah.recorded_at DESC, ah.id DESC
            LIMIT ?
            """,
            (release_id, limit),
        ).fetchall()
    else:
        rows = conn.execute(
            """
            SELECT ah.*, r.version, r.title AS release_title, p.name AS project_name, p.code AS project_code
            FROM analysis_history ah
            JOIN releases r ON r.id = ah.release_id
            JOIN projects p ON p.id = r.project_id
            ORDER BY ah.recorded_at DESC, ah.id DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
    return [dict(row) for row in rows]
