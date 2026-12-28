"""Flask blueprint registration and shared route release-context resolver."""

from __future__ import annotations

import sqlite3
from typing import Any, Dict, List, Optional, Tuple

from flask import Flask, request, session

from models import release_model


def resolve_release_context(
    conn: sqlite3.Connection, explicit_release_id: Optional[int] = None
) -> Tuple[List[Dict[str, Any]], Optional[Dict[str, Any]]]:
    """Return all releases and the active selected release (query param -> session -> first)."""
    releases = release_model.list_releases(conn)
    if not releases:
        session.pop("active_release_id", None)
        return [], None

    candidate_id = explicit_release_id
    if candidate_id is None:
        raw_q = request.args.get("release_id") or request.form.get("release_id")
        if raw_q and str(raw_q).isdigit():
            candidate_id = int(raw_q)

    if candidate_id is None:
        sess_id = session.get("active_release_id")
        if sess_id and str(sess_id).isdigit():
            candidate_id = int(sess_id)

    active = next((r for r in releases if r["id"] == candidate_id), None)
    if active is None:
        # Prefer a blocked/at-risk release first or simply first release
        active = next((r for r in releases if r.get("latest_decision") == "BLOCKED"), releases[0])

    session["active_release_id"] = active["id"]
    return releases, active


def register_blueprints(app: Flask) -> None:
    """Register all feature blueprints with the Flask application."""
    from routes.analysis_routes import analysis_bp
    from routes.api_routes import api_bp
    from routes.approval_routes import approval_bp
    from routes.bug_routes import bug_bp
    from routes.dashboard_routes import dashboard_bp
    from routes.document_routes import document_bp
    from routes.main_routes import main_bp
    from routes.project_routes import project_bp
    from routes.release_routes import release_bp
    from routes.report_routes import report_bp
    from routes.requirement_routes import requirement_bp
    from routes.rule_routes import rule_bp
    from routes.test_routes import test_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(project_bp)
    app.register_blueprint(release_bp)
    app.register_blueprint(requirement_bp)
    app.register_blueprint(test_bp)
    app.register_blueprint(bug_bp)
    app.register_blueprint(document_bp)
    app.register_blueprint(analysis_bp)
    app.register_blueprint(approval_bp)
    app.register_blueprint(rule_bp)
    app.register_blueprint(report_bp)
    app.register_blueprint(api_bp)
