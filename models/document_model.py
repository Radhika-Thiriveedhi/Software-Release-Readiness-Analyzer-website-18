"""Database operations for release documentation artifacts."""

from __future__ import annotations

import sqlite3
from typing import Any, Dict, List, Optional


def create_document(
    conn: sqlite3.Connection,
    release_id: int,
    doc_type: str,
    title: str,
    required: int = 1,
    status: str = "missing",
    file_name: str = "",
    file_path: str = "",
    file_size: int = 0,
    uploaded_by: str = "",
    uploaded_at: str = "",
    notes: str = "",
) -> int:
    """Insert a release document checklist entry or uploaded document."""
    cur = conn.execute(
        """
        INSERT INTO documents (
            release_id, doc_type, title, required, status, file_name,
            file_path, file_size, uploaded_by, uploaded_at, notes
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            release_id,
            doc_type,
            title,
            1 if required else 0,
            status,
            file_name,
            file_path,
            file_size,
            uploaded_by,
            uploaded_at,
            notes,
        ),
    )
    conn.commit()
    return int(cur.lastrowid)


def get_document_by_id(conn: sqlite3.Connection, doc_id: int) -> Optional[Dict[str, Any]]:
    """Fetch a document by ID."""
    row = conn.execute("SELECT * FROM documents WHERE id = ?", (doc_id,)).fetchone()
    return dict(row) if row else None


def list_documents(conn: sqlite3.Connection, release_id: int) -> List[Dict[str, Any]]:
    """List documents for a release."""
    rows = conn.execute(
        "SELECT * FROM documents WHERE release_id = ? ORDER BY required DESC, id ASC",
        (release_id,),
    ).fetchall()
    return [dict(row) for row in rows]


def update_document_upload(
    conn: sqlite3.Connection,
    doc_id: int,
    status: str,
    file_name: str,
    file_path: str,
    file_size: int,
    uploaded_by: str,
    notes: str = "",
) -> bool:
    """Attach an uploaded file and update document status."""
    cur = conn.execute(
        """
        UPDATE documents
        SET status = ?, file_name = ?, file_path = ?, file_size = ?,
            uploaded_by = ?, uploaded_at = datetime('now'), notes = ?
        WHERE id = ?
        """,
        (status, file_name, file_path, file_size, uploaded_by, notes, doc_id),
    )
    conn.commit()
    return cur.rowcount > 0


def update_document_status(conn: sqlite3.Connection, doc_id: int, status: str) -> bool:
    """Update document approval/review status."""
    cur = conn.execute("UPDATE documents SET status = ? WHERE id = ?", (status, doc_id))
    conn.commit()
    return cur.rowcount > 0


def delete_document(conn: sqlite3.Connection, doc_id: int) -> bool:
    """Delete a document entry."""
    cur = conn.execute("DELETE FROM documents WHERE id = ?", (doc_id,))
    conn.commit()
    return cur.rowcount > 0
