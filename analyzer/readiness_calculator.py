"""Calculate weighted readiness percentage and final release decision."""

from __future__ import annotations

from typing import Any, Dict, List


def _partial_attainment_ratio(rule_result: Dict[str, Any]) -> float:
    """Calculate 0..1 attainment ratio for partial progress on failed >= percentage rules."""
    if rule_result["passed"]:
        return 1.0

    operator = rule_result["operator"]
    actual = float(rule_result["actual_value"])
    threshold = float(rule_result["threshold_value"])
    unit = rule_result.get("unit", "")

    if unit == "%" and operator in (">=", ">") and threshold > 0:
        return max(0.0, min(0.95, actual / threshold))

    if operator in ("<=", "<") and actual > threshold:
        # Smooth decay for count thresholds exceeded slightly, zero for severe breaches
        if threshold == 0:
            return 0.0
        excess_ratio = (actual - threshold) / max(1.0, threshold * 2.0)
        return max(0.0, round(1.0 - excess_ratio, 3))

    return 0.0


def calculate_readiness(
    rule_eval_summary: Dict[str, Any],
    blockers: List[Dict[str, Any]],
    req_summary: Dict[str, Any],
    test_summary: Dict[str, Any],
    bug_summary: Dict[str, Any],
    doc_summary: Dict[str, Any],
    dep_summary: Dict[str, Any],
    ready_threshold: float = 85.0,
    at_risk_threshold: float = 60.0,
) -> Dict[str, Any]:
    """Compute weighted readiness percentage and enforceable gate decision."""
    results = rule_eval_summary.get("results", [])
    total_weight = sum(float(r["weight"]) for r in results)

    if total_weight > 0:
        earned = sum(float(r["weight"]) * _partial_attainment_ratio(r) for r in results)
        readiness_score = round(max(0.0, min(100.0, (earned / total_weight) * 100.0)), 1)
    else:
        # Fallback average when custom rules are all disabled
        components = [
            float(req_summary.get("mandatory_completion_rate", 0.0)),
            float(test_summary.get("pass_rate", 0.0)),
            100.0 if bug_summary.get("open_critical", 0) == 0 else 0.0,
            float(doc_summary.get("required_completion_rate", 0.0)),
            float(dep_summary.get("ready_rate", 100.0)),
        ]
        readiness_score = round(sum(components) / len(components), 1)

    blocker_count = len(blockers)
    failed_warnings = rule_eval_summary.get("failed_warnings", [])
    changed_req_count = int(req_summary.get("changed_count", 0))

    # Critical blockers ALWAYS override percentage score.
    if blocker_count > 0 or readiness_score < at_risk_threshold:
        decision = "BLOCKED"
    elif readiness_score < ready_threshold or len(failed_warnings) > 0 or changed_req_count > 0:
        decision = "AT_RISK"
    else:
        decision = "READY"

    domain_scores = {
        "requirements": round(float(req_summary.get("mandatory_completion_rate", 0.0)), 1),
        "testing": round(float(test_summary.get("pass_rate", 0.0)), 1),
        "bugs": 100.0
        if bug_summary.get("open_critical", 0) == 0 and bug_summary.get("open_high", 0) == 0
        else max(
            0.0,
            round(
                100.0
                - bug_summary.get("open_critical", 0) * 35.0
                - bug_summary.get("open_high", 0) * 10.0,
                1,
            ),
        ),
        "documentation": round(float(doc_summary.get("required_completion_rate", 0.0)), 1),
        "dependencies": round(float(dep_summary.get("ready_rate", 100.0)), 1),
    }

    return {
        "readiness_score": readiness_score,
        "decision": decision,
        "total_weight": round(total_weight, 1),
        "domain_scores": domain_scores,
    }
