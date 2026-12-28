"""Business logic for release documentation checklist, uploads, and CSV import."""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Iterable, List, Optional, Tuple

from models import document_model
from utils.constants import DOC_STATUSES, DOC_TYPES
from utils.file_handler import read_tabular_file, save_uploaded_file
from utils.validators import validate_non_empty


def add_or_upload_document(
    conn: sqlite3.Connection,
    release_id: int,
    doc_type: str,
    title: str,
    required: bool,
    status: str,
    uploaded_by: str,
    notes: str,
    upload_dir: str | Path,
    allowed_extensions: Iterable[str],
    file_storage=None,
    existing_doc_id: Optional[int] = None,
) -> Tuple[bool, str]:
    """Create a document requirement or attach an uploaded file to an existing checklist item."""
    valid_types = {code for code, _ in DOC_TYPES}
    dtype = doc_type if doc_type in valid_types else "release_notes"
    ok_title, title_or_err = validate_non_empty(title, "Document title", max_len=160)
    if not ok_title:
        return False, title_or_err

    st = status if status in DOC_STATUSES else "uploaded"
    file_name = ""
    stored_rel_path = ""
    file_size = 0

    if file_storage and getattr(file_storage, "filename", ""):
        try:
            file_name, stored_rel_path, file_size = save_uploaded_file(
                file_storage, upload_dir, allowed_extensions
            )
            if st == "missing":
                st = "uploaded"
        except ValueError as exc:
            return False, str(exc)

    if existing_doc_id:
        existing = document_model.get_document_by_id(conn, existing_doc_id)
        if not existing:
            return False, "Target document checklist item not found."
        if stored_rel_path:
            document_model.update_document_upload(
                conn,
                existing_doc_id,
                st,
                file_name,
                stored_rel_path,
                file_size,
                (uploaded_by or "").strip() or "Release Manager",
                (notes or "").strip(),
            )
        else:
            document_model.update_document_status(conn, existing_doc_id, st)
        return True, f"Document '{existing['title']}' updated."

    document_model.create_document(
        conn,
        release_id=release_id,
        doc_type=dtype,
        title=title_or_err,
        required=1 if required else 0,
        status=st,
        file_name=file_name,
        file_path=stored_rel_path,
        file_size=file_size,
        uploaded_by=(uploaded_by or "").strip() or "Release Manager",
        uploaded_at="" if st == "missing" else "uploaded",
        notes=(notes or "").strip(),
    )
    return True, f"Document '{title_or_err}' recorded."


def import_documents_from_file(
    conn: sqlite3.Connection, release_id: int, file_storage, filename: str
) -> Tuple[int, List[str]]:
    """Bulk import documentation checklist rows from CSV/Excel via Pandas."""
    df = read_tabular_file(file_storage, filename)
    if not {"doc_type", "title"}.issubset(set(df.columns)):
        raise ValueError("Document import must contain 'doc_type' and 'title' columns.")

    valid_types = {code for code, _ in DOC_TYPES}
    inserted = 0
    errors: List[str] = []
    for idx, row in df.iterrows():
        dtype = str(row.get("doc_type", "")).strip().lower()
        title = str(row.get("title", "")).strip()
        if not title:
            errors.append(f"Row {idx + 2}: missing document title.")
            continue
        if dtype not in valid_types:
            dtype = "release_notes"
        req_raw = str(row.get("required", "1")).strip().lower()
        required = 1 if req_raw in ("1", "true", "yes", "y") else 0
        st = str(row.get("status", "missing")).strip().lower()
        if st not in DOC_STATUSES:
            st = "missing"
        document_model.create_document(
            conn,
            release_id=release_id,
            doc_type=dtype,
            title=title,
            required=required,
            status=st,
            file_name=str(row.get("file_name", "")).strip(),
            uploaded_by=str(row.get("uploaded_by", "")).strip(),
            notes=str(row.get("notes", "")).strip(),
        )
        inserted += 1
    return inserted, errors
