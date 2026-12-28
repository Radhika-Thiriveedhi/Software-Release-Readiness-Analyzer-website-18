"""Evaluate upstream service, schema migration, and external release dependencies."""

from __future__ import annotations

from typing import Any, Dict, List

from utils.helpers import percentage


def check_dependencies(dependencies: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Analyze readiness of external services, database migrations, and linked packages."""
    total = len(dependencies)
    ready_items = [d for d in dependencies if d.get("status") == "ready"]
    pending_items = [d for d in dependencies if d.get("status") == "pending"]
    blocked_items = [d for d in dependencies if d.get("status") in ("blocked", "failed")]

    # Having zero declared external dependencies is considered ready (no blocking upstream dependencies).
    ready_rate = percentage(len(ready_items), total) if total > 0 else 100.0

    return {
        "total": total,
        "ready_count": len(ready_items),
        "pending_count": len(pending_items),
        "blocked_count": len(blocked_items),
        "unready_count": len(pending_items) + len(blocked_items),
        "unready_items": blocked_items + pending_items,
        "ready_rate": ready_rate,
        "all_ready": len(pending_items) == 0 and len(blocked_items) == 0,
    }
