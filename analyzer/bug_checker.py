"""Evaluate unresolved defects and critical/high severity blockers."""

from __future__ import annotations

from typing import Any, Dict, List

from utils.constants import UNRESOLVED_BUG_STATUSES


def check_bugs(bugs: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Analyze defect counts by severity and resolution status."""
    total = len(bugs)
    unresolved = [b for b in bugs if b.get("status") in UNRESOLVED_BUG_STATUSES]
    resolved = [b for b in bugs if b.get("status") not in UNRESOLVED_BUG_STATUSES]

    open_critical_items = [b for b in unresolved if b.get("severity") == "critical"]
    open_high_items = [b for b in unresolved if b.get("severity") == "high"]
    open_medium_items = [b for b in unresolved if b.get("severity") == "medium"]
    open_low_items = [b for b in unresolved if b.get("severity") == "low"]

    by_severity = {
        "critical": sum(1 for b in bugs if b.get("severity") == "critical"),
        "high": sum(1 for b in bugs if b.get("severity") == "high"),
        "medium": sum(1 for b in bugs if b.get("severity") == "medium"),
        "low": sum(1 for b in bugs if b.get("severity") == "low"),
    }

    unassigned_critical = [
        b
        for b in open_critical_items + open_high_items
        if not b.get("assignee") or str(b.get("assignee")).strip().lower() == "unassigned"
    ]

    return {
        "total": total,
        "open_total": len(unresolved),
        "resolved_total": len(resolved),
        "open_critical": len(open_critical_items),
        "open_high": len(open_high_items),
        "open_medium": len(open_medium_items),
        "open_low": len(open_low_items),
        "open_critical_items": open_critical_items,
        "open_high_items": open_high_items,
        "unassigned_severe_count": len(unassigned_critical),
        "by_severity": by_severity,
        "has_critical_bugs": len(open_critical_items) > 0,
    }
