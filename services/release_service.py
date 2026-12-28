"""Business logic for releases, dashboard metrics, dependencies, and status tracking."""

from __future__ import annotations

import sqlite3
from typing import Any, Dict, List, Optional, Tuple

from analyzer.release_analyzer import analyze_release
from models import approval_model, document_model, project_model, release_model
from utils.constants import (
    DEPENDENCY_STATUSES,
    DEPENDENCY_TYPES,
    DOC_TYPES,
    RELEASE_ENVIRONMENTS,
    RELEASE_STATUSES,
    RELEASE_TYPES,
)
from utils.validators import validate_date_str, validate_non_empty, validate_version_str


def create_release(
    conn: sqlite3.Connection,
    project_id: int,
    version: str,
    title: str,
    target_date: str,
    release_type: str = "minor",
    environment: str = "Production",
    release_manager: str = "Release Manager",
    notes: str = "",
    seed_standard_docs: bool = True,
) -> Tuple[bool, str, Optional[int]]:
    """Validate and create a release, optionally initializing mandatory doc checklist."""
    if not project_model.get_project_by_id(conn, project_id):
        return False, "Selected project does not exist.", None

    ok_ver, ver_or_err = validate_version_str(version)
    if not ok_ver:
        return False, ver_or_err, None

    ok_title, title_or_err = validate_non_empty(title, "Release title", max_len=140)
    if not ok_title:
        return False, title_or_err, None

    ok_date, date_or_err = validate_date_str(target_date, "Target date")
    if not ok_date:
        return False, date_or_err, None

    if release_model.get_release_by_project_version(conn, project_id, ver_or_err):
        return False, f"Version '{ver_or_err}' already exists for this project.", None

    rtype = release_type if release_type in RELEASE_TYPES else "minor"
    env = environment if environment in RELEASE_ENVIRONMENTS else "Production"
    mgr = (release_manager or "").strip() or "Release Manager"

    rid = release_model.create_release(
        conn,
        project_id=project_id,
        version=ver_or_err,
        title=title_or_err,
        target_date=date_or_err,
        release_type=rtype,
        environment=env,
        status="planning",
        release_manager=mgr,
        notes=(notes or "").strip(),
    )

    if seed_standard_docs:
        default_doc_types = ("release_notes", "test_report", "security_audit", "rollback_plan")
        doc_labels = dict(DOC_TYPES)
        for dtype in default_doc_types:
            document_model.create_document(
                conn,
                release_id=rid,
                doc_type=dtype,
                title=f"{doc_labels.get(dtype, dtype)} ({ver_or_err})",
                required=1,
                status="missing",
            )

    return True, f"Release {ver_or_err} created.", rid


def list_releases(
    conn: sqlite3.Connection,
    project_id: Optional[int] = None,
    status: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """List releases with latest analysis results."""
    return release_model.list_releases(conn, project_id=project_id, status=status)


def get_release_overview(conn: sqlite3.Connection, release_id: int) -> Optional[Dict[str, Any]]:
    """Return release, latest stored or live analysis, dependencies, approvals, and history."""
    release = release_model.get_release_by_id(conn, release_id)
    if not release:
        return None
    latest_analysis = release_model.get_latest_analysis_result(conn, release_id)
    if latest_analysis is None:
        latest_analysis = analyze_release(
            conn, release_id, save_result=False, trigger_source="preview"
        )
    dependencies = release_model.list_dependencies(conn, release_id)
    approvals = approval_model.list_approvals(conn, release_id)
    history = release_model.list_analysis_history(conn, release_id=release_id, limit=15)
    return {
        "release": release,
        "analysis": latest_analysis,
        "dependencies": dependencies,
        "approvals": approvals,
        "history": history,
    }


def update_release_details(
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
) -> Tuple[bool, str]:
    """Update release metadata."""
    existing = release_model.get_release_by_id(conn, release_id)
    if not existing:
        return False, "Release not found."
    ok_ver, ver_or_err = validate_version_str(version)
    if not ok_ver:
        return False, ver_or_err
    ok_title, title_or_err = validate_non_empty(title, "Release title", max_len=140)
    if not ok_title:
        return False, title_or_err
    ok_date, date_or_err = validate_date_str(target_date, "Target date")
    if not ok_date:
        return False, date_or_err

    dup = release_model.get_release_by_project_version(conn, existing["project_id"], ver_or_err)
    if dup and dup["id"] != release_id:
        return False, f"Version '{ver_or_err}' already exists on this project."

    rtype = release_type if release_type in RELEASE_TYPES else existing["release_type"]
    env = environment if environment in RELEASE_ENVIRONMENTS else existing["environment"]
    st = status if status in RELEASE_STATUSES else existing["status"]

    release_model.update_release(
        conn,
        release_id,
        ver_or_err,
        title_or_err,
        rtype,
        date_or_err,
        env,
        st,
        (release_manager or "").strip() or existing["release_manager"],
        (notes or "").strip(),
    )
    return True, "Release details updated."


def add_dependency(
    conn: sqlite3.Connection,
    release_id: int,
    dependency_name: str,
    dependency_type: str = "service",
    required_version: str = "",
    status: str = "pending",
    owner: str = "Platform Team",
    notes: str = "",
) -> Tuple[bool, str]:
    """Add an external/service/migration dependency to a release."""
    ok, name_or_err = validate_non_empty(dependency_name, "Dependency name", max_len=120)
    if not ok:
        return False, name_or_err
    dtype = dependency_type if dependency_type in DEPENDENCY_TYPES else "service"
    st = status if status in DEPENDENCY_STATUSES else "pending"
    release_model.add_dependency(
        conn,
        release_id,
        name_or_err,
        dtype,
        (required_version or "").strip(),
        st,
        (owner or "").strip() or "Platform Team",
        (notes or "").strip(),
    )
    return True, f"Dependency '{name_or_err}' added."


def get_dashboard_summary(conn: sqlite3.Connection) -> Dict[str, Any]:
    """Aggregate high-level release governance metrics for the main Dashboard."""
    projects = project_model.list_projects(conn)
    releases = release_model.list_releases(conn)
    history = release_model.list_analysis_history(conn, release_id=None, limit=12)

    ready_count = 0
    at_risk_count = 0
    blocked_count = 0
    scored_values: List[float] = []

    for rel in releases:
        dec = (rel.get("latest_decision") or "").upper()
        st = (rel.get("status") or "").lower()
        if dec == "READY" or st in ("ready", "approved", "released"):
            ready_count += 1
        elif dec == "BLOCKED" or st == "blocked":
            blocked_count += 1
        elif dec == "AT_RISK" or st == "at_risk":
            at_risk_count += 1
        if rel.get("latest_score") is not None:
            scored_values.append(float(rel["latest_score"]))

    avg_readiness = round(sum(scored_values) / len(scored_values), 1) if scored_values else 0.0

    open_crit_row = conn.execute(
        "SELECT COUNT(*) AS cnt FROM bugs WHERE severity = 'critical' AND status IN ('open', 'in_progress')"
    ).fetchone()
    open_critical_bugs = open_crit_row["cnt"] if open_crit_row else 0

    pending_approvals_row = conn.execute(
        "SELECT COUNT(*) AS cnt FROM approvals WHERE decision = 'pending'"
    ).fetchone()
    pending_approvals = pending_approvals_row["cnt"] if pending_approvals_row else 0

    return {
        "total_projects": len(projects),
        "total_releases": len(releases),
        "ready_releases": ready_count,
        "at_risk_releases": at_risk_count,
        "blocked_releases": blocked_count,
        "avg_readiness_score": avg_readiness,
        "open_critical_bugs": open_critical_bugs,
        "pending_approvals": pending_approvals,
        "projects": projects,
        "releases": releases,
        "recent_history": history,
    }
