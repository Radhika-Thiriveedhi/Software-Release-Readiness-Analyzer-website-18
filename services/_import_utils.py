"""Shared helpers for tabular CSV/Excel import and bug defaults."""

from __future__ import annotations

import sqlite3
from typing import Optional

from models import requirement_model
from utils.validators import normalize_code


def resolve_linked_requirement_id(
    conn: sqlite3.Connection,
    release_id: int,
    raw_req_code: object,
) -> Optional[int]:
    """Resolve optional requirement code column to matching requirement primary key."""
    req_code = normalize_code(str(raw_req_code or ""))
    if not req_code:
        return None
    req_row = requirement_model.get_requirement_by_code(conn, release_id, req_code)
    return int(req_row["id"]) if req_row else None
