"""Unit tests for test_completion_checker."""

from __future__ import annotations

from analyzer.test_completion_checker import check_test_completion


def test_test_execution_and_pass_rates():
    cases = [
        {"id": 1, "test_code": "T-1", "suite": "unit", "priority": "high", "status": "passed"},
        {"id": 2, "test_code": "T-2", "suite": "e2e", "priority": "critical", "status": "failed"},
        {"id": 3, "test_code": "T-3", "suite": "e2e", "priority": "high", "status": "pending"},
        {"id": 4, "test_code": "T-4", "suite": "regression", "priority": "low", "status": "skipped"},
    ]
    res = check_test_completion(cases)
    assert res["active_total"] == 3
    assert res["executed_count"] == 2
    assert res["passed"] == 1
    assert res["failed_count"] == 1
    assert res["pending_count"] == 1
    assert res["failed_critical_count"] == 1
    assert res["execution_rate"] == 66.7
    assert res["pass_rate"] == 33.3


def test_empty_test_suite():
    res = check_test_completion([])
    assert res["total"] == 0
    assert res["execution_rate"] == 0.0
    assert res["pass_rate"] == 0.0


def test_completion_checker_rates():
    from analyzer.test_completion_checker import check_test_completion

    out = check_test_completion([{"id": 1, "status": "passed", "priority": "critical"}, {"id": 2, "status": "failed", "priority": "high"}])
    assert out["passed"] == 1 and out["failed_count"] == 1


def test_completion_checker_empty():
    from analyzer.test_completion_checker import check_test_completion

    assert check_test_completion([])["total"] == 0


def test_add_test_case_invalid_code(app_factory):
    from database.db import get_db
    from services import test_service

    app = app_factory("tcsv", seed_data=True)
    with app.app_context():
        ok, _m = test_service.add_test_case(get_db(), 1, "", "Missing test code")
        assert ok is False


def test_add_test_case_valid(app_factory):
    from database.db import get_db
    from services import test_service

    app = app_factory("tcsv2", seed_data=True)
    with app.app_context():
        ok, _m = test_service.add_test_case(get_db(), 1, "TC-891", "Verify rate limiting", status="passed")
        assert ok is True
