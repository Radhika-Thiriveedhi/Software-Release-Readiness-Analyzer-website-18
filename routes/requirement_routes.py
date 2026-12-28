"""Routes for release requirements, change impact flags, and CSV imports."""

from __future__ import annotations

from flask import Blueprint, flash, redirect, render_template, request, url_for

from analyzer.release_analyzer import compute_change_impact
from database.db import get_db
from models import requirement_model
from routes import resolve_release_context
from services import requirement_service
from utils.constants import REQUIREMENT_CATEGORIES, REQUIREMENT_PRIORITIES, REQUIREMENT_STATUSES

requirement_bp = Blueprint("requirements", __name__, url_prefix="/requirements")


@requirement_bp.route("/")
def list_requirements():
    """Display release requirements plus Change Impact Analysis traceability."""
    conn = get_db()
    releases, active_release = resolve_release_context(conn)
    status_filter = (request.args.get("status") or "").strip() or None
    cat_filter = (request.args.get("category") or "").strip() or None
    inspect_req_id = request.args.get("inspect_req_id", type=int)

    items = []
    impact = None
    if active_release:
        items = requirement_service.list_requirements(
            conn, active_release["id"], status=status_filter, category=cat_filter
        )
        impact = compute_change_impact(conn, active_release["id"], requirement_id=inspect_req_id)

    return render_template(
        "requirements/requirements.html",
        releases=releases,
        active_release=active_release,
        requirements=items,
        impact=impact,
        inspect_req_id=inspect_req_id,
        statuses=REQUIREMENT_STATUSES,
        categories=REQUIREMENT_CATEGORIES,
        selected_status=status_filter,
        selected_category=cat_filter,
    )


@requirement_bp.route("/add", methods=["GET", "POST"])
def add_requirement():
    """Add a new requirement to a release."""
    conn = get_db()
    releases, active_release = resolve_release_context(conn)

    if request.method == "POST":
        rid = request.form.get("release_id", type=int) or (active_release["id"] if active_release else 0)
        ok, msg = requirement_service.add_requirement(
            conn,
            release_id=rid,
            req_code=request.form.get("req_code", ""),
            title=request.form.get("title", ""),
            description=request.form.get("description", ""),
            category=request.form.get("category", "functional"),
            priority=request.form.get("priority", "high"),
            status=request.form.get("status", "pending"),
            owner=request.form.get("owner", ""),
            is_mandatory=request.form.get("is_mandatory") == "on",
            changed_flag=request.form.get("changed_flag") == "on",
            impact_notes=request.form.get("impact_notes", ""),
        )
        flash(msg, "success" if ok else "danger")
        if ok:
            return redirect(url_for("requirements.list_requirements", release_id=rid))

    return render_template(
        "requirements/add_requirement.html",
        releases=releases,
        active_release=active_release,
        categories=REQUIREMENT_CATEGORIES,
        priorities=REQUIREMENT_PRIORITIES,
        statuses=REQUIREMENT_STATUSES,
    )


@requirement_bp.route("/<int:req_id>/status", methods=["POST"])
def update_status(req_id: int):
    """Update verification status of a requirement."""
    conn = get_db()
    req = requirement_model.get_requirement_by_id(conn, req_id)
    if not req:
        flash("Requirement not found.", "warning")
        return redirect(url_for("requirements.list_requirements"))

    new_status = request.form.get("status", "verified")
    if new_status in REQUIREMENT_STATUSES:
        requirement_model.update_requirement_status(
            conn, req_id, new_status, clear_changed=(new_status == "verified")
        )
        flash(f"{req['req_code']} status updated to {new_status}.", "success")
    return redirect(url_for("requirements.list_requirements", release_id=req["release_id"]))


@requirement_bp.route("/<int:req_id>/toggle-change", methods=["POST"])
def toggle_change(req_id: int):
    """Flag or clear a requirement as modified for Change Impact Analysis."""
    conn = get_db()
    req = requirement_model.get_requirement_by_id(conn, req_id)
    if not req:
        flash("Requirement not found.", "warning")
        return redirect(url_for("requirements.list_requirements"))
    new_flag = 0 if int(req.get("changed_flag", 0)) else 1
    notes = request.form.get("impact_notes", req.get("impact_notes", ""))
    if new_flag and not notes:
        notes = "Scope updated during release cycle; linked tests require re-verification."
    requirement_model.toggle_changed_flag(conn, req_id, new_flag, notes)
    flash(
        f"Marked {req['req_code']} as changed." if new_flag else f"Cleared change flag on {req['req_code']}.",
        "info" if new_flag else "success",
    )
    return redirect(url_for("requirements.list_requirements", release_id=req["release_id"]))


@requirement_bp.route("/<int:req_id>/delete", methods=["POST"])
def delete_requirement(req_id: int):
    """Delete a requirement."""
    conn = get_db()
    req = requirement_model.get_requirement_by_id(conn, req_id)
    rid = req["release_id"] if req else None
    requirement_model.delete_requirement(conn, req_id)
    flash("Requirement removed.", "success")
    return redirect(url_for("requirements.list_requirements", release_id=rid))


@requirement_bp.route("/import", methods=["POST"])
def import_requirements():
    """Bulk import requirements from CSV/Excel using Pandas."""
    conn = get_db()
    release_id = request.form.get("release_id", type=int)
    upload = request.files.get("file")
    if not release_id or not upload or not upload.filename:
        flash("Select a release and CSV/Excel file to import.", "warning")
        return redirect(url_for("requirements.list_requirements", release_id=release_id))
    try:
        inserted, errors = requirement_service.import_requirements_from_file(
            conn, release_id, upload.stream, upload.filename
        )
        flash(f"Imported {inserted} requirement(s).", "success")
        if errors:
            flash(f"Skipped {len(errors)} row(s): {errors[0]}", "warning")
    except Exception as exc:
        flash(f"Import failed: {exc}", "danger")
    return redirect(url_for("requirements.list_requirements", release_id=release_id))
