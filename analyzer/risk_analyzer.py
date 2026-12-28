"""Predict release risk level and score from quality, defect, and schedule signals."""

from __future__ import annotations

from typing import Any, Dict, List

from utils.date_utils import days_until


def analyze_risk(
    release: Dict[str, Any],
    req_summary: Dict[str, Any],
    test_summary: Dict[str, Any],
    bug_summary: Dict[str, Any],
    doc_summary: Dict[str, Any],
    dep_summary: Dict[str, Any],
) -> Dict[str, Any]:
    """Compute release risk score (0–100) and explainable risk factors."""
    risk_score = 0.0
    factors: List[Dict[str, Any]] = []

    open_critical = int(bug_summary.get("open_critical", 0))
    open_high = int(bug_summary.get("open_high", 0))
    if open_critical > 0:
        pts = min(40.0, open_critical * 14.0)
        risk_score += pts
        factors.append(
            {
                "factor": "Unresolved Critical Defects",
                "severity": "critical",
                "points": round(pts, 1),
                "detail": f"{open_critical} critical bug(s) remain open or in progress.",
            }
        )

    if open_high > 0:
        pts = min(18.0, open_high * 5.0)
        risk_score += pts
        factors.append(
            {
                "factor": "Unresolved High-Severity Defects",
                "severity": "high",
                "points": round(pts, 1),
                "detail": f"{open_high} high-severity bug(s) could impact production stability.",
            }
        )

    failed_tests = int(test_summary.get("failed_count", 0))
    pending_tests = int(test_summary.get("pending_count", 0))
    exec_rate = float(test_summary.get("execution_rate", 0.0))
    if failed_tests > 0 or exec_rate < 95.0:
        pts = min(22.0, failed_tests * 4.5 + max(0.0, (95.0 - exec_rate) * 0.25))
        if pts >= 1.0:
            risk_score += pts
            factors.append(
                {
                    "factor": "Test Execution & Regression Exposure",
                    "severity": "high" if failed_tests > 0 else "medium",
                    "points": round(pts, 1),
                    "detail": f"{failed_tests} failed test(s), {pending_tests} pending ({exec_rate:.1f}% executed).",
                }
            )

    missing_docs = int(doc_summary.get("missing_required_count", 0))
    if missing_docs > 0:
        pts = min(12.0, missing_docs * 5.0)
        risk_score += pts
        factors.append(
            {
                "factor": "Compliance & Runbook Gaps",
                "severity": "high",
                "points": round(pts, 1),
                "detail": f"{missing_docs} mandatory release document(s) are not yet uploaded or approved.",
            }
        )

    changed_reqs = int(req_summary.get("changed_count", 0))
    incomplete_mand = int(req_summary.get("mandatory_incomplete_count", 0))
    if changed_reqs > 0 or incomplete_mand > 0:
        pts = min(15.0, incomplete_mand * 5.0 + changed_reqs * 4.0)
        risk_score += pts
        factors.append(
            {
                "factor": "Requirement Volatility & Incomplete Scope",
                "severity": "medium" if incomplete_mand == 0 else "high",
                "points": round(pts, 1),
                "detail": f"{incomplete_mand} mandatory requirement(s) unverified; {changed_reqs} recently changed.",
            }
        )

    unready_deps = int(dep_summary.get("unready_count", 0))
    if unready_deps > 0:
        pts = min(12.0, unready_deps * 6.0)
        risk_score += pts
        factors.append(
            {
                "factor": "Upstream & Migration Dependency Risk",
                "severity": "high",
                "points": round(pts, 1),
                "detail": f"{unready_deps} dependency item(s) are pending, blocked, or failed.",
            }
        )

    days_left = days_until(release.get("target_date"))
    if days_left is not None and days_left <= 3 and risk_score > 15:
        pts = 10.0 if days_left <= 0 else 6.0
        risk_score += pts
        factors.append(
            {
                "factor": "Tight Deployment Window",
                "severity": "high" if days_left <= 0 else "medium",
                "points": pts,
                "detail": (
                    "Target release date has already passed."
                    if days_left < 0
                    else f"Only {days_left} day(s) remaining before scheduled target date."
                ),
            }
        )

    risk_score = round(min(100.0, risk_score), 1)
    if risk_score >= 65.0 or open_critical >= 2:
        risk_level = "CRITICAL"
    elif risk_score >= 40.0 or open_critical == 1:
        risk_level = "HIGH"
    elif risk_score >= 18.0:
        risk_level = "MEDIUM"
    else:
        risk_level = "LOW"

    return {
        "risk_score": risk_score,
        "risk_level": risk_level,
        "factors": factors,
    }
