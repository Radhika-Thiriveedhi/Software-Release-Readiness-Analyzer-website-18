"""Routes for project creation, listing, details, editing, and CSV import."""

from __future__ import annotations

from flask import Blueprint, flash, redirect, render_template, request, url_for

from database.db import get_db
from services import project_service
from utils.constants import RELEASE_ENVIRONMENTS

project_bp = Blueprint("projects", __name__, url_prefix="/projects")


@project_bp.route("/")
def list_projects():
    """Display all software projects and release rollups."""
    conn = get_db()
    projects = project_service.list_projects(conn)
    return render_template("projects/projects.html", projects=projects)


@project_bp.route("/create", methods=["GET", "POST"])
def create_project():
    """Create a new software project."""
    conn = get_db()
    if request.method == "POST":
        ok, msg, project_id = project_service.create_project(
            conn,
            code=request.form.get("code", ""),
            name=request.form.get("name", ""),
            description=request.form.get("description", ""),
            owner=request.form.get("owner", ""),
            repository_url=request.form.get("repository_url", ""),
            environment=request.form.get("environment", "Production"),
        )
        flash(msg, "success" if ok else "danger")
        if ok and project_id:
            return redirect(url_for("projects.project_details", project_id=project_id))
    return render_template(
        "projects/create_project.html",
        environments=RELEASE_ENVIRONMENTS,
    )


@project_bp.route("/<int:project_id>")
def project_details(project_id: int):
    """Display detailed project overview and its releases."""
    conn = get_db()
    project = project_service.get_project_with_releases(conn, project_id)
    if not project:
        flash("Project not found.", "warning")
        return redirect(url_for("projects.list_projects"))
    return render_template(
        "projects/project_details.html",
        project=project,
        environments=RELEASE_ENVIRONMENTS,
    )


@project_bp.route("/<int:project_id>/edit", methods=["POST"])
def edit_project(project_id: int):
    """Update project metadata."""
    conn = get_db()
    ok, msg = project_service.update_project(
        conn,
        project_id=project_id,
        name=request.form.get("name", ""),
        description=request.form.get("description", ""),
        owner=request.form.get("owner", ""),
        repository_url=request.form.get("repository_url", ""),
        environment=request.form.get("environment", "Production"),
    )
    flash(msg, "success" if ok else "danger")
    return redirect(url_for("projects.project_details", project_id=project_id))


@project_bp.route("/<int:project_id>/delete", methods=["POST"])
def delete_project(project_id: int):
    """Delete a project."""
    conn = get_db()
    deleted = project_service.delete_project(conn, project_id)
    flash("Project removed." if deleted else "Project not found.", "success" if deleted else "warning")
    return redirect(url_for("projects.list_projects"))


@project_bp.route("/import", methods=["POST"])
def import_projects():
    """Import projects from uploaded CSV/Excel file using Pandas."""
    conn = get_db()
    upload = request.files.get("file")
    if not upload or not upload.filename:
        flash("Choose a CSV or Excel file to import.", "warning")
        return redirect(url_for("projects.list_projects"))
    try:
        created, errors = project_service.import_projects_from_file(conn, upload.stream, upload.filename)
        flash(f"Imported {created} project(s).", "success")
        if errors:
            flash(f"Skipped {len(errors)} row(s): {errors[0]}", "warning")
    except Exception as exc:
        flash(f"Import failed: {exc}", "danger")
    return redirect(url_for("projects.list_projects"))
