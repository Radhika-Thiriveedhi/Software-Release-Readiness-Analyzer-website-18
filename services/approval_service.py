"""Approval governance workflow enforcing readiness gate compliance."""

from __future__ import annotations

import sqlite3
from typing import Optional, Tuple

from analyzer.release_analyzer import analyze_release
from models import approval_model, release_model
from utils.constants import APPROVAL_DECISIONS, REVIEWER_ROLES
from utils.validators import validate_non_empty


def request_approval(
    conn: sqlite3.Connection,
    release_id: int,
    reviewer_name: str,
    reviewer_role: str,
    comments: str = "",
) -> Tuple[bool, str, Optional[int]]:
    """Create a pending reviewer sign-off request linked to latest readiness analysis."""
    release = release_model.get_release_by_id(conn, release_id)
    if not release:
        return False, "Release not found.", None

    ok_name, name_or_err = validate_non_empty(reviewer_name, "Reviewer name", max_len=100)
    if not ok_name:
        return False, name_or_err, None

    role = reviewer_role if reviewer_role in REVIEWER_ROLES else "Release Manager"
    latest = release_model.get_latest_analysis_result(conn, release_id)
    analysis_id = latest["id"] if latest else None

    aid = approval_model.create_approval(
        conn,
        release_id=release_id,
        reviewer_name=name_or_err,
        reviewer_role=role,
        decision="pending",
        comments=(comments or "").strip(),
        checklist_confirmed=0,
        analysis_result_id=analysis_id,
    )
    return True, f"Approval request assigned to {name_or_err} ({role}).", aid


def submit_approval_decision(
    conn: sqlite3.Connection,
    approval_id: int,
    decision: str,
    comments: str,
    checklist_confirmed: bool,
) -> Tuple[bool, str]:
    """Record a reviewer sign-off while blocking approval on BLOCKED releases."""
    approval = approval_model.get_approval_by_id(conn, approval_id)
    if not approval:
        return False, "Approval record not found."

    if decision not in APPROVAL_DECISIONS:
        return False, "Invalid approval decision."

    # Run a fresh non-destructive readiness check before allowing 'approved'.
    live_analysis = analyze_release(conn, approval["release_id"], save_result=False)
    if decision == "approved":
        if not checklist_confirmed:
            return False, "You must confirm the release checklist before approving deployment."
        if live_analysis["decision"] == "BLOCKED":
            return (
                False,
                f"Approval blocked: release has {live_analysis['blocker_count']} active blocker(s) "
                f"(readiness {live_analysis['readiness_score']}%). Resolve blockers before approving.",
            )

    latest = release_model.get_latest_analysis_result(conn, approval["release_id"])
    analysis_id = latest["id"] if latest else None

    approval_model.update_approval_decision(
        conn,
        approval_id=approval_id,
        decision=decision,
        comments=(comments or "").strip(),
        checklist_confirmed=1 if checklist_confirmed else 0,
        analysis_result_id=analysis_id,
    )

    # Synchronize release status based on full approval board state.
    all_approvals = approval_model.list_approvals(conn, approval["release_id"])
    if decision == "rejected":
        release_model.update_release_status(conn, approval["release_id"], "rejected")
    elif all_approvals and all(a["decision"] == "approved" for a in all_approvals):
        release_model.update_release_status(conn, approval["release_id"], "approved")
    elif decision == "changes_requested":
        release_model.update_release_status(
            conn,
            approval["release_id"],
            "blocked" if live_analysis["decision"] == "BLOCKED" else "at_risk",
        )

    return True, f"Approval status updated to '{decision}'."
