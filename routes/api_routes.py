"""Read-only JSON REST API endpoints for ReleaseGuard portfolio, readiness, and blockers."""

from __future__ import annotations

from flask import Blueprint, current_app, jsonify, request

from analyzer.release_analyzer import analyze_release
from database.db import get_db
from models import release_model
from services import project_service, release_service
from utils.security import audit_runtime_config

api_bp = Blueprint("api", __name__, url_prefix="/api")


def _load_release_or_404(release_id: int):
    rel = release_model.get_release_by_id(get_db(), release_id)
    if not rel:
        return None, (jsonify({"ok": False, "error": "Release not found"}), 404)
    return rel, None


@api_bp.route("/health")
def api_health():
    """Return SQLite health, release/project totals, and runtime security posture."""
    conn = get_db()
    dash = release_service.get_dashboard_summary(conn)
    return jsonify(
        {
            "ok": True,
            "service": "ReleaseGuard",
            "total_projects": dash.get("total_projects", 0),
            "total_releases": dash.get("total_releases", 0),
            "security": audit_runtime_config(current_app.config),
        }
    )


@api_bp.route("/projects")
def api_list_projects():
    """List software projects with release rollups."""
    projects = project_service.list_projects(get_db())
    return jsonify({"ok": True, "count": len(projects), "projects": projects})


@api_bp.route("/releases")
def api_list_releases():
    """List release candidates with optional environment filter."""
    env = request.args.get("environment", "").strip().lower()
    releases = release_model.list_releases(get_db())
    if env:
        releases = [r for r in releases if str(r.get("environment", "")).lower() == env]
    return jsonify({"ok": True, "count": len(releases), "releases": releases})


@api_bp.route("/releases/<int:release_id>/readiness")
def api_release_readiness(release_id: int):
    """Return live readiness evaluation scores, decision, risk, and blockers for a release."""
    rel, err = _load_release_or_404(release_id)
    if err is not None:
        return err
    report = analyze_release(get_db(), int(rel["id"]), save_result=False, trigger_source="api")
    return jsonify(
        {
            "ok": True,
            "release_id": rel["id"],
            "version": rel["version"],
            "readiness_score": report["readiness_score"],
            "decision": report["decision"],
            "risk_score": report["risk_score"],
            "risk_level": report["risk_level"],
            "blocker_count": report["blocker_count"],
            "blockers": report["blockers"],
        }
    )


@api_bp.route("/diagnostics")
def api_diagnostics():
    """Expose gate configuration thresholds and aggregate blocker posture."""
    from analyzer.diagnostics import summarize_gate_configuration

    conn = get_db()
    dash = release_service.get_dashboard_summary(conn)
    return jsonify(
        {
            "ok": True,
            "gate_config": summarize_gate_configuration(current_app.config),
            "portfolio_status": {
                "ready_count": dash.get("ready_count", 0),
                "at_risk_count": dash.get("at_risk_count", 0),
                "blocked_count": dash.get("blocked_count", 0),
            },
        }
    )


@api_bp.route("/analytics/gates")
def api_portfolio_gate_analytics():
    """Return cross-release blocker pressure and readiness posture analytics."""
    from analyzer.gate_analytics import summarize_portfolio_gate_analytics, summarize_release_gate_analytics

    conn = get_db()
    rels = release_model.list_releases(conn)
    analyzed = [
        summarize_release_gate_analytics(r, analyze_release(conn, int(r["id"]), save_result=False, trigger_source="api"))
        for r in rels
    ]
    return jsonify({"ok": True, "analytics": summarize_portfolio_gate_analytics(analyzed), "releases": analyzed})


@api_bp.route("/releases/<int:release_id>/gate-analytics")
def api_release_gate_analytics(release_id: int):
    """Return detailed domain bottlenecks and blocker pressure for a single release."""
    from analyzer.gate_analytics import summarize_release_gate_analytics

    rel, err = _load_release_or_404(release_id)
    if err is not None:
        return err
    report = analyze_release(get_db(), int(rel["id"]), save_result=False, trigger_source="api")
    return jsonify({"ok": True, "analytics": summarize_release_gate_analytics(rel, report)})


@api_bp.route("/analytics/signoffs")
def api_portfolio_signoffs():
    """Return stakeholder approval quorum and governance gate summary across releases."""
    from analyzer.signoff_readiness import audit_release_signoff_readiness, summarize_portfolio_signoffs
    from models import approval_model

    conn = get_db()
    rels = release_model.list_releases(conn)
    audits = []
    for rel in rels:
        rid = int(rel["id"])
        rep = analyze_release(conn, rid, save_result=False, trigger_source="api")
        apps = approval_model.list_approvals(conn, release_id=rid)
        audits.append(audit_release_signoff_readiness(rel, rep, apps))
    return jsonify({"ok": True, "signoffs": summarize_portfolio_signoffs(audits), "releases": audits})


@api_bp.route("/releases/<int:release_id>/signoff-audit")
def api_release_signoff_audit(release_id: int):
    """Return sign-off quorum, pending reviewers, and governance gate badge for one release."""
    from analyzer.signoff_readiness import audit_release_signoff_readiness
    from models import approval_model

    rel, err = _load_release_or_404(release_id)
    if err is not None:
        return err
    conn = get_db()
    rep = analyze_release(conn, int(rel["id"]), save_result=False, trigger_source="api")
    apps = approval_model.list_approvals(conn, release_id=int(rel["id"]))
    return jsonify({"ok": True, "audit": audit_release_signoff_readiness(rel, rep, apps)})
