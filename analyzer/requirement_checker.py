"""Evaluate release requirements completion and mandatory gate status."""

from __future__ import annotations

from typing import Any, Dict, List

from utils.helpers import percentage


def check_requirements(requirements: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Analyze requirement verification, mandatory coverage, and requirement change flags."""
    total = len(requirements)
    verified = sum(1 for r in requirements if r.get("status") == "verified")
    in_progress = sum(1 for r in requirements if r.get("status") == "in_progress")
    pending = sum(1 for r in requirements if r.get("status") == "pending")
    blocked_items = [r for r in requirements if r.get("status") == "blocked"]

    mandatory_items = [r for r in requirements if int(r.get("is_mandatory", 1)) == 1]
    mandatory_total = len(mandatory_items)
    mandatory_verified = sum(1 for r in mandatory_items if r.get("status") == "verified")
    mandatory_incomplete = [r for r in mandatory_items if r.get("status") != "verified"]

    changed_items = [r for r in requirements if int(r.get("changed_flag", 0)) == 1]

    if mandatory_total > 0:
        mandatory_completion_rate = percentage(mandatory_verified, mandatory_total)
    elif total > 0:
        mandatory_completion_rate = percentage(verified, total)
    else:
        mandatory_completion_rate = 0.0

    total_completion_rate = percentage(verified, total) if total > 0 else 0.0

    by_category: Dict[str, Dict[str, int]] = {}
    for req in requirements:
        cat = str(req.get("category") or "functional")
        bucket = by_category.setdefault(cat, {"total": 0, "verified": 0, "blocked": 0})
        bucket["total"] += 1
        if req.get("status") == "verified":
            bucket["verified"] += 1
        if req.get("status") == "blocked":
            bucket["blocked"] += 1

    return {
        "total": total,
        "verified": verified,
        "in_progress": in_progress,
        "pending": pending,
        "blocked_count": len(blocked_items),
        "blocked_items": blocked_items,
        "mandatory_total": mandatory_total,
        "mandatory_verified": mandatory_verified,
        "mandatory_incomplete_count": len(mandatory_incomplete),
        "mandatory_incomplete_items": mandatory_incomplete,
        "changed_count": len(changed_items),
        "changed_items": changed_items,
        "total_completion_rate": total_completion_rate,
        "mandatory_completion_rate": mandatory_completion_rate,
        "all_mandatory_passed": (mandatory_total > 0 and len(mandatory_incomplete) == 0),
        "by_category": by_category,
    }
