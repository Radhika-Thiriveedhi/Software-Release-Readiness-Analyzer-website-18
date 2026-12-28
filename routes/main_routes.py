"""Primary workspace landing and sample CSV download routes."""

from __future__ import annotations

from pathlib import Path

from flask import Blueprint, abort, current_app, render_template, send_from_directory

from database.db import get_db
from services import release_service
from utils.security import is_safe_path

main_bp = Blueprint("main", __name__)


@main_bp.route("/")
def index():
    """Render ReleaseGuard command overview landing page."""
    conn = get_db()
    summary = release_service.get_dashboard_summary(conn)
    return render_template("index.html", summary=summary)


@main_bp.route("/sample-data/<path:filename>")
def download_sample_csv(filename: str):
    """Serve bundled CSV sample files safely."""
    sample_dir = Path(current_app.config["SAMPLE_DATA_FOLDER"])
    candidate = sample_dir / filename
    if not is_safe_path(sample_dir, candidate) or not candidate.is_file():
        abort(404)
    return send_from_directory(sample_dir, candidate.name, as_attachment=True)
