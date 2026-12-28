"""Evaluate configurable release gate rules against release metrics."""

from __future__ import annotations

from typing import Any, Dict, List

from rules.rule_evaluator import evaluate_rule


def build_metrics_snapshot(
    req_summary: Dict[str, Any],
    test_summary: Dict[str, Any],
    bug_summary: Dict[str, Any],
    doc_summary: Dict[str, Any],
    dep_summary: Dict[str, Any],
) -> Dict[str, float]:
    """Flatten domain checker summaries into the rule engine metric dictionary."""
    return {
        "mandatory_req_completion_pct": float(req_summary.get("mandatory_completion_rate", 0.0)),
        "total_req_completion_pct": float(req_summary.get("total_completion_rate", 0.0)),
        "blocked_requirements_count": float(req_summary.get("blocked_count", 0)),
        "changed_requirements_count": float(req_summary.get("changed_count", 0)),
        "test_execution_pct": float(test_summary.get("execution_rate", 0.0)),
        "test_pass_pct": float(test_summary.get("pass_rate", 0.0)),
        "failed_critical_tests": float(test_summary.get("failed_critical_count", 0)),
        "pending_tests_count": float(test_summary.get("pending_count", 0)),
        "open_critical_bugs": float(bug_summary.get("open_critical", 0)),
        "open_high_bugs": float(bug_summary.get("open_high", 0)),
        "open_total_bugs": float(bug_summary.get("open_total", 0)),
        "required_docs_completion_pct": float(doc_summary.get("required_completion_rate", 0.0)),
        "missing_required_docs": float(doc_summary.get("missing_required_count", 0)),
        "dependency_ready_pct": float(dep_summary.get("ready_rate", 100.0)),
        "blocked_dependencies_count": float(dep_summary.get("unready_count", 0)),
    }


def evaluate_rules(
    rules: List[Dict[str, Any]],
    metrics: Dict[str, float],
) -> Dict[str, Any]:
    """Evaluate all active release rules and summarize pass/fail/blocker counts."""
    results: List[Dict[str, Any]] = []
    passed_count = 0
    failed_count = 0
    failed_blockers: List[Dict[str, Any]] = []
    failed_warnings: List[Dict[str, Any]] = []

    for rule in rules:
        if not int(rule.get("is_active", 1)):
            continue
        evaluated = evaluate_rule(rule, metrics)
        results.append(evaluated)
        if evaluated["passed"]:
            passed_count += 1
        else:
            failed_count += 1
            if evaluated["is_blocker"]:
                failed_blockers.append(evaluated)
            else:
                failed_warnings.append(evaluated)

    return {
        "results": results,
        "total_rules": len(results),
        "passed_count": passed_count,
        "failed_count": failed_count,
        "failed_blockers": failed_blockers,
        "failed_warnings": failed_warnings,
    }
