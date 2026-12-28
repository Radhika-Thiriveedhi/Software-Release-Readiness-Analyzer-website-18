"""Main orchestrator for release readiness evaluation, comparison, impact, and simulation."""

from __future__ import annotations

import copy
import sqlite3
from typing import Any, Dict, List, Optional

from analyzer.blocker_detector import detect_blockers
from analyzer.bug_checker import check_bugs
from analyzer.dependency_checker import check_dependencies
from analyzer.documentation_checker import check_documentation
from analyzer.readiness_calculator import calculate_readiness
from analyzer.recommendation_engine import generate_recommendations
from analyzer.requirement_checker import check_requirements
from analyzer.risk_analyzer import analyze_risk
from analyzer.rule_engine import build_metrics_snapshot, evaluate_rules
from analyzer.test_completion_checker import check_test_completion
from config import Config
from models import (
    bug_model,
    document_model,
    release_model,
    requirement_model,
    rule_model,
    test_model,
)
from rules.default_rules import ensure_default_rules


def evaluate_release_bundle(
    release: Dict[str, Any],
    requirements: List[Dict[str, Any]],
    test_cases: List[Dict[str, Any]],
    bugs: List[Dict[str, Any]],
    documents: List[Dict[str, Any]],
    dependencies: List[Dict[str, Any]],
    rules: List[Dict[str, Any]],
    ready_threshold: float = Config.READY_SCORE_THRESHOLD,
    at_risk_threshold: float = Config.AT_RISK_SCORE_THRESHOLD,
) -> Dict[str, Any]:
    """Run all analyzers purely on in-memory data structures and return full report."""
    req_summary = check_requirements(requirements)
    test_summary = check_test_completion(test_cases)
    bug_summary = check_bugs(bugs)
    doc_summary = check_documentation(documents)
    dep_summary = check_dependencies(dependencies)

    metrics = build_metrics_snapshot(
        req_summary, test_summary, bug_summary, doc_summary, dep_summary
    )
    rule_eval = evaluate_rules(rules, metrics)

    blockers = detect_blockers(
        req_summary, test_summary, bug_summary, doc_summary, dep_summary, rule_eval
    )
    readiness = calculate_readiness(
        rule_eval,
        blockers,
        req_summary,
        test_summary,
        bug_summary,
        doc_summary,
        dep_summary,
        ready_threshold=ready_threshold,
        at_risk_threshold=at_risk_threshold,
    )
    risk = analyze_risk(
        release, req_summary, test_summary, bug_summary, doc_summary, dep_summary
    )
    recommendations = generate_recommendations(
        req_summary, test_summary, bug_summary, doc_summary, dep_summary, rule_eval
    )

    return {
        "release_id": release["id"],
        "readiness_score": readiness["readiness_score"],
        "decision": readiness["decision"],
        "domain_scores": readiness["domain_scores"],
        "risk_level": risk["risk_level"],
        "risk_score": risk["risk_score"],
        "risk_factors": risk["factors"],
        "blocker_count": len(blockers),
        "blockers": blockers,
        "rule_pass_count": rule_eval["passed_count"],
        "rule_fail_count": rule_eval["failed_count"],
        "rule_results": rule_eval["results"],
        "metrics": metrics,
        "requirements_summary": _compact_summary(
            req_summary, ("blocked_items", "mandatory_incomplete_items", "changed_items")
        ),
        "tests_summary": _compact_summary(
            test_summary, ("failed_items", "pending_items", "blocked_items", "failed_critical_items")
        ),
        "bugs_summary": _compact_summary(
            bug_summary, ("open_critical_items", "open_high_items")
        ),
        "docs_summary": _compact_summary(doc_summary, ("missing_required_items",)),
        "dependencies_summary": _compact_summary(dep_summary, ("unready_items",)),
        "recommendations": recommendations,
    }


def _compact_summary(summary: Dict[str, Any], strip_keys: tuple[str, ...]) -> Dict[str, Any]:
    """Strip heavy nested item lists before persisting JSON summaries while keeping counts."""
    compact = dict(summary)
    for key in strip_keys:
        if key in compact:
            compact[key] = [
                {
                    k: item.get(k)
                    for k in (
                        "id",
                        "req_code",
                        "test_code",
                        "bug_code",
                        "doc_type",
                        "dependency_name",
                        "title",
                        "status",
                        "severity",
                        "priority",
                    )
                    if k in item
                }
                for item in compact[key]
            ]
    return compact


def _sync_release_status_from_decision(
    conn: sqlite3.Connection, release: Dict[str, Any], decision: str
) -> None:
    """Update release workflow status cleanly unless already approved or released."""
    current = release.get("status", "planning")
    if current in ("approved", "released"):
        return
    mapping = {"READY": "ready", "AT_RISK": "at_risk", "BLOCKED": "blocked"}
    new_status = mapping.get(decision)
    if new_status and new_status != current:
        release_model.update_release_status(conn, release["id"], new_status)


def analyze_release(
    conn: sqlite3.Connection,
    release_id: int,
    save_result: bool = True,
    analyzed_by: str = "ReleaseGuard Engine",
    trigger_source: str = "manual",
    notes: str = "",
) -> Dict[str, Any]:
    """Load release artifacts from SQLite, run complete evaluation, and optionally persist."""
    ensure_default_rules(conn)
    release = release_model.get_release_by_id(conn, release_id)
    if not release:
        raise ValueError(f"Release {release_id} not found.")

    requirements = requirement_model.list_requirements(conn, release_id)
    test_cases = test_model.list_test_cases(conn, release_id)
    bugs = bug_model.list_bugs(conn, release_id)
    documents = document_model.list_documents(conn, release_id)
    dependencies = release_model.list_dependencies(conn, release_id)
    rules = rule_model.get_active_rules_for_release(conn, release_id)

    report = evaluate_release_bundle(
        release, requirements, test_cases, bugs, documents, dependencies, rules
    )

    if save_result:
        analysis_id = release_model.save_analysis_result(
            conn,
            release_id,
            report,
            analyzed_by=analyzed_by,
            trigger_source=trigger_source,
            notes=notes,
        )
        report["id"] = analysis_id
        _sync_release_status_from_decision(conn, release, report["decision"])

    return report


def simulate_what_if(
    conn: sqlite3.Connection,
    release_id: int,
    overrides: Dict[str, Any],
) -> Dict[str, Any]:
    """Simulate readiness impact of hypothetical fixes without mutating SQLite data."""
    ensure_default_rules(conn)
    release = release_model.get_release_by_id(conn, release_id)
    if not release:
        raise ValueError(f"Release {release_id} not found.")

    requirements = copy.deepcopy(requirement_model.list_requirements(conn, release_id))
    test_cases = copy.deepcopy(test_model.list_test_cases(conn, release_id))
    bugs = copy.deepcopy(bug_model.list_bugs(conn, release_id))
    documents = copy.deepcopy(document_model.list_documents(conn, release_id))
    dependencies = copy.deepcopy(release_model.list_dependencies(conn, release_id))
    rules = copy.deepcopy(rule_model.get_active_rules_for_release(conn, release_id))

    baseline = evaluate_release_bundle(
        release, requirements, test_cases, bugs, documents, dependencies, rules
    )

    # Apply non-destructive simulation overrides
    if overrides.get("resolve_critical_bugs"):
        for bug in bugs:
            if bug.get("severity") == "critical" and bug.get("status") in ("open", "in_progress"):
                bug["status"] = "resolved"
    elif overrides.get("resolve_bug_count"):
        to_close = int(overrides["resolve_bug_count"])
        for bug in bugs:
            if to_close <= 0:
                break
            if bug.get("severity") == "critical" and bug.get("status") in ("open", "in_progress"):
                bug["status"] = "resolved"
                to_close -= 1

    if overrides.get("resolve_high_bugs"):
        for bug in bugs:
            if bug.get("severity") == "high" and bug.get("status") in ("open", "in_progress"):
                bug["status"] = "resolved"

    if overrides.get("pass_pending_tests"):
        for tc in test_cases:
            if tc.get("status") == "pending":
                tc["status"] = "passed"

    if overrides.get("fix_failed_tests"):
        for tc in test_cases:
            if tc.get("status") in ("failed", "blocked"):
                tc["status"] = "passed"

    if overrides.get("complete_missing_docs"):
        for doc in documents:
            if int(doc.get("required", 1)) == 1 and doc.get("status") not in ("uploaded", "approved"):
                doc["status"] = "uploaded"

    if overrides.get("verify_requirements"):
        for req in requirements:
            if req.get("status") != "verified":
                req["status"] = "verified"
            req["changed_flag"] = 0

    if overrides.get("ready_dependencies"):
        for dep in dependencies:
            dep["status"] = "ready"

    simulated = evaluate_release_bundle(
        release, requirements, test_cases, bugs, documents, dependencies, rules
    )

    return {
        "release": release,
        "overrides": overrides,
        "baseline": baseline,
        "simulated": simulated,
        "score_delta": round(simulated["readiness_score"] - baseline["readiness_score"], 1),
        "blocker_delta": simulated["blocker_count"] - baseline["blocker_count"],
    }


def compute_change_impact(
    conn: sqlite3.Connection,
    release_id: int,
    requirement_id: Optional[int] = None,
) -> Dict[str, Any]:
    """Trace requirements that changed (or a chosen requirement) to affected test cases & open bugs."""
    requirements = requirement_model.list_requirements(conn, release_id)
    test_cases = test_model.list_test_cases(conn, release_id)
    bugs = bug_model.list_bugs(conn, release_id)

    if requirement_id is not None:
        target_reqs = [r for r in requirements if r["id"] == requirement_id]
    else:
        target_reqs = [r for r in requirements if int(r.get("changed_flag", 0)) == 1]

    impacted_items: List[Dict[str, Any]] = []
    affected_test_ids = set()
    affected_bug_ids = set()

    for req in target_reqs:
        linked_tests = [tc for tc in test_cases if tc.get("requirement_id") == req["id"]]
        linked_bugs = [b for b in bugs if b.get("requirement_id") == req["id"]]
        for tc in linked_tests:
            affected_test_ids.add(tc["id"])
        for bug in linked_bugs:
            affected_bug_ids.add(bug["id"])

        retest_needed = [
            tc for tc in linked_tests if tc.get("status") != "passed" or int(req.get("changed_flag", 0)) == 1
        ]
        impacted_items.append(
            {
                "requirement": req,
                "linked_tests": linked_tests,
                "linked_bugs": linked_bugs,
                "retest_count": len(retest_needed),
                "impact_severity": (
                    "CRITICAL"
                    if req.get("priority") == "critical" or len(linked_bugs) > 0
                    else ("HIGH" if len(linked_tests) >= 2 else "MEDIUM")
                ),
            }
        )

    return {
        "changed_requirements": target_reqs,
        "impacted_items": impacted_items,
        "total_changed_requirements": len(target_reqs),
        "total_affected_tests": len(affected_test_ids),
        "total_affected_bugs": len(affected_bug_ids),
    }


def compare_releases(
    conn: sqlite3.Connection,
    release_id_a: int,
    release_id_b: int,
) -> Dict[str, Any]:
    """Compare readiness scores, domain metrics, blockers, and rules across two releases."""
    rel_a = release_model.get_release_by_id(conn, release_id_a)
    rel_b = release_model.get_release_by_id(conn, release_id_b)
    if not rel_a or not rel_b:
        raise ValueError("Both releases must exist to compare readiness.")

    report_a = analyze_release(conn, release_id_a, save_result=False)
    report_b = analyze_release(conn, release_id_b, save_result=False)

    score_delta = round(report_b["readiness_score"] - report_a["readiness_score"], 1)
    rules_b_by_key = {r["rule_key"]: r for r in report_b["rule_results"]}
    rule_comparison = []
    for r_a in report_a["rule_results"]:
        r_b = rules_b_by_key.get(r_a["rule_key"])
        rule_comparison.append(
            {
                "name": r_a["name"],
                "rule_key": r_a["rule_key"],
                "a_actual": r_a["actual_value"],
                "a_passed": r_a["passed"],
                "b_actual": r_b["actual_value"] if r_b else None,
                "b_passed": r_b["passed"] if r_b else None,
                "unit": r_a.get("unit", ""),
            }
        )

    return {
        "release_a": rel_a,
        "release_b": rel_b,
        "report_a": report_a,
        "report_b": report_b,
        "score_delta": score_delta,
        "rule_comparison": rule_comparison,
    }
