"""Domain-weighted release gate pressure and bottleneck analytics."""

from __future__ import annotations

from typing import Any

BLOCKER_SEVERITY_WEIGHTS = {
    "critical": 30.0,
    "high": 15.0,
    "medium": 6.0,
    "low": 2.0,
}


def compute_blocker_pressure_index(blockers: list[dict[str, Any]]) -> dict[str, Any]:
    """Compute bounded 0-100 deployment pressure index from active release blockers."""
    if not blockers:
        return {"blocker_count": 0, "pressure_index": 0.0, "pressure_band": "Clear"}

    raw = sum(BLOCKER_SEVERITY_WEIGHTS.get(str(b.get("severity", "medium")).lower(), 6.0) for b in blockers)
    pressure_index = round(min(100.0, raw), 1)
    band = "Critical" if pressure_index >= 60.0 else ("Elevated" if pressure_index >= 25.0 else "Moderate")
    return {"blocker_count": len(blockers), "pressure_index": pressure_index, "pressure_band": band}


def rank_domain_bottlenecks(domain_scores: dict[str, Any]) -> list[dict[str, Any]]:
    """Order release domains (requirements, testing, bugs, docs, deps) by lowest health score first."""
    rows = [
        {"domain": dom, "score": round(float(val or 0.0), 1), "deficit": round(max(0.0, 100.0 - float(val or 0.0)), 1)}
        for dom, val in (domain_scores or {}).items()
    ]
    return sorted(rows, key=lambda r: (r["score"], r["domain"]))
