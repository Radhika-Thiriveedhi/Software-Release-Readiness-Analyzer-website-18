"""Detect hard release blockers preventing deployment."""

from __future__ import annotations

from typing import Any, Dict, List


def detect_blockers(
    req_summary: Dict[str, Any],
    test_summary: Dict[str, Any],
    bug_summary: Dict[str, Any],
    doc_summary: Dict[str, Any],
    dep_summary: Dict[str, Any],
    rule_eval_summary: Dict[str, Any],
) -> List[Dict[str, Any]]:
    """Aggregate actionable release blockers from entity findings and blocker rules."""
    blockers: List[Dict[str, Any]] = []
    seen_keys = set()

    def _add(
        key: str,
        category: str,
        severity: str,
        title: str,
        detail: str,
        entity_ref: str = "",
    ) -> None:
        if key in seen_keys:
            return
        seen_keys.add(key)
        blockers.append(
            {
                "key": key,
                "category": category,
                "severity": severity,
                "title": title,
                "detail": detail,
                "entity_ref": entity_ref,
            }
        )

    for bug in bug_summary.get("open_critical_items", []):
        code = bug.get("bug_code", f"BUG-{bug.get('id')}")
        _add(
            key=f"bug:{code}",
            category="bugs",
            severity="critical",
            title=f"Unresolved Critical Bug: {code}",
            detail=f"{bug.get('title')} (Status: {bug.get('status')}, Component: {bug.get('component', 'Core')})",
            entity_ref=code,
        )

    for tc in test_summary.get("failed_critical_items", []):
        code = tc.get("test_code", f"TC-{tc.get('id')}")
        _add(
            key=f"test:{code}",
            category="testing",
            severity="critical",
            title=f"Critical Test {str(tc.get('status')).title()}: {code}",
            detail=f"{tc.get('title')} in {tc.get('suite')} suite.",
            entity_ref=code,
        )

    for doc in doc_summary.get("missing_required_items", []):
        title = doc.get("title") or doc.get("doc_type")
        _add(
            key=f"doc:{doc.get('doc_type')}:{doc.get('id', title)}",
            category="documentation",
            severity="high",
            title=f"Missing Mandatory Document: {title}",
            detail=f"Document '{title}' is currently '{doc.get('status')}' and must be uploaded or approved.",
            entity_ref=str(doc.get("doc_type", "")),
        )

    for req in req_summary.get("blocked_items", []):
        code = req.get("req_code", f"REQ-{req.get('id')}")
        _add(
            key=f"req:{code}",
            category="requirements",
            severity="critical",
            title=f"Blocked Requirement: {code}",
            detail=f"{req.get('title')} is marked blocked.",
            entity_ref=code,
        )

    for dep in dep_summary.get("unready_items", []):
        if dep.get("status") in ("blocked", "failed"):
            name = dep.get("dependency_name", "Dependency")
            _add(
                key=f"dep:{dep.get('id', name)}",
                category="dependencies",
                severity="high",
                title=f"Dependency {str(dep.get('status')).title()}: {name}",
                detail=f"Required {dep.get('required_version') or 'artifact'} owned by {dep.get('owner')}.",
                entity_ref=name,
            )

    # Also capture failed hard-blocker rules not already covered by individual entity blockers
    for rule_res in rule_eval_summary.get("failed_blockers", []):
        metric = rule_res.get("metric")
        # Avoid noisy duplicate if exact entity items already added above unless custom/threshold rule
        already_granular = (
            (metric == "open_critical_bugs" and bug_summary.get("open_critical", 0) > 0)
            or (metric == "missing_required_docs" and doc_summary.get("missing_required_count", 0) > 0)
            or (
                metric == "required_docs_completion_pct"
                and doc_summary.get("missing_required_count", 0) > 0
            )
            or (metric == "failed_critical_tests" and test_summary.get("failed_critical_count", 0) > 0)
        )
        if not already_granular:
            _add(
                key=f"rule:{rule_res.get('rule_key')}",
                category=rule_res.get("category", "rules"),
                severity="critical",
                title=f"Gate Rule Failed: {rule_res.get('name')}",
                detail=rule_res.get("message", ""),
                entity_ref=rule_res.get("rule_key", ""),
            )

    return blockers
