"""Unit tests for rule_engine, rule_validator, and rule_evaluator."""

from __future__ import annotations

from analyzer.rule_engine import evaluate_rules
from rules.default_rules import DEFAULT_RELEASE_RULES
from rules.rule_validator import validate_rule_payload


def test_validate_rule_payload_valid_and_invalid():
    ok, err, cleaned = validate_rule_payload(
        {
            "name": "Zero Critical Bugs",
            "category": "bugs",
            "metric": "open_critical_bugs",
            "operator": "==",
            "threshold_value": "0",
            "weight": "25",
            "is_blocker": "on",
        }
    )
    assert ok is True
    assert err == ""
    assert cleaned["is_blocker"] == 1
    assert cleaned["threshold_value"] == 0.0

    bad_ok, bad_err, _ = validate_rule_payload(
        {
            "name": "Bad Pct",
            "category": "testing",
            "metric": "test_pass_pct",
            "operator": ">=",
            "threshold_value": "150",
            "weight": "10",
        }
    )
    assert bad_ok is False
    assert "between 0 and 100" in bad_err


def test_evaluate_rules_mixed_pass_fail():
    metrics = {
        "mandatory_req_completion_pct": 100.0,
        "test_execution_pct": 80.0,
        "test_pass_pct": 92.0,
        "open_critical_bugs": 2.0,
        "open_high_bugs": 1.0,
        "required_docs_completion_pct": 100.0,
        "dependency_ready_pct": 100.0,
    }
    res = evaluate_rules(DEFAULT_RELEASE_RULES, metrics)
    assert res["total_rules"] == len(DEFAULT_RELEASE_RULES)
    assert res["passed_count"] == 5
    assert res["failed_count"] == 2
    assert len(res["failed_blockers"]) == 1
    assert res["failed_blockers"][0]["metric"] == "open_critical_bugs"
    assert len(res["failed_warnings"]) == 1
    assert res["failed_warnings"][0]["metric"] == "test_execution_pct"


def test_rule_validator_guards():
    from rules.rule_validator import validate_rule_payload

    ok, _err, _cleaned = validate_rule_payload({"name": "Gate 1", "category": "bugs", "metric": "open_critical_bugs", "operator": "==", "threshold_value": 0, "weight": 20, "is_blocker": 1})
    assert ok is True
    bad_ok, _err2, _ = validate_rule_payload({"name": "", "category": "bugs", "metric": "invalid_metric", "operator": "INVALID_OP", "threshold_value": 0, "weight": -5, "is_blocker": 1})
    assert bad_ok is False


def test_evaluate_rules_empty_safe():
    from analyzer.rule_engine import evaluate_rules

    res = evaluate_rules([], {"open_critical_bugs": 0})
    assert isinstance(res, dict) and res["failed_blockers"] == []


def test_rule_evaluator_all_operators():
    from rules.rule_evaluator import evaluate_rule

    def _run(op, actual, target):
        return evaluate_rule({"name": "Check", "metric": "open_high_bugs", "operator": op, "threshold_value": target, "weight": 10, "is_blocker": 0}, {"open_high_bugs": actual})["passed"]

    assert _run(">=", 10, 10) is True
    assert _run(">", 9, 8) is True
    assert _run("==", 0, 0) is True
    assert _run("!=", 1, 0) is True
    assert _run("<=", 5, 5) is True
    assert _run("<", 2, 3) is True


def test_invalid_operator_fails_validation():
    from rules.rule_validator import validate_rule_payload

    ok, err, _ = validate_rule_payload({"name": "Bad", "category": "bugs", "metric": "open_critical_bugs", "operator": "~=", "threshold_value": 0, "weight": 10, "is_blocker": 1})
    assert ok is False and len(err) >= 1
