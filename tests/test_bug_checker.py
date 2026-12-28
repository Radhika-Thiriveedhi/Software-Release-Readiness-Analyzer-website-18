"""Unit tests for bug_checker."""

from __future__ import annotations

from analyzer.bug_checker import check_bugs


def test_bug_severity_and_resolution_counts():
    bugs = [
        {"id": 1, "bug_code": "B-1", "severity": "critical", "status": "open", "assignee": "Unassigned"},
        {"id": 2, "bug_code": "B-2", "severity": "critical", "status": "in_progress", "assignee": "Rohan"},
        {"id": 3, "bug_code": "B-3", "severity": "high", "status": "open", "assignee": "Ananya"},
        {"id": 4, "bug_code": "B-4", "severity": "critical", "status": "verified", "assignee": "Meera"},
        {"id": 5, "bug_code": "B-5", "severity": "low", "status": "resolved", "assignee": "Meera"},
    ]
    res = check_bugs(bugs)
    assert res["open_critical"] == 2
    assert res["open_high"] == 1
    assert res["open_total"] == 3
    assert res["resolved_total"] == 2
    assert res["unassigned_severe_count"] == 1
    assert res["has_critical_bugs"] is True


def test_bug_checker_counts():
    from analyzer.bug_checker import check_bugs

    out = check_bugs([{"id": 1, "severity": "critical", "status": "open"}, {"id": 2, "severity": "critical", "status": "closed"}])
    assert out["open_critical"] == 1 and out["open_total"] == 1


def test_bug_checker_empty():
    from analyzer.bug_checker import check_bugs

    assert check_bugs([])["open_total"] == 0


def test_bug_service_validation_and_fallbacks(app_factory):
    from database.db import get_db
    from services import bug_service

    app = app_factory("bugsv", seed_data=True)
    with app.app_context():
        ok, _m, _bid = bug_service.add_bug(get_db(), 1, "", "No code")
        assert ok is False
        ok2, _m2, bid2 = bug_service.add_bug(get_db(), 1, "BUG-888", "UI glitch", severity="weird", status="weird")
        assert ok2 is True and bid2 > 0


def test_duplicate_bug_code_rejected(app_factory):
    from database.db import get_db
    from services import bug_service

    app = app_factory("bugdup", seed_data=True)
    with app.app_context():
        conn = get_db()
        bug_service.add_bug(conn, 1, "BUG-889", "First bug")
        ok, msg, _ = bug_service.add_bug(conn, 1, "bug-889", "Duplicate bug")
        assert ok is False and "already exists" in msg
