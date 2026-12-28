"""Unit tests for readiness_calculator."""

from __future__ import annotations

from analyzer.readiness_calculator import calculate_readiness
from analyzer.rule_engine import evaluate_rules
from rules.default_rules import DEFAULT_RELEASE_RULES


def test_blocker_overrides_high_percentage_score():
    metrics = {
        "mandatory_req_completion_pct": 100.0,
        "test_execution_pct": 100.0,
        "test_pass_pct": 100.0,
        "open_critical_bugs": 1.0,  # single hard blocker, 80% score otherwise
        "open_high_bugs": 0.0,
        "required_docs_completion_pct": 100.0,
        "dependency_ready_pct": 100.0,
    }
    rule_eval = evaluate_rules(DEFAULT_RELEASE_RULES, metrics)
    blockers = [{"key": "bug:B-1", "category": "bugs", "severity": "critical", "title": "Open Crit", "detail": ""}]
    res = calculate_readiness(
        rule_eval,
        blockers,
        {"mandatory_completion_rate": 100.0, "changed_count": 0},
        {"pass_rate": 100.0},
        {"open_critical": 1, "open_high": 0},
        {"required_completion_rate": 100.0},
        {"ready_rate": 100.0},
    )
    assert res["readiness_score"] == 80.0
    assert res["decision"] == "BLOCKED"


def test_ready_decision_when_all_rules_pass():
    metrics = {
        "mandatory_req_completion_pct": 100.0,
        "test_execution_pct": 100.0,
        "test_pass_pct": 98.0,
        "open_critical_bugs": 0.0,
        "open_high_bugs": 0.0,
        "required_docs_completion_pct": 100.0,
        "dependency_ready_pct": 100.0,
    }
    rule_eval = evaluate_rules(DEFAULT_RELEASE_RULES, metrics)
    res = calculate_readiness(
        rule_eval,
        [],
        {"mandatory_completion_rate": 100.0, "changed_count": 0},
        {"pass_rate": 98.0},
        {"open_critical": 0, "open_high": 0},
        {"required_completion_rate": 100.0},
        {"ready_rate": 100.0},
    )
    assert res["readiness_score"] == 100.0
    assert res["decision"] == "READY"


def test_readiness_bounds_check():
    from analyzer.readiness_calculator import calculate_readiness

    res = calculate_readiness({"results": [{"passed": True, "operator": ">=", "actual_value": 100.0, "threshold_value": 90.0, "weight": 20.0, "unit": "%"}], "failed_warnings": []}, [], {}, {}, {}, {}, {})
    assert res["decision"] == "READY" and res["readiness_score"] >= 85.0


def test_blocker_forces_blocked():
    from analyzer.readiness_calculator import calculate_readiness

    res = calculate_readiness({"results": [{"passed": True, "operator": ">=", "actual_value": 100.0, "threshold_value": 90.0, "weight": 20.0, "unit": "%"}], "failed_warnings": []}, [{"key": "b1"}], {}, {}, {}, {}, {})
    assert res["decision"] == "BLOCKED"
