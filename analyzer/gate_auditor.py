"""Cross-release deployment readiness and blocker threshold auditor."""

from __future__ import annotations

from typing import Any


def audit_release_gate(report: dict[str, Any], max_blockers: int = 0) -> dict[str, Any]:
    """Determine whether a readiness report clears blocker and READY thresholds cleanly."""
    decision = str(report.get("decision", "BLOCKED")).upper()
    blockers = int(report.get("blocker_count", 0))
    passed = decision == "READY" and blockers <= max_blockers
    return {
        "passed": passed,
        "decision": decision,
        "readiness_score": float(report.get("readiness_score", 0.0)),
        "blocker_count": blockers,
        "risk_level": str(report.get("risk_level", "HIGH")),
    }


def rank_blocked_releases(releases: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Order releases putting lowest readiness score and BLOCKED status first."""
    return sorted(
        releases,
        key=lambda r: (
            0 if str(r.get("latest_decision", "")).upper() == "BLOCKED" else 1,
            float(r.get("latest_score") or 0.0),
            str(r.get("version", "")),
        ),
    )
