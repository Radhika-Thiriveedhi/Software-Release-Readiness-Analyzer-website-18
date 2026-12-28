"""Routes for release versions, details, overview, dependencies, and comparison."""

from __future__ import annotations

from flask import Blueprint, flash, redirect, render_template, request, session, url_for

from analyzer.release_analyzer import compare_releases
from database.db import get_db
from models import project_model, release_model
from services import release_service
from utils.constants import (
    DEPENDENCY_STATUSES,
    DEPENDENCY_TYPES,
    RELEASE_ENVIRONMENTS,
    RELEASE_STATUSES,
    RELEASE_TYPES,
)

release_bp = Blueprint("releases", __name__, url_prefix="/releases")


@release_bp.route("/")
def list_releases():
    """List all releases across projects with optional status or project filter."""
    conn = get_db()
    project_id = request.args.get("project_id", type=int)
    status_filter = (request.args.get("status") or "").strip() or None
    releases = release_service.list_releases(conn, project_id=project_id, status=status_filter)
    projects = project_model.list_projects(conn)
    return render_template(
        "releases/releases.html",
        releases=releases,
        projects=projects,
        selected_project_id=project_id,
        selected_status=status_filter,
        statuses=RELEASE_STATUSES,
    )


@release_bp.route("/create", methods=["GET", "POST"])
def create_release():
    """Create a new release version under a project."""
    conn = get_db()
    projects = project_model.list_projects(conn)
    preselect_project = request.args.get("project_id", type=int)

    if request.method == "POST":
        pid = request.form.get("project_id", type=int) or 0
        seed_docs = request.form.get("seed_standard_docs") == "on"
        ok, msg, rid = release_service.create_release(
            conn,
            project_id=pid,
            version=request.form.get("version", ""),
            title=request.form.get("title", ""),
            target_date=request.form.get("target_date", ""),
            release_type=request.form.get("release_type", "minor"),
            environment=request.form.get("environment", "Production"),
            release_manager=request.form.get("release_manager", ""),
            notes=request.form.get("notes", ""),
            seed_standard_docs=seed_docs,
        )
        flash(msg, "success" if ok else "danger")
        if ok and rid:
            session["active_release_id"] = rid
            return redirect(url_for("releases.release_details", release_id=rid))

    return render_template(
        "releases/create_release.html",
        projects=projects,
        preselect_project=preselect_project,
        release_types=RELEASE_TYPES,
        environments=RELEASE_ENVIRONMENTS,
    )


def _load_release_page_overview(release_id: int):
    conn = get_db()
    overview = release_service.get_release_overview(conn, release_id)
    if not overview:
        flash("Release not found.", "warning")
        return None, redirect(url_for("releases.list_releases"))
    session["active_release_id"] = release_id
    return overview, None


@release_bp.route("/<int:release_id>")
def release_details(release_id: int):
    """Display release details, readiness snapshot, dependencies, and quick actions."""
    overview, err_resp = _load_release_page_overview(release_id)
    if err_resp is not None:
        return err_resp
    return render_template(
        "releases/release_details.html",
        overview=overview,
        release=overview["release"],
        analysis=overview["analysis"],
        dependencies=overview["dependencies"],
        approvals=overview["approvals"],
        history=overview["history"],
        dependency_types=DEPENDENCY_TYPES,
        dependency_statuses=DEPENDENCY_STATUSES,
        release_types=RELEASE_TYPES,
        environments=RELEASE_ENVIRONMENTS,
        statuses=RELEASE_STATUSES,
    )


@release_bp.route("/<int:release_id>/overview")
def release_overview(release_id: int):
    """Display condensed readiness overview & score history timeline for a release."""
    overview, err_resp = _load_release_page_overview(release_id)
    if err_resp is not None:
        return err_resp
    return render_template(
        "releases/release_overview.html",
        overview=overview,
        release=overview["release"],
        analysis=overview["analysis"],
        history=overview["history"],
    )


@release_bp.route("/compare")
def release_comparison():
    """Compare two releases side-by-side across readiness scores, domains, and rules."""
    conn = get_db()
    all_releases = release_model.list_releases(conn)
    comparison = None
    rel_a_id = request.args.get("release_a", type=int)
    rel_b_id = request.args.get("release_b", type=int)

    if len(all_releases) >= 2 and (rel_a_id is None or rel_b_id is None):
        rel_a_id = all_releases[0]["id"]
        rel_b_id = all_releases[1]["id"]

    if rel_a_id and rel_b_id:
        try:
            comparison = compare_releases(conn, rel_a_id, rel_b_id)
        except ValueError as exc:
            flash(str(exc), "warning")

    return render_template(
        "releases/release_comparison.html",
        all_releases=all_releases,
        selected_a=rel_a_id,
        selected_b=rel_b_id,
        comparison=comparison,
    )


@release_bp.route("/<int:release_id>/edit", methods=["POST"])
def edit_release(release_id: int):
    """Update release details."""
    conn = get_db()
    ok, msg = release_service.update_release_details(
        conn,
        release_id=release_id,
        version=request.form.get("version", ""),
        title=request.form.get("title", ""),
        release_type=request.form.get("release_type", "minor"),
        target_date=request.form.get("target_date", ""),
        environment=request.form.get("environment", "Production"),
        status=request.form.get("status", "planning"),
        release_manager=request.form.get("release_manager", ""),
        notes=request.form.get("notes", ""),
    )
    flash(msg, "success" if ok else "danger")
    return redirect(url_for("releases.release_details", release_id=release_id))


@release_bp.route("/<int:release_id>/delete", methods=["POST"])
def delete_release(release_id: int):
    """Delete a release."""
    conn = get_db()
    deleted = release_model.delete_release(conn, release_id)
    flash("Release deleted." if deleted else "Release not found.", "success" if deleted else "warning")
    return redirect(url_for("releases.list_releases"))


@release_bp.route("/<int:release_id>/dependencies/add", methods=["POST"])
def add_dependency(release_id: int):
    """Attach a service or migration dependency to a release."""
    conn = get_db()
    ok, msg = release_service.add_dependency(
        conn,
        release_id=release_id,
        dependency_name=request.form.get("dependency_name", ""),
        dependency_type=request.form.get("dependency_type", "service"),
        required_version=request.form.get("required_version", ""),
        status=request.form.get("status", "pending"),
        owner=request.form.get("owner", ""),
        notes=request.form.get("notes", ""),
    )
    flash(msg, "success" if ok else "danger")
    return redirect(url_for("releases.release_details", release_id=release_id))


@release_bp.route("/<int:release_id>/dependencies/<int:dep_id>/status", methods=["POST"])
def update_dependency_status(release_id: int, dep_id: int):
    """Update a dependency's readiness status."""
    conn = get_db()
    st = request.form.get("status", "ready")
    if st in DEPENDENCY_STATUSES:
        release_model.update_dependency_status(conn, dep_id, st)
        flash("Dependency status updated.", "success")
    return redirect(url_for("releases.release_details", release_id=release_id))


@release_bp.route("/<int:release_id>/dependencies/<int:dep_id>/delete", methods=["POST"])
def delete_dependency(release_id: int, dep_id: int):
    """Remove a release dependency."""
    conn = get_db()
    release_model.delete_dependency(conn, dep_id)
    flash("Dependency removed.", "success")
    return redirect(url_for("releases.release_details", release_id=release_id))
