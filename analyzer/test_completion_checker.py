"""Evaluate test execution completion and pass rates across test suites."""

from __future__ import annotations

from typing import Any, Dict, List

from utils.helpers import percentage


def check_test_completion(test_cases: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Analyze test execution rates, pass/fail distribution, and critical test failures."""
    total = len(test_cases)
    passed = sum(1 for t in test_cases if t.get("status") == "passed")
    failed_items = [t for t in test_cases if t.get("status") == "failed"]
    pending_items = [t for t in test_cases if t.get("status") == "pending"]
    blocked_items = [t for t in test_cases if t.get("status") == "blocked"]
    skipped = sum(1 for t in test_cases if t.get("status") == "skipped")

    active_total = max(0, total - skipped)
    executed_count = passed + len(failed_items) + len(blocked_items)

    execution_rate = percentage(executed_count, active_total) if active_total > 0 else 0.0
    pass_rate = percentage(passed, active_total) if active_total > 0 else 0.0
    executed_pass_rate = percentage(passed, executed_count) if executed_count > 0 else 0.0

    failed_critical = [
        t
        for t in test_cases
        if t.get("priority") == "critical" and t.get("status") in ("failed", "blocked")
    ]

    by_suite: Dict[str, Dict[str, int]] = {}
    for tc in test_cases:
        suite = str(tc.get("suite") or "regression")
        bucket = by_suite.setdefault(
            suite, {"total": 0, "passed": 0, "failed": 0, "pending": 0, "blocked": 0, "skipped": 0}
        )
        bucket["total"] += 1
        st = str(tc.get("status") or "pending")
        if st in bucket:
            bucket[st] += 1

    return {
        "total": total,
        "active_total": active_total,
        "executed_count": executed_count,
        "passed": passed,
        "failed_count": len(failed_items),
        "failed_items": failed_items,
        "pending_count": len(pending_items),
        "pending_items": pending_items,
        "blocked_count": len(blocked_items),
        "blocked_items": blocked_items,
        "skipped": skipped,
        "failed_critical_count": len(failed_critical),
        "failed_critical_items": failed_critical,
        "execution_rate": execution_rate,
        "pass_rate": pass_rate,
        "executed_pass_rate": executed_pass_rate,
        "by_suite": by_suite,
    }
