"""Routes for release stakeholder approval governance workflow."""

from __future__ import annotations

from flask import Blueprint, flash, redirect, render_template, request, url_for

from analyzer.release_analyzer import analyze_release
from database.db import get_db
from models import approval_model
from routes import resolve_release_context
from services import approval_service
from utils.constants import APPROVAL_DECISIONS, REVIEWER_ROLES

approval_bp = Blueprint("approvals", __name__, url_prefix="/approvals")


@approval_bp.route("/")
def list_approvals():
    """Display release approval sign-offs and request form."""
    conn = get_db()
    releases, active_release = resolve_release_context(conn)
    filter_rid = request.args.get("release_id", type=int)
    approvals = approval_model.list_approvals(conn, release_id=filter_rid)
    live_analysis = (
        analyze_release(conn, active_release["id"], save_result=False)
        if active_release
        else None
    )
    return render_template(
        "approvals/approvals.html",
        releases=releases,
        active_release=active_release,
        approvals=approvals,
        live_analysis=live_analysis,
        reviewer_roles=REVIEWER_ROLES,
        filter_release_id=filter_rid,
    )


@approval_bp.route("/request", methods=["POST"])
def request_approval():
    """Create a pending stakeholder approval task."""
    conn = get_db()
    rid = request.form.get("release_id", type=int) or 0
    ok, msg, aid = approval_service.request_approval(
        conn,
        release_id=rid,
        reviewer_name=request.form.get("reviewer_name", ""),
        reviewer_role=request.form.get("reviewer_role", "Release Manager"),
        comments=request.form.get("comments", ""),
    )
    flash(msg, "success" if ok else "danger")
    if ok and aid:
        return redirect(url_for("approvals.approval_details", approval_id=aid))
    return redirect(url_for("approvals.list_approvals", release_id=rid))


@approval_bp.route("/<int:approval_id>")
def approval_details(approval_id: int):
    """Display individual sign-off dossier with live readiness gate status."""
    conn = get_db()
    approval = approval_model.get_approval_by_id(conn, approval_id)
    if not approval:
        flash("Approval record not found.", "warning")
        return redirect(url_for("approvals.list_approvals"))

    live_analysis = analyze_release(conn, approval["release_id"], save_result=False)
    return render_template(
        "approvals/approval_details.html",
        approval=approval,
        live_analysis=live_analysis,
        decisions=APPROVAL_DECISIONS,
    )


@approval_bp.route("/<int:approval_id>/decide", methods=["POST"])
def submit_decision(approval_id: int):
    """Submit approve / changes_requested / rejected decision with blocker protection."""
    conn = get_db()
    ok, msg = approval_service.submit_approval_decision(
        conn,
        approval_id=approval_id,
        decision=request.form.get("decision", "pending"),
        comments=request.form.get("comments", ""),
        checklist_confirmed=request.form.get("checklist_confirmed") == "on",
    )
    flash(msg, "success" if ok else "danger")
    return redirect(url_for("approvals.approval_details", approval_id=approval_id))


@approval_bp.route("/<int:approval_id>/delete", methods=["POST"])
def delete_approval(approval_id: int):
    """Delete an approval task."""
    conn = get_db()
    approval_model.delete_approval(conn, approval_id)
    flash("Approval entry deleted.", "success")
    return redirect(url_for("approvals.list_approvals"))
