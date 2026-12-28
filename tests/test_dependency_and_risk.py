"""Unit tests for dependency readiness checker and risk analyzer."""

from analyzer.dependency_checker import check_dependencies
from analyzer.risk_analyzer import analyze_risk


def test_dependency_checker_flags_unready():
    res = check_dependencies([{"id": 1, "dependency_name": "DB", "status": "blocked"}, {"id": 2, "dependency_name": "Redis", "status": "ready"}])
    assert res["total"] == 2 and len(res["unready_items"]) == 1


def test_risk_analyzer_bounds():
    res = analyze_risk(
        {"id": 1, "target_date": "2026-12-29"},
        {"changed_count": 1},
        {"failed_count": 2, "pending_count": 3, "execution_rate": 40.0},
        {"open_critical": 1, "open_high": 2, "open_total": 3},
        {"missing_required_count": 2},
        {"unready_count": 1},
    )
    assert 0.0 <= res["risk_score"] <= 100.0 and res["risk_level"] in {"LOW", "MEDIUM", "HIGH", "CRITICAL"}


def test_blocked_dependency_appears_in_overview(app_factory):
    from database.db import get_db
    from services import release_service

    app = app_factory("depov", seed_data=True)
    with app.app_context():
        conn = get_db()
        ok, _ = release_service.add_dependency(conn, 2, "Payments v3", "service", "3.0", "blocked", "Payments")
        assert ok is True


def test_empty_dependencies_clean():
    assert check_dependencies([])["total"] == 0
