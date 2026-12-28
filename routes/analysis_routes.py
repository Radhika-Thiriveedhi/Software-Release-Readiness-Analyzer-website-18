"""Routes for readiness analysis, blockers, risk prediction, recommendations, and What-If simulation."""

from __future__ import annotations

from flask import Blueprint, flash, jsonify, redirect, render_template, request, url_for

from analyzer.release_analyzer import analyze_release, compute_change_impact, simulate_what_if
from database.db import get_db
from models import release_model
from routes import resolve_release_context

analysis_bp = Blueprint("analysis", __name__, url_prefix="/analysis")


def _get_or_preview_analysis(conn, release_id: int):
    stored = release_model.get_latest_analysis_result(conn, release_id)
    if stored is not None:
        return stored
    return analyze_release(conn, release_id, save_result=False, trigger_source="preview")


@analysis_bp.route("/")
def readiness_analysis():
    """Main readiness analyzer hub with live evaluation, What-If Simulator, and history."""
    conn = get_db()
    releases, active_release = resolve_release_context(conn)
    analysis = None
    history = []
    impact = None

    if active_release:
        analysis = _get_or_preview_analysis(conn, active_release["id"])
        history = release_model.list_analysis_history(conn, release_id=active_release["id"], limit=15)
        impact = compute_change_impact(conn, active_release["id"])

    return render_template(
        "analysis/readiness_analysis.html",
        releases=releases,
        active_release=active_release,
        analysis=analysis,
        history=history,
        impact=impact,
    )


@analysis_bp.route("/<int:release_id>/run", methods=["POST"])
def run_analysis(release_id: int):
    """Execute full readiness evaluation and record snapshot in analysis_results & history."""
    conn = get_db()
    analyzed_by = (request.form.get("analyzed_by") or "Release Engineer").strip()
    notes = (request.form.get("notes") or "Manual readiness gate run").strip()
    try:
        report = analyze_release(
            conn,
            release_id,
            save_result=True,
            analyzed_by=analyzed_by,
            trigger_source="manual",
            notes=notes,
        )
        flash(
            f"Analysis completed: {report['readiness_score']}% — Decision: {report['decision']}.",
            "success" if report["decision"] == "READY" else ("warning" if report["decision"] == "AT_RISK" else "danger"),
        )
    except ValueError as exc:
        flash(str(exc), "danger")
        return redirect(url_for("analysis.readiness_analysis"))

    next_view = request.form.get("next") or "hub"
    if next_view == "details":
        return redirect(url_for("analysis.readiness_details", release_id=release_id))
    return redirect(url_for("analysis.readiness_analysis", release_id=release_id))


@analysis_bp.route("/details")
@analysis_bp.route("/<int:release_id>/details")
def readiness_details(release_id: int | None = None):
    """Detailed rule-by-rule and domain metrics breakdown."""
    conn = get_db()
    releases, active_release = resolve_release_context(conn, explicit_release_id=release_id)
    analysis = _get_or_preview_analysis(conn, active_release["id"]) if active_release else None
    history = (
        release_model.list_analysis_history(conn, release_id=active_release["id"], limit=20)
        if active_release
        else []
    )
    return render_template(
        "analysis/readiness_details.html",
        releases=releases,
        active_release=active_release,
        analysis=analysis,
        history=history,
    )


@analysis_bp.route("/blockers")
@analysis_bp.route("/<int:release_id>/blockers")
def blockers(release_id: int | None = None):
    """Display active blockers preventing release deployment."""
    conn = get_db()
    releases, active_release = resolve_release_context(conn, explicit_release_id=release_id)
    analysis = _get_or_preview_analysis(conn, active_release["id"]) if active_release else None
    return render_template(
        "analysis/blockers.html",
        releases=releases,
        active_release=active_release,
        analysis=analysis,
    )


@analysis_bp.route("/risk")
@analysis_bp.route("/<int:release_id>/risk")
def risk_analysis(release_id: int | None = None):
    """Display release risk prediction, drivers, and change impact matrix."""
    conn = get_db()
    releases, active_release = resolve_release_context(conn, explicit_release_id=release_id)
    analysis = _get_or_preview_analysis(conn, active_release["id"]) if active_release else None
    impact = compute_change_impact(conn, active_release["id"]) if active_release else None
    return render_template(
        "analysis/risk_analysis.html",
        releases=releases,
        active_release=active_release,
        analysis=analysis,
        impact=impact,
    )


@analysis_bp.route("/recommendations")
@analysis_bp.route("/<int:release_id>/recommendations")
def recommendations(release_id: int | None = None):
    """Display prioritized automated action recommendations."""
    conn = get_db()
    releases, active_release = resolve_release_context(conn, explicit_release_id=release_id)
    analysis = _get_or_preview_analysis(conn, active_release["id"]) if active_release else None
    return render_template(
        "analysis/recommendations.html",
        releases=releases,
        active_release=active_release,
        analysis=analysis,
    )


@analysis_bp.route("/<int:release_id>/simulate", methods=["POST"])
def simulate(release_id: int):
    """Run non-destructive What-If Readiness Simulation and return JSON comparison."""
    conn = get_db()
    payload = request.get_json(silent=True) or request.form.to_dict()
    overrides = {
        "resolve_critical_bugs": bool(payload.get("resolve_critical_bugs") in (True, "true", "on", "1", 1)),
        "resolve_high_bugs": bool(payload.get("resolve_high_bugs") in (True, "true", "on", "1", 1)),
        "pass_pending_tests": bool(payload.get("pass_pending_tests") in (True, "true", "on", "1", 1)),
        "fix_failed_tests": bool(payload.get("fix_failed_tests") in (True, "true", "on", "1", 1)),
        "complete_missing_docs": bool(payload.get("complete_missing_docs") in (True, "true", "on", "1", 1)),
        "verify_requirements": bool(payload.get("verify_requirements") in (True, "true", "on", "1", 1)),
        "ready_dependencies": bool(payload.get("ready_dependencies") in (True, "true", "on", "1", 1)),
    }
    try:
        result = simulate_what_if(conn, release_id, overrides)
        return jsonify(result)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 404
