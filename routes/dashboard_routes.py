"""Dashboard routes and JSON metrics endpoints for Chart.js visualizations."""

from __future__ import annotations

from flask import Blueprint, jsonify, render_template

from database.db import get_db
from services import release_service

dashboard_bp = Blueprint("dashboard", __name__)


@dashboard_bp.route("/dashboard")
def dashboard():
    """Render executive release readiness dashboard."""
    conn = get_db()
    summary = release_service.get_dashboard_summary(conn)
    return render_template("dashboard.html", summary=summary)


@dashboard_bp.route("/dashboard/api/metrics")
def dashboard_metrics_api():
    """Provide structured JSON data for Dashboard Chart.js charts."""
    conn = get_db()
    summary = release_service.get_dashboard_summary(conn)
    releases = summary["releases"]
    history = list(reversed(summary["recent_history"]))

    return jsonify(
        {
            "status_counts": {
                "ready": summary["ready_releases"],
                "at_risk": summary["at_risk_releases"],
                "blocked": summary["blocked_releases"],
            },
            "release_scores": [
                {
                    "label": f"{r['project_code']} {r['version']}",
                    "score": float(r["latest_score"] or 0.0),
                    "decision": r.get("latest_decision") or r.get("status", "planning").upper(),
                }
                for r in releases
            ],
            "history_series": [
                {
                    "label": f"{h['project_code']} {h['version']} ({h['recorded_at'][:10]})",
                    "score": float(h["readiness_score"]),
                }
                for h in history
            ],
        }
    )
