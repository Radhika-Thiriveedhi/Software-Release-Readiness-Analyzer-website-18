"""Routes for test cases, test execution summary, and CSV/Excel imports."""

from __future__ import annotations

from flask import Blueprint, flash, redirect, render_template, request, url_for

from database.db import get_db
from models import requirement_model, test_model
from routes import resolve_release_context
from services import test_service
from utils.constants import TEST_PRIORITIES, TEST_STATUSES, TEST_SUITES

test_bp = Blueprint("testing", __name__, url_prefix="/testing")


@test_bp.route("/")
def list_test_cases():
    """List test cases for the active release with filters."""
    conn = get_db()
    releases, active_release = resolve_release_context(conn)
    status_filter = (request.args.get("status") or "").strip() or None
    suite_filter = (request.args.get("suite") or "").strip() or None

    cases = []
    summary = None
    if active_release:
        cases = test_model.list_test_cases(
            conn, active_release["id"], status=status_filter, suite=suite_filter
        )
        summary = test_service.get_test_summary(conn, active_release["id"])

    return render_template(
        "testing/test_cases.html",
        releases=releases,
        active_release=active_release,
        cases=cases,
        summary=summary,
        statuses=TEST_STATUSES,
        suites=TEST_SUITES,
        selected_status=status_filter,
        selected_suite=suite_filter,
    )


@test_bp.route("/add", methods=["GET", "POST"])
def add_test_case():
    """Add a test case to a release."""
    conn = get_db()
    releases, active_release = resolve_release_context(conn)
    reqs = (
        requirement_model.list_requirements(conn, active_release["id"])
        if active_release
        else []
    )

    if request.method == "POST":
        rid = request.form.get("release_id", type=int) or (active_release["id"] if active_release else 0)
        req_id = request.form.get("requirement_id", type=int)
        ok, msg = test_service.add_test_case(
            conn,
            release_id=rid,
            test_code=request.form.get("test_code", ""),
            title=request.form.get("title", ""),
            requirement_id=req_id,
            suite=request.form.get("suite", "regression"),
            priority=request.form.get("priority", "high"),
            status=request.form.get("status", "pending"),
            executed_by=request.form.get("executed_by", ""),
            duration_seconds=request.form.get("duration_seconds", 0),
            notes=request.form.get("notes", ""),
        )
        flash(msg, "success" if ok else "danger")
        if ok:
            return redirect(url_for("testing.list_test_cases", release_id=rid))

    return render_template(
        "testing/add_test_case.html",
        releases=releases,
        active_release=active_release,
        requirements=reqs,
        suites=TEST_SUITES,
        priorities=TEST_PRIORITIES,
        statuses=TEST_STATUSES,
    )


@test_bp.route("/summary")
def test_summary():
    """Display suite-level test completion breakdown and charts."""
    conn = get_db()
    releases, active_release = resolve_release_context(conn)
    summary = test_service.get_test_summary(conn, active_release["id"]) if active_release else None
    return render_template(
        "testing/test_summary.html",
        releases=releases,
        active_release=active_release,
        summary=summary,
    )


@test_bp.route("/<int:test_id>/status", methods=["POST"])
def update_status(test_id: int):
    """Update execution status of a test case."""
    conn = get_db()
    tc = test_model.get_test_case_by_id(conn, test_id)
    if not tc:
        flash("Test case not found.", "warning")
        return redirect(url_for("testing.list_test_cases"))
    new_status = request.form.get("status", "passed")
    if new_status in TEST_STATUSES:
        test_model.update_test_case_status(
            conn, test_id, new_status, request.form.get("executed_by", "QA Engineer")
        )
        flash(f"{tc['test_code']} marked {new_status}.", "success")
    return redirect(url_for("testing.list_test_cases", release_id=tc["release_id"]))


@test_bp.route("/<int:test_id>/delete", methods=["POST"])
def delete_test_case(test_id: int):
    """Delete a test case."""
    conn = get_db()
    tc = test_model.get_test_case_by_id(conn, test_id)
    rid = tc["release_id"] if tc else None
    test_model.delete_test_case(conn, test_id)
    flash("Test case removed.", "success")
    return redirect(url_for("testing.list_test_cases", release_id=rid))


@test_bp.route("/import", methods=["POST"])
def import_test_cases():
    """Bulk import test cases from CSV/Excel using Pandas."""
    conn = get_db()
    release_id = request.form.get("release_id", type=int)
    upload = request.files.get("file")
    if not release_id or not upload or not upload.filename:
        flash("Select a release and CSV/Excel file to import.", "warning")
        return redirect(url_for("testing.list_test_cases", release_id=release_id))
    try:
        inserted, errors = test_service.import_tests_from_file(
            conn, release_id, upload.stream, upload.filename
        )
        flash(f"Imported {inserted} test case(s).", "success")
        if errors:
            flash(f"Skipped {len(errors)} row(s): {errors[0]}", "warning")
    except Exception as exc:
        flash(f"Import failed: {exc}", "danger")
    return redirect(url_for("testing.list_test_cases", release_id=release_id))
