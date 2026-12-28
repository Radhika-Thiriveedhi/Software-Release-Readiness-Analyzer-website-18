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


def summarize_release_gate_analytics(release: dict[str, Any], report: dict[str, Any]) -> dict[str, Any]:
    """Assemble blocker pressure, weakest domains, and readiness posture for one release."""
    pressure = compute_blocker_pressure_index(report.get("blockers", []))
    bottlenecks = rank_domain_bottlenecks(report.get("domain_scores", {}))
    weakest = bottlenecks[0]["domain"] if bottlenecks else "none"
    return {
        "release_id": release.get("id"),
        "version": release.get("version", ""),
        "decision": report.get("decision", "BLOCKED"),
        "readiness_score": float(report.get("readiness_score", 0.0)),
        "pressure": pressure,
        "weakest_domain": weakest,
        "domain_bottlenecks": bottlenecks,
    }


def summarize_portfolio_gate_analytics(items: list[dict[str, Any]]) -> dict[str, Any]:
    """Summarize average blocker pressure and clear vs constrained releases."""
    if not items:
        return {"evaluated_releases": 0, "average_pressure": 0.0, "clear_releases": 0}
    avg_p = round(sum(i["pressure"]["pressure_index"] for i in items) / len(items), 1)
    clear_cnt = sum(1 for i in items if i["pressure"]["blocker_count"] == 0)
    return {"evaluated_releases": len(items), "average_pressure": avg_p, "clear_releases": clear_cnt}


def format_bottleneck_headline(bottlenecks: list[dict[str, Any]]) -> str:
    """Format human-readable bottleneck headline highlighting domains below 85%."""
    weak = [b for b in bottlenecks if float(b.get("score", 100.0)) < 85.0]
    if not weak:
        return "All release domains meet >= 85% readiness threshold."
    top = ", ".join(f"{b['domain']} ({b['score']}%)" for b in weak[:3])
    return f"Domains below threshold: {top}"
