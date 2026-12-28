"""Business logic for defect/bug tracking and CSV/Excel import."""

from __future__ import annotations

import sqlite3
from typing import Any, Dict, List, Optional, Tuple

from analyzer.bug_checker import check_bugs
from models import bug_model, requirement_model
from utils.constants import BUG_PRIORITIES, BUG_SEVERITIES, BUG_STATUSES
from utils.file_handler import read_tabular_file
from utils.validators import normalize_code, validate_code, validate_non_empty


def add_bug(
    conn: sqlite3.Connection,
    release_id: int,
    bug_code: str,
    title: str,
    description: str = "",
    severity: str = "medium",
    priority: str = "p2",
    status: str = "open",
    component: str = "Core",
    assignee: str = "Unassigned",
    reported_by: str = "QA Engineer",
    requirement_id: Optional[int] = None,
    test_case_id: Optional[int] = None,
) -> Tuple[bool, str, Optional[int]]:
    """Validate and log a bug for a release."""
    ok_code, code_or_err = validate_code(bug_code, "Bug ID")
    if not ok_code:
        return False, code_or_err, None
    ok_title, title_or_err = validate_non_empty(title, "Bug summary", max_len=200)
    if not ok_title:
        return False, title_or_err, None

    dup = conn.execute(
        "SELECT id FROM bugs WHERE release_id = ? AND UPPER(bug_code) = UPPER(?)",
        (release_id, code_or_err),
    ).fetchone()
    if dup:
        return False, f"Bug '{code_or_err}' already exists on this release.", None

    sev = severity if severity in BUG_SEVERITIES else "medium"
    prio = priority if priority in BUG_PRIORITIES else "p2"
    st = status if status in BUG_STATUSES else "open"

    bid = bug_model.create_bug(
        conn,
        release_id=release_id,
        requirement_id=requirement_id,
        test_case_id=test_case_id,
        bug_code=code_or_err,
        title=title_or_err,
        description=(description or "").strip(),
        severity=sev,
        priority=prio,
        status=st,
        component=(component or "").strip() or "Core",
        assignee=(assignee or "").strip() or "Unassigned",
        reported_by=(reported_by or "").strip() or "QA Engineer",
    )
    return True, f"Bug {code_or_err} logged.", bid


def get_bug_summary(conn: sqlite3.Connection, release_id: int) -> Dict[str, Any]:
    """Return bug list and severity summary."""
    bugs = bug_model.list_bugs(conn, release_id)
    summary = check_bugs(bugs)
    summary["bugs"] = bugs
    return summary


def import_bugs_from_file(
    conn: sqlite3.Connection, release_id: int, file_storage, filename: str
) -> Tuple[int, List[str]]:
    """Bulk import bugs from CSV or Excel using Pandas."""
    df = read_tabular_file(file_storage, filename)
    if not {"bug_code", "title"}.issubset(set(df.columns)):
        raise ValueError("Bug import file must contain 'bug_code' and 'title' columns.")

    inserted = 0
    errors: List[str] = []
    for idx, row in df.iterrows():
        code = normalize_code(str(row.get("bug_code", "")))
        title = str(row.get("title", "")).strip()
        if not code or not title:
            errors.append(f"Row {idx + 2}: missing bug_code or title.")
            continue

        req_id = None
        req_code = normalize_code(str(row.get("req_code", "")))
        if req_code:
            req_row = requirement_model.get_requirement_by_code(conn, release_id, req_code)
            if req_row:
                req_id = req_row["id"]

        ok, msg, _ = add_bug(
            conn,
            release_id=release_id,
            bug_code=code,
            title=title,
            description=str(row.get("description", "")).strip(),
            severity=str(row.get("severity", "medium")).strip().lower(),
            priority=str(row.get("priority", "p2")).strip().lower(),
            status=str(row.get("status", "open")).strip().lower(),
            component=str(row.get("component", "Core")).strip(),
            assignee=str(row.get("assignee", "Unassigned")).strip(),
            reported_by=str(row.get("reported_by", "QA Engineer")).strip(),
            requirement_id=req_id,
        )
        if ok:
            inserted += 1
        else:
            errors.append(f"Row {idx + 2}: {msg}")
    return inserted, errors
