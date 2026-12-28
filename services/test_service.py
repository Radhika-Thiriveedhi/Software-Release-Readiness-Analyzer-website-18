"""Business logic for test case tracking, execution stats, and CSV/Excel import."""

from __future__ import annotations

import sqlite3
from typing import Any, Dict, List, Optional, Tuple

from analyzer.test_completion_checker import check_test_completion
from models import requirement_model, test_model
from utils.constants import TEST_PRIORITIES, TEST_STATUSES, TEST_SUITES
from utils.file_handler import read_tabular_file
from utils.helpers import safe_float
from utils.validators import normalize_code, validate_code, validate_non_empty


def add_test_case(
    conn: sqlite3.Connection,
    release_id: int,
    test_code: str,
    title: str,
    requirement_id: Optional[int] = None,
    suite: str = "regression",
    priority: str = "high",
    status: str = "pending",
    executed_by: str = "",
    duration_seconds: float = 0.0,
    notes: str = "",
) -> Tuple[bool, str]:
    """Validate and insert a test case for a release."""
    ok_code, code_or_err = validate_code(test_code, "Test code")
    if not ok_code:
        return False, code_or_err
    ok_title, title_or_err = validate_non_empty(title, "Test title", max_len=200)
    if not ok_title:
        return False, title_or_err

    dup = conn.execute(
        "SELECT id FROM test_cases WHERE release_id = ? AND UPPER(test_code) = UPPER(?)",
        (release_id, code_or_err),
    ).fetchone()
    if dup:
        return False, f"Test code '{code_or_err}' already exists in this release."

    s = suite if suite in TEST_SUITES else "regression"
    p = priority if priority in TEST_PRIORITIES else "high"
    st = status if status in TEST_STATUSES else "pending"

    test_model.create_test_case(
        conn,
        release_id=release_id,
        requirement_id=requirement_id,
        test_code=code_or_err,
        title=title_or_err,
        suite=s,
        priority=p,
        status=st,
        executed_by=(executed_by or "").strip(),
        duration_seconds=max(0.0, safe_float(duration_seconds, 0.0)),
        notes=(notes or "").strip(),
    )
    return True, f"Test case {code_or_err} added."


def get_test_summary(conn: sqlite3.Connection, release_id: int) -> Dict[str, Any]:
    """Compute test suite summary and individual test list for a release."""
    cases = test_model.list_test_cases(conn, release_id)
    summary = check_test_completion(cases)
    summary["cases"] = cases
    return summary


def import_tests_from_file(
    conn: sqlite3.Connection, release_id: int, file_storage, filename: str
) -> Tuple[int, List[str]]:
    """Bulk import test cases via Pandas CSV/Excel reader."""
    df = read_tabular_file(file_storage, filename)
    if not {"test_code", "title"}.issubset(set(df.columns)):
        raise ValueError("Test import file must contain 'test_code' and 'title' columns.")

    inserted = 0
    errors: List[str] = []
    for idx, row in df.iterrows():
        code = normalize_code(str(row.get("test_code", "")))
        title = str(row.get("title", "")).strip()
        if not code or not title:
            errors.append(f"Row {idx + 2}: missing test_code or title.")
            continue

        req_id = None
        req_code = normalize_code(str(row.get("req_code", "")))
        if req_code:
            req_row = requirement_model.get_requirement_by_code(conn, release_id, req_code)
            if req_row:
                req_id = req_row["id"]

        ok, msg = add_test_case(
            conn,
            release_id=release_id,
            test_code=code,
            title=title,
            requirement_id=req_id,
            suite=str(row.get("suite", "regression")).strip().lower(),
            priority=str(row.get("priority", "high")).strip().lower(),
            status=str(row.get("status", "pending")).strip().lower(),
            executed_by=str(row.get("executed_by", "")).strip(),
            duration_seconds=safe_float(row.get("duration_seconds", 0), 0.0),
            notes=str(row.get("notes", "")).strip(),
        )
        if ok:
            inserted += 1
        else:
            errors.append(f"Row {idx + 2}: {msg}")
    return inserted, errors
