"""Routes for bug tracking, defect details, resolution, and CSV import."""

from __future__ import annotations

from flask import Blueprint, flash, redirect, render_template, request, url_for

from database.db import get_db
from models import bug_model, requirement_model, test_model
from routes import resolve_release_context
from services import bug_service
from utils.constants import BUG_PRIORITIES, BUG_SEVERITIES, BUG_STATUSES

bug_bp = Blueprint("bugs", __name__, url_prefix="/bugs")


@bug_bp.route("/")
def list_bugs():
    """List defects for the active release with severity and status filters."""
    conn = get_db()
    releases, active_release = resolve_release_context(conn)
    sev_filter = (request.args.get("severity") or "").strip() or None
    st_filter = (request.args.get("status") or "").strip() or None

    bugs = []
    summary = None
    if active_release:
        bugs = bug_model.list_bugs(
            conn, active_release["id"], severity=sev_filter, status=st_filter
        )
        summary = bug_service.get_bug_summary(conn, active_release["id"])

    return render_template(
        "bugs/bugs.html",
        releases=releases,
        active_release=active_release,
        bugs=bugs,
        summary=summary,
        severities=BUG_SEVERITIES,
        statuses=BUG_STATUSES,
        selected_severity=sev_filter,
        selected_status=st_filter,
    )


@bug_bp.route("/add", methods=["GET", "POST"])
def add_bug():
    """Log a new defect against a release."""
    conn = get_db()
    releases, active_release = resolve_release_context(conn)
    reqs = (
        requirement_model.list_requirements(conn, active_release["id"])
        if active_release
        else []
    )
    tests = test_model.list_test_cases(conn, active_release["id"]) if active_release else []

    if request.method == "POST":
        rid = request.form.get("release_id", type=int) or (active_release["id"] if active_release else 0)
        ok, msg, bid = bug_service.add_bug(
            conn,
            release_id=rid,
            bug_code=request.form.get("bug_code", ""),
            title=request.form.get("title", ""),
            description=request.form.get("description", ""),
            severity=request.form.get("severity", "medium"),
            priority=request.form.get("priority", "p2"),
            status=request.form.get("status", "open"),
            component=request.form.get("component", "Core"),
            assignee=request.form.get("assignee", "Unassigned"),
            reported_by=request.form.get("reported_by", "QA Engineer"),
            requirement_id=request.form.get("requirement_id", type=int),
            test_case_id=request.form.get("test_case_id", type=int),
        )
        flash(msg, "success" if ok else "danger")
        if ok and bid:
            return redirect(url_for("bugs.bug_details", bug_id=bid))

    return render_template(
        "bugs/add_bug.html",
        releases=releases,
        active_release=active_release,
        requirements=reqs,
        tests=tests,
        severities=BUG_SEVERITIES,
        priorities=BUG_PRIORITIES,
        statuses=BUG_STATUSES,
    )


@bug_bp.route("/<int:bug_id>")
def bug_details(bug_id: int):
    """Display full defect dossier and resolution actions."""
    conn = get_db()
    bug = bug_model.get_bug_by_id(conn, bug_id)
    if not bug:
        flash("Bug record not found.", "warning")
        return redirect(url_for("bugs.list_bugs"))
    return render_template("bugs/bug_details.html", bug=bug, statuses=BUG_STATUSES)


@bug_bp.route("/<int:bug_id>/status", methods=["POST"])
def update_status(bug_id: int):
    """Update bug resolution status and optional assignee."""
    conn = get_db()
    bug = bug_model.get_bug_by_id(conn, bug_id)
    if not bug:
        flash("Bug record not found.", "warning")
        return redirect(url_for("bugs.list_bugs"))

    new_status = request.form.get("status", "resolved")
    assignee = request.form.get("assignee")
    if new_status in BUG_STATUSES:
        bug_model.update_bug_status(
            conn,
            bug_id,
            new_status,
            assignee=assignee.strip() if assignee is not None and assignee.strip() else None,
        )
        flash(f"{bug['bug_code']} updated to {new_status}.", "success")

    next_page = request.form.get("next") or "details"
    if next_page == "list":
        return redirect(url_for("bugs.list_bugs", release_id=bug["release_id"]))
    return redirect(url_for("bugs.bug_details", bug_id=bug_id))


@bug_bp.route("/<int:bug_id>/delete", methods=["POST"])
def delete_bug(bug_id: int):
    """Delete a bug record."""
    conn = get_db()
    bug = bug_model.get_bug_by_id(conn, bug_id)
    rid = bug["release_id"] if bug else None
    bug_model.delete_bug(conn, bug_id)
    flash("Bug removed.", "success")
    return redirect(url_for("bugs.list_bugs", release_id=rid))


@bug_bp.route("/import", methods=["POST"])
def import_bugs():
    """Bulk import bugs from CSV/Excel using Pandas."""
    conn = get_db()
    release_id = request.form.get("release_id", type=int)
    upload = request.files.get("file")
    if not release_id or not upload or not upload.filename:
        flash("Select a release and CSV/Excel file to import.", "warning")
        return redirect(url_for("bugs.list_bugs", release_id=release_id))
    try:
        inserted, errors = bug_service.import_bugs_from_file(
            conn, release_id, upload.stream, upload.filename
        )
        flash(f"Imported {inserted} bug(s).", "success")
        if errors:
            flash(f"Skipped {len(errors)} row(s): {errors[0]}", "warning")
    except Exception as exc:
        flash(f"Import failed: {exc}", "danger")
    return redirect(url_for("bugs.list_bugs", release_id=release_id))
