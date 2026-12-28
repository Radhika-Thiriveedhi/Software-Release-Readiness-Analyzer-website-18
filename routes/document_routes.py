"""Routes for release documentation checklist, artifact uploads, downloads, and CSV imports."""

from __future__ import annotations

from pathlib import Path

from flask import (
    Blueprint,
    abort,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    send_from_directory,
    url_for,
)

from analyzer.documentation_checker import check_documentation
from database.db import get_db
from models import document_model
from routes import resolve_release_context
from services import document_service
from utils.constants import DOC_STATUSES, DOC_TYPES
from utils.security import is_safe_path

document_bp = Blueprint("documents", __name__, url_prefix="/documents")


@document_bp.route("/")
def list_documents():
    """Display release documentation checklist and compliance progress."""
    conn = get_db()
    releases, active_release = resolve_release_context(conn)
    docs = document_model.list_documents(conn, active_release["id"]) if active_release else []
    doc_summary = check_documentation(docs) if active_release else None
    return render_template(
        "documentation/documents.html",
        releases=releases,
        active_release=active_release,
        documents=docs,
        doc_summary=doc_summary,
        doc_types=DOC_TYPES,
        doc_statuses=DOC_STATUSES,
    )


@document_bp.route("/upload", methods=["GET", "POST"])
def upload_document():
    """Upload a release document or fulfill a missing checklist item."""
    conn = get_db()
    releases, active_release = resolve_release_context(conn)
    existing_doc_id = request.args.get("doc_id", type=int) or request.form.get("existing_doc_id", type=int)
    existing_doc = document_model.get_document_by_id(conn, existing_doc_id) if existing_doc_id else None

    if request.method == "POST":
        rid = request.form.get("release_id", type=int) or (
            existing_doc["release_id"] if existing_doc else (active_release["id"] if active_release else 0)
        )
        ok, msg = document_service.add_or_upload_document(
            conn,
            release_id=rid,
            doc_type=request.form.get("doc_type", "release_notes"),
            title=request.form.get("title", existing_doc["title"] if existing_doc else ""),
            required=request.form.get("required") == "on",
            status=request.form.get("status", "uploaded"),
            uploaded_by=request.form.get("uploaded_by", ""),
            notes=request.form.get("notes", ""),
            upload_dir=current_app.config["UPLOAD_FOLDER"],
            allowed_extensions=current_app.config["ALLOWED_DOC_EXTENSIONS"],
            file_storage=request.files.get("file"),
            existing_doc_id=existing_doc_id,
        )
        flash(msg, "success" if ok else "danger")
        if ok:
            return redirect(url_for("documents.list_documents", release_id=rid))

    return render_template(
        "documentation/upload_document.html",
        releases=releases,
        active_release=active_release,
        existing_doc=existing_doc,
        doc_types=DOC_TYPES,
        doc_statuses=DOC_STATUSES,
    )


@document_bp.route("/<int:doc_id>/status", methods=["POST"])
def update_status(doc_id: int):
    """Update document review/approval status."""
    conn = get_db()
    doc = document_model.get_document_by_id(conn, doc_id)
    if not doc:
        flash("Document not found.", "warning")
        return redirect(url_for("documents.list_documents"))
    st = request.form.get("status", "approved")
    if st in DOC_STATUSES:
        document_model.update_document_status(conn, doc_id, st)
        flash(f"Document '{doc['title']}' marked {st}.", "success")
    return redirect(url_for("documents.list_documents", release_id=doc["release_id"]))


@document_bp.route("/<int:doc_id>/download")
def download_document(doc_id: int):
    """Download an uploaded release document securely."""
    conn = get_db()
    doc = document_model.get_document_by_id(conn, doc_id)
    if not doc or not doc.get("file_path"):
        abort(404)
    upload_dir = Path(current_app.config["UPLOAD_FOLDER"])
    candidate = upload_dir / doc["file_path"]
    if not is_safe_path(upload_dir, candidate) or not candidate.is_file():
        abort(404)
    return send_from_directory(
        upload_dir,
        candidate.name,
        as_attachment=True,
        download_name=doc.get("file_name") or candidate.name,
    )


@document_bp.route("/<int:doc_id>/delete", methods=["POST"])
def delete_document(doc_id: int):
    """Delete a document checklist entry."""
    conn = get_db()
    doc = document_model.get_document_by_id(conn, doc_id)
    rid = doc["release_id"] if doc else None
    document_model.delete_document(conn, doc_id)
    flash("Document entry removed.", "success")
    return redirect(url_for("documents.list_documents", release_id=rid))


@document_bp.route("/import", methods=["POST"])
def import_documents():
    """Import documentation checklist items from CSV/Excel using Pandas."""
    conn = get_db()
    release_id = request.form.get("release_id", type=int)
    upload = request.files.get("file")
    if not release_id or not upload or not upload.filename:
        flash("Select a release and CSV/Excel file to import.", "warning")
        return redirect(url_for("documents.list_documents", release_id=release_id))
    try:
        inserted, errors = document_service.import_documents_from_file(
            conn, release_id, upload.stream, upload.filename
        )
        flash(f"Imported {inserted} document checklist row(s).", "success")
        if errors:
            flash(f"Skipped {len(errors)} row(s): {errors[0]}", "warning")
    except Exception as exc:
        flash(f"Import failed: {exc}", "danger")
    return redirect(url_for("documents.list_documents", release_id=release_id))
