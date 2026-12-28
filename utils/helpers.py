"""Formatting, safe conversion, and semantic badge helpers."""

from __future__ import annotations

import json
from typing import Any


def safe_int(value: Any, default: int = 0) -> int:
    """Convert value to int safely."""
    try:
        return int(float(value))
    except (TypeError, ValueError):
        return default


def safe_float(value: Any, default: float = 0.0) -> float:
    """Convert value to float safely."""
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def percentage(part: float | int, total: float | int, decimals: int = 1) -> float:
    """Compute bounded percentage 0..100 safely."""
    if not total or total <= 0:
        return 0.0
    val = (float(part) / float(total)) * 100.0
    return round(max(0.0, min(100.0, val)), decimals)


def safe_json_loads(raw: str | None, fallback: Any = None) -> Any:
    """Parse JSON safely with fallback."""
    if not raw:
        return {} if fallback is None else fallback
    try:
        return json.loads(raw)
    except (TypeError, ValueError):
        return {} if fallback is None else fallback


def format_bytes(size_bytes: int | float | None) -> str:
    """Format byte size into human-readable string."""
    size = float(size_bytes or 0)
    for unit in ("B", "KB", "MB", "GB"):
        if size < 1024 or unit == "GB":
            return f"{int(size)} {unit}" if unit == "B" else f"{size:.1f} {unit}"
        size /= 1024.0
    return "0 B"


def decision_badge_class(decision: str | None) -> str:
    """Map readiness decision to zero-blue CSS badge class."""
    val = (decision or "").upper()
    if val in ("READY", "APPROVED"):
        return "rg-badge-ready"
    if val in ("AT_RISK", "CHANGES_REQUESTED"):
        return "rg-badge-risk"
    if val in ("BLOCKED", "REJECTED"):
        return "rg-badge-blocked"
    return "rg-badge-neutral"


def risk_badge_class(risk_level: str | None) -> str:
    """Map risk level to zero-blue CSS badge class."""
    val = (risk_level or "").upper()
    if val == "LOW":
        return "rg-badge-ready"
    if val == "MEDIUM":
        return "rg-badge-risk"
    if val in ("HIGH", "CRITICAL"):
        return "rg-badge-blocked"
    return "rg-badge-neutral"


def severity_badge_class(severity: str | None) -> str:
    """Map bug/blocker severity to CSS badge class."""
    val = (severity or "").lower()
    if val == "critical":
        return "rg-badge-blocked"
    if val == "high":
        return "rg-badge-terracotta"
    if val == "medium":
        return "rg-badge-risk"
    return "rg-badge-neutral"


def status_badge_class(status: str | None) -> str:
    """Map entity status across requirements, tests, bugs, docs, and releases."""
    val = (status or "").lower()
    if val in ("ready", "verified", "passed", "resolved", "approved", "uploaded", "released"):
        return "rg-badge-ready"
    if val in ("in_testing", "in_progress", "draft", "at_risk", "changes_requested"):
        return "rg-badge-risk"
    if val in ("blocked", "failed", "open", "missing", "rejected"):
        return "rg-badge-blocked"
    return "rg-badge-neutral"
