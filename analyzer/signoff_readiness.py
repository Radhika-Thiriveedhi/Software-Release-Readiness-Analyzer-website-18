"""Stakeholder sign-off governance, quorum checks, and promotion readiness analytics."""

from __future__ import annotations

from typing import Any


def compute_approval_quorum(approvals: list[dict[str, Any]], required_signoffs: int = 2) -> dict[str, Any]:
    """Compute approved vs pending/rejected sign-offs relative to release quorum."""
    total = len(approvals or [])
    approved = sum(1 for a in (approvals or []) if str(a.get("decision", "")).lower() == "approved")
    rejected = sum(1 for a in (approvals or []) if str(a.get("decision", "")).lower() in {"rejected", "changes_requested"})
    pending = max(0, total - approved - rejected)
    pct = round(min(100.0, (approved / required_signoffs) * 100.0), 1) if required_signoffs > 0 else 100.0
    return {
        "total_requests": total,
        "approved_count": approved,
        "rejected_count": rejected,
        "pending_count": pending,
        "quorum_met": approved >= required_signoffs and rejected == 0,
        "quorum_pct": pct,
    }


def format_signoff_gate_badge(gate_decision: str, quorum: dict[str, Any]) -> dict[str, str]:
    """Classify technical readiness plus stakeholder sign-off quorum into release badge."""
    dec = str(gate_decision or "BLOCKED").upper()
    if dec == "BLOCKED" or int(quorum.get("rejected_count", 0)) > 0:
        return {"label": "Blocked", "tone": "crimson"}
    if dec == "READY" and bool(quorum.get("quorum_met", False)):
        return {"label": "Approved for Release", "tone": "pine"}
    return {"label": "Awaiting Sign-Off", "tone": "amber"}


def list_pending_reviewers(approvals: list[dict[str, Any]]) -> list[str]:
    """Return formatted reviewer names and roles still pending sign-off."""
    pending = []
    for a in approvals or []:
        if str(a.get("decision", "pending")).lower() == "pending":
            name = a.get("reviewer_name", "Reviewer")
            role = a.get("reviewer_role", "Stakeholder")
            pending.append(f"{name} ({role})")
    return pending


def audit_release_signoff_readiness(
    release: dict[str, Any],
    report: dict[str, Any],
    approvals: list[dict[str, Any]],
) -> dict[str, Any]:
    """Assemble technical gate status, approval quorum, and pending reviewer list."""
    quorum = compute_approval_quorum(approvals)
    gate_badge = format_signoff_gate_badge(report.get("decision", "BLOCKED"), quorum)
    return {
        "release_id": release.get("id"),
        "version": release.get("version", ""),
        "technical_decision": report.get("decision", "BLOCKED"),
        "quorum": quorum,
        "signoff_gate": gate_badge,
        "pending_reviewers": list_pending_reviewers(approvals),
    }


def summarize_portfolio_signoffs(audits: list[dict[str, Any]]) -> dict[str, Any]:
    """Aggregate Approved, Awaiting Sign-Off, and Blocked counts across portfolio."""
    if not audits:
        return {"evaluated_releases": 0, "approved_releases": 0, "blocked_releases": 0, "grade": "A"}
    approved = sum(1 for a in audits if a["signoff_gate"]["label"] == "Approved for Release")
    blocked = sum(1 for a in audits if a["signoff_gate"]["label"] == "Blocked")
    grade = "A" if blocked == 0 and approved == len(audits) else ("B" if blocked == 0 else "C")
    return {"evaluated_releases": len(audits), "approved_releases": approved, "blocked_releases": blocked, "grade": grade}


def format_signoff_headline(audits: list[dict[str, Any]]) -> str:
    """Format concise executive summary of releases awaiting approvals or blocked."""
    blocked = [a for a in audits if a["signoff_gate"]["label"] == "Blocked"]
    if not blocked:
        return "Zero releases currently blocked by stakeholder rejections or gate blockers."
    tags = ", ".join(str(a.get("version", "")) for a in blocked[:3])
    return f"Sign-off blocked on release(s): {tags}"
