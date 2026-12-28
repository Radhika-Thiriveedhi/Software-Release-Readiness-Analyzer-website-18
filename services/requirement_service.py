"""Business logic for release requirements and CSV/Excel import."""

from __future__ import annotations

import sqlite3
from typing import Any, Dict, List, Tuple

from models import requirement_model
from utils.constants import REQUIREMENT_CATEGORIES, REQUIREMENT_PRIORITIES, REQUIREMENT_STATUSES
from utils.file_handler import read_tabular_file
from utils.validators import normalize_code, validate_code, validate_non_empty


def add_requirement(
    conn: sqlite3.Connection,
    release_id: int,
    req_code: str,
    title: str,
    description: str = "",
    category: str = "functional",
    priority: str = "high",
    status: str = "pending",
    owner: str = "Product Team",
    is_mandatory: bool = True,
    changed_flag: bool = False,
    impact_notes: str = "",
) -> Tuple[bool, str]:
    """Validate and insert a release requirement."""
    ok_code, code_or_err = validate_code(req_code, "Requirement code")
    if not ok_code:
        return False, code_or_err
    ok_title, title_or_err = validate_non_empty(title, "Requirement title", max_len=200)
    if not ok_title:
        return False, title_or_err

    if requirement_model.get_requirement_by_code(conn, release_id, code_or_err):
        return False, f"Requirement code '{code_or_err}' already exists in this release."

    cat = category if category in REQUIREMENT_CATEGORIES else "functional"
    prio = priority if priority in REQUIREMENT_PRIORITIES else "high"
    st = status if status in REQUIREMENT_STATUSES else "pending"

    requirement_model.create_requirement(
        conn,
        release_id=release_id,
        req_code=code_or_err,
        title=title_or_err,
        description=(description or "").strip(),
        category=cat,
        priority=prio,
        status=st,
        owner=(owner or "").strip() or "Product Team",
        is_mandatory=1 if is_mandatory else 0,
        changed_flag=1 if changed_flag else 0,
        impact_notes=(impact_notes or "").strip(),
    )
    return True, f"Requirement {code_or_err} added."


def list_requirements(
    conn: sqlite3.Connection,
    release_id: int,
    status: str | None = None,
    category: str | None = None,
) -> List[Dict[str, Any]]:
    """Return release requirements."""
    return requirement_model.list_requirements(conn, release_id, status=status, category=category)


def import_requirements_from_file(
    conn: sqlite3.Connection, release_id: int, file_storage, filename: str
) -> Tuple[int, List[str]]:
    """Bulk import requirements into a release from CSV or Excel via Pandas."""
    df = read_tabular_file(file_storage, filename)
    if not {"req_code", "title"}.issubset(set(df.columns)):
        raise ValueError("Requirements import must contain 'req_code' and 'title' columns.")

    inserted = 0
    errors: List[str] = []
    for idx, row in df.iterrows():
        code = normalize_code(str(row.get("req_code", "")))
        title = str(row.get("title", "")).strip()
        if not code or not title:
            errors.append(f"Row {idx + 2}: missing req_code or title.")
            continue
        if requirement_model.get_requirement_by_code(conn, release_id, code):
            continue
        mand_raw = str(row.get("is_mandatory", "1")).strip().lower()
        is_mandatory = mand_raw in ("1", "true", "yes", "y", "mandatory")
        changed_raw = str(row.get("changed_flag", "0")).strip().lower()
        changed_flag = changed_raw in ("1", "true", "yes", "y")

        ok, msg = add_requirement(
            conn,
            release_id=release_id,
            req_code=code,
            title=title,
            description=str(row.get("description", "")),
            category=str(row.get("category", "functional")).strip().lower(),
            priority=str(row.get("priority", "high")).strip().lower(),
            status=str(row.get("status", "pending")).strip().lower(),
            owner=str(row.get("owner", "Product Team")).strip(),
            is_mandatory=is_mandatory,
            changed_flag=changed_flag,
            impact_notes=str(row.get("impact_notes", "")),
        )
        if ok:
            inserted += 1
        else:
            errors.append(f"Row {idx + 2}: {msg}")
    return inserted, errors
