"""Evaluate required and optional release documentation readiness."""

from __future__ import annotations

from typing import Any, Dict, List

from utils.helpers import percentage

PRESENT_DOC_STATUSES = ("uploaded", "approved")


def check_documentation(documents: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Analyze presence and approval status of mandatory release documents."""
    total = len(documents)
    required_docs = [d for d in documents if int(d.get("required", 1)) == 1]
    required_total = len(required_docs)

    present_required = [d for d in required_docs if d.get("status") in PRESENT_DOC_STATUSES]
    missing_required = [d for d in required_docs if d.get("status") not in PRESENT_DOC_STATUSES]
    approved_count = sum(1 for d in documents if d.get("status") == "approved")
    draft_count = sum(1 for d in documents if d.get("status") == "draft")

    if required_total > 0:
        required_completion_rate = percentage(len(present_required), required_total)
    elif total > 0:
        present_any = sum(1 for d in documents if d.get("status") in PRESENT_DOC_STATUSES)
        required_completion_rate = percentage(present_any, total)
    else:
        required_completion_rate = 0.0

    return {
        "total": total,
        "required_total": required_total,
        "present_required_count": len(present_required),
        "missing_required_count": len(missing_required),
        "missing_required_items": missing_required,
        "approved_count": approved_count,
        "draft_count": draft_count,
        "required_completion_rate": required_completion_rate,
        "all_required_present": (required_total > 0 and len(missing_required) == 0),
    }
