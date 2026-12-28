"""Routes for ReportLab PDF generation, interactive report preview, and JSON export."""

from __future__ import annotations

from pathlib import Path

from flask import (
    Blueprint,
    Response,
    abort,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    send_from_directory,
    url_for,
)

from database.db import get_db
from routes import resolve_release_context
from services import report_service
from utils.security import is_safe_path

report_bp = Blueprint("reports", __name__, url_prefix="/reports")


@report_bp.route("/")
def reports_hub():
    """Display report generation hub and archive of saved PDFs."""
    conn = get_db()
    releases, active_release = resolve_release_context(conn)
    saved_reports = report_service.list_generated_reports(current_app.config["REPORTS_FOLDER"])
    return render_template(
        "reports/reports.html",
        releases=releases,
        active_release=active_release,
        saved_reports=saved_reports,
    )


@report_bp.route("/<int:release_id>/preview")
def report_preview(release_id: int):
    """Render printable executive preview of a release readiness audit report."""
    conn = get_db()
    try:
        ctx = report_service.build_report_context(conn, release_id)
    except ValueError as exc:
        flash(str(exc), "warning")
        return redirect(url_for("reports.reports_hub"))
    return render_template("reports/report_preview.html", **ctx)


@report_bp.route("/<int:release_id>/generate-pdf", methods=["POST"])
def generate_pdf(release_id: int):
    """Generate and download (or store) a ReportLab PDF readiness report."""
    conn = get_db()
    try:
        pdf_path = report_service.generate_pdf_report(
            conn, release_id, current_app.config["REPORTS_FOLDER"]
        )
    except ValueError as exc:
        flash(str(exc), "danger")
        return redirect(url_for("reports.reports_hub"))

    if request.form.get("download_now", "1") == "1":
        return send_from_directory(
            current_app.config["REPORTS_FOLDER"],
            pdf_path.name,
            as_attachment=True,
        )
    flash(f"Generated PDF report: {pdf_path.name}", "success")
    return redirect(url_for("reports.reports_hub", release_id=release_id))


@report_bp.route("/<int:release_id>/export-json")
def export_json(release_id: int):
    """Download machine-readable JSON readiness output."""
    conn = get_db()
    try:
        payload = report_service.export_json_report(conn, release_id)
    except ValueError:
        abort(404)
    return Response(
        payload,
        mimetype="application/json",
        headers={
            "Content-Disposition": f"attachment; filename=release_{release_id}_readiness.json"
        },
    )


@report_bp.route("/download/<path:filename>")
def download_pdf(filename: str):
    """Serve a previously generated PDF report safely."""
    reports_dir = Path(current_app.config["REPORTS_FOLDER"])
    candidate = reports_dir / filename
    if not is_safe_path(reports_dir, candidate) or not candidate.is_file():
        abort(404)
    return send_from_directory(reports_dir, candidate.name, as_attachment=True)


@report_bp.route("/delete/<path:filename>", methods=["POST"])
def delete_pdf(filename: str):
    """Delete a saved PDF report safely."""
    reports_dir = Path(current_app.config["REPORTS_FOLDER"])
    candidate = reports_dir / filename
    if is_safe_path(reports_dir, candidate) and candidate.is_file():
        candidate.unlink()
        flash(f"Removed report '{candidate.name}'.", "success")
    return redirect(url_for("reports.reports_hub"))
