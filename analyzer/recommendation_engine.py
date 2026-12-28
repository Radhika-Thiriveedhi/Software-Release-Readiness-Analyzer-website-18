"""Automated recommendation engine generating prioritized remediation actions."""

from __future__ import annotations

from typing import Any, Dict, List


def generate_recommendations(
    req_summary: Dict[str, Any],
    test_summary: Dict[str, Any],
    bug_summary: Dict[str, Any],
    doc_summary: Dict[str, Any],
    dep_summary: Dict[str, Any],
    rule_eval_summary: Dict[str, Any],
) -> List[Dict[str, Any]]:
    """Build ordered, specific next-step recommendations from failed gate findings."""
    recommendations: List[Dict[str, Any]] = []

    open_crit = bug_summary.get("open_critical_items", [])
    if open_crit:
        codes = ", ".join(b.get("bug_code", "") for b in open_crit[:5])
        noun = "bug" if len(open_crit) == 1 else "bugs"
        recommendations.append(
            {
                "priority": "P0",
                "category": "bugs",
                "action": f"Resolve the {len(open_crit)} unresolved critical {noun} ({codes}).",
                "impact": "Clears hard critical-bug gate and lowers release risk significantly.",
                "owner": "Engineering & QA",
            }
        )

    missing_docs = doc_summary.get("missing_required_items", [])
    if missing_docs:
        titles = ", ".join(d.get("title", d.get("doc_type", "")) for d in missing_docs[:4])
        noun = "document" if len(missing_docs) == 1 else "documents"
        recommendations.append(
            {
                "priority": "P0",
                "category": "documentation",
                "action": f"Upload and approve {len(missing_docs)} missing mandatory {noun}: {titles}.",
                "impact": "Satisfies audit and deployment runbook readiness gate.",
                "owner": "Release Manager",
            }
        )

    failed_crit_tests = test_summary.get("failed_critical_items", [])
    if failed_crit_tests:
        codes = ", ".join(t.get("test_code", "") for t in failed_crit_tests[:4])
        recommendations.append(
            {
                "priority": "P0",
                "category": "testing",
                "action": f"Investigate and re-run {len(failed_crit_tests)} failing critical test case(s): {codes}.",
                "impact": "Restores critical path verification before go/no-go review.",
                "owner": "QA Lead",
            }
        )

    incomplete_mand = req_summary.get("mandatory_incomplete_items", [])
    if incomplete_mand:
        codes = ", ".join(r.get("req_code", "") for r in incomplete_mand[:4])
        recommendations.append(
            {
                "priority": "P0",
                "category": "requirements",
                "action": f"Verify {len(incomplete_mand)} remaining mandatory requirement(s): {codes}.",
                "impact": "Brings mandatory scope completion to 100%.",
                "owner": "Product & Engineering",
            }
        )

    unready_deps = dep_summary.get("unready_items", [])
    if unready_deps:
        names = ", ".join(d.get("dependency_name", "") for d in unready_deps[:3])
        recommendations.append(
            {
                "priority": "P1",
                "category": "dependencies",
                "action": f"Confirm readiness for {len(unready_deps)} pending/blocked dependency item(s): {names}.",
                "impact": "Prevents runtime deployment mismatches across services or migrations.",
                "owner": "Platform Team",
            }
        )

    pending_tests = test_summary.get("pending_count", 0)
    failed_non_crit = max(0, test_summary.get("failed_count", 0) - len(failed_crit_tests))
    if pending_tests > 0 or failed_non_crit > 0:
        recommendations.append(
            {
                "priority": "P1",
                "category": "testing",
                "action": f"Complete {pending_tests} pending test(s) and triage {failed_non_crit} remaining failed test(s).",
                "impact": "Raises test execution completion and pass rate above gate thresholds.",
                "owner": "QA Team",
            }
        )

    changed_reqs = req_summary.get("changed_items", [])
    if changed_reqs:
        codes = ", ".join(r.get("req_code", "") for r in changed_reqs[:4])
        recommendations.append(
            {
                "priority": "P1",
                "category": "requirements",
                "action": f"Re-verify test cases impacted by changed requirement(s): {codes}.",
                "impact": "Eliminates regression blind spots introduced by late scope edits.",
                "owner": "QA & Product Lead",
            }
        )

    open_high = bug_summary.get("open_high", 0)
    if open_high > 0:
        recommendations.append(
            {
                "priority": "P2",
                "category": "bugs",
                "action": f"Triage {open_high} open high-severity bug(s) or document rollback mitigation.",
                "impact": "Reduces post-release incident probability.",
                "owner": "Engineering Lead",
            }
        )

    if not recommendations:
        failed_custom = rule_eval_summary.get("failed_blockers", []) + rule_eval_summary.get(
            "failed_warnings", []
        )
        for item in failed_custom:
            recommendations.append(
                {
                    "priority": "P1" if item.get("is_blocker") else "P2",
                    "category": item.get("category", "rules"),
                    "action": f"Satisfy release rule '{item.get('name')}': {item.get('message')}.",
                    "impact": "Achieves full compliance with active release policy.",
                    "owner": "Release Manager",
                }
            )

    if not recommendations:
        recommendations.append(
            {
                "priority": "P2",
                "category": "approval",
                "action": "All readiness checks pass. Proceed to final stakeholder sign-off and deployment.",
                "impact": "Completes governance audit trail prior to production rollout.",
                "owner": "Release Manager",
            }
        )

    return recommendations
