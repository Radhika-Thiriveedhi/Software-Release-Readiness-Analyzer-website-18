"""Unit tests for requirement_checker."""

from __future__ import annotations

from analyzer.requirement_checker import check_requirements


def test_all_mandatory_requirements_verified():
    reqs = [
        {"id": 1, "req_code": "R-1", "status": "verified", "is_mandatory": 1, "changed_flag": 0, "category": "functional"},
        {"id": 2, "req_code": "R-2", "status": "verified", "is_mandatory": 1, "changed_flag": 0, "category": "security"},
        {"id": 3, "req_code": "R-3", "status": "pending", "is_mandatory": 0, "changed_flag": 1, "category": "functional"},
    ]
    res = check_requirements(reqs)
    assert res["total"] == 3
    assert res["mandatory_total"] == 2
    assert res["mandatory_verified"] == 2
    assert res["mandatory_completion_rate"] == 100.0
    assert res["all_mandatory_passed"] is True
    assert res["changed_count"] == 1


def test_blocked_and_incomplete_mandatory_requirements():
    reqs = [
        {"id": 1, "req_code": "R-1", "status": "verified", "is_mandatory": 1, "changed_flag": 0, "category": "functional"},
        {"id": 2, "req_code": "R-2", "status": "blocked", "is_mandatory": 1, "changed_flag": 0, "category": "compliance"},
    ]
    res = check_requirements(reqs)
    assert res["mandatory_completion_rate"] == 50.0
    assert res["blocked_count"] == 1
    assert res["all_mandatory_passed"] is False


def test_requirement_checker_blocked():
    from analyzer.requirement_checker import check_requirements

    out = check_requirements([{"id": 1, "is_mandatory": 1, "status": "blocked"}, {"id": 2, "is_mandatory": 1, "status": "verified"}])
    assert len(out["blocked_items"]) == 1


def test_requirement_checker_empty():
    from analyzer.requirement_checker import check_requirements

    assert check_requirements([])["total"] == 0


def test_requirement_service_add_validation(app_factory):
    from database.db import get_db
    from services import requirement_service

    app = app_factory("reqsv", seed_data=True)
    with app.app_context():
        ok, _m = requirement_service.add_requirement(get_db(), 1, "REQ-888", "Audit log export")
        assert ok is True
