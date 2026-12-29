"""Offline end-to-end smoke suite exercising isolated ReleaseGuard Flask routes."""

from __future__ import annotations

import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import create_app
from config import TestConfig


def run_smoke_verification() -> dict:
    """Boot isolated app, verify HTML and JSON API routes cleanly."""
    with tempfile.TemporaryDirectory(prefix="rg_smoke_", ignore_cleanup_errors=True) as tmp_dir:
        tmp = Path(tmp_dir)

        class SmokeCfg(TestConfig):
            TESTING = True
            WTF_CSRF_ENABLED = False
            SEED_DEMO_DATA = True
            INSTANCE_DIR = tmp
            DATABASE_PATH = tmp / "smoke.db"
            UPLOAD_FOLDER = tmp / "uploads"
            REPORTS_FOLDER = tmp / "reports"

        client = create_app(SmokeCfg).test_client()
        for route in ("/", "/dashboard", "/projects/", "/releases/", "/analysis/", "/approvals/", "/reports/", "/api/health", "/api/diagnostics"):
            if client.get(route).status_code != 200:
                raise RuntimeError(f"Smoke GET {route} failed")

        projects = client.get("/api/projects").get_json()["projects"]
        releases = client.get("/api/releases").get_json()["releases"]
        rid = releases[0]["id"]
        for extra in ("/api/analytics/gates", "/api/analytics/signoffs", f"/api/releases/{rid}/gate-analytics", f"/api/releases/{rid}/signoff-audit"):
            if client.get(extra).status_code != 200:
                raise RuntimeError(f"Smoke GET {extra} failed")
        return {"ok": True, "project_count": len(projects), "release_count": len(releases), "analytics_checked": True}


if __name__ == "__main__":
    out = run_smoke_verification()
    print(f"smoke_complete={out['ok']} project_count={out['project_count']} release_count={out['release_count']}")
