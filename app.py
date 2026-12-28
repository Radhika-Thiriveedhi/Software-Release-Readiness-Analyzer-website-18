"""Flask application factory and entrypoint for ReleaseGuard."""

from __future__ import annotations

from typing import Type

from flask import Flask, abort, flash, redirect, render_template, request, url_for
from werkzeug.exceptions import RequestEntityTooLarge

from config import Config
from database.db import close_db, get_connection, init_db
from routes import register_blueprints
from services.project_service import seed_demo_if_empty
from utils.date_utils import format_date, format_timestamp, relative_due_label
from utils.file_handler import ensure_directory
from utils.helpers import (
    decision_badge_class,
    format_bytes,
    risk_badge_class,
    severity_badge_class,
    status_badge_class,
)
from utils.security import apply_security_headers, generate_csrf_token, validate_csrf_token


def create_app(config_class: Type[Config] | Config = Config) -> Flask:
    """Create and configure the ReleaseGuard Flask application."""
    app = Flask(
        __name__,
        template_folder="templates",
        static_folder="static",
    )
    app.config.from_object(config_class)

    ensure_directory(app.config["INSTANCE_DIR"])
    ensure_directory(app.config["UPLOAD_FOLDER"])
    ensure_directory(app.config["REPORTS_FOLDER"])
    init_db(app.config["DATABASE_PATH"])

    if app.config.get("SEED_DEMO_DATA", False):
        conn = get_connection(app.config["DATABASE_PATH"])
        try:
            seed_demo_if_empty(conn)
        finally:
            conn.close()

    app.teardown_appcontext(close_db)
    register_blueprints(app)

    @app.before_request
    def verify_csrf_on_mutation():
        if request.method in ("POST", "PUT", "PATCH", "DELETE") and app.config.get(
            "WTF_CSRF_ENABLED", True
        ):
            submitted = request.form.get("csrf_token") or request.headers.get("X-CSRF-Token")
            if not validate_csrf_token(submitted):
                abort(403, description="Invalid or missing CSRF security token.")

    @app.after_request
    def add_security_headers(response):
        return apply_security_headers(response)

    @app.context_processor
    def inject_globals():
        return {
            "app_name": app.config.get("APP_NAME", "ReleaseGuard"),
            "app_tagline": app.config.get(
                "APP_TAGLINE", "Software Release Readiness & Gate Governance"
            ),
            "csrf_token": generate_csrf_token,
        }

    app.jinja_env.filters["format_bytes"] = format_bytes
    app.jinja_env.filters["format_date"] = format_date
    app.jinja_env.filters["format_ts"] = format_timestamp
    app.jinja_env.filters["due_label"] = relative_due_label
    app.jinja_env.filters["decision_badge"] = decision_badge_class
    app.jinja_env.filters["risk_badge"] = risk_badge_class
    app.jinja_env.filters["severity_badge"] = severity_badge_class
    app.jinja_env.filters["status_badge"] = status_badge_class

    @app.errorhandler(404)
    def not_found(_error):
        return render_template("errors/404.html"), 404

    @app.errorhandler(413)
    @app.errorhandler(RequestEntityTooLarge)
    def file_too_large(_error):
        limit_mb = round(app.config["MAX_CONTENT_LENGTH"] / (1024 * 1024), 1)
        flash(f"Uploaded file exceeds the {limit_mb} MB size cap.", "danger")
        return redirect(request.referrer or url_for("documents.upload_document"))

    @app.errorhandler(500)
    def internal_error(_error):
        return render_template("errors/500.html"), 500

    return app


app = create_app()


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5058, debug=False)
