"""Unit tests for dependency readiness checker and risk analyzer."""

from analyzer.dependency_checker import check_dependencies
from analyzer.risk_analyzer import analyze_risk


def test_dependency_checker_flags_unready():
    res = check_dependencies([{"id": 1, "dependency_name": "DB", "status": "blocked"}, {"id": 2, "dependency_name": "Redis", "status": "ready"}])
    assert res["total"] == 2 and len(res["unready_items"]) == 1
