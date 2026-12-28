"""Configuration settings for ReleaseGuard."""

from __future__ import annotations

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent


class Config:
    """Default application configuration."""

    APP_NAME = "ReleaseGuard"
    APP_TAGLINE = "Software Release Readiness & Gate Governance"
    SECRET_KEY = os.environ.get("RELEASEGUARD_SECRET_KEY", "releaseguard-dev-session-key-change-in-prod")

    INSTANCE_DIR = BASE_DIR / "instance"
    DATABASE_PATH = Path(
        os.environ.get("RELEASEGUARD_DB_PATH", str(INSTANCE_DIR / "releaseguard.db"))
    )
    UPLOAD_FOLDER = BASE_DIR / "uploads"
    REPORTS_FOLDER = BASE_DIR / "generated_reports"
    SAMPLE_DATA_FOLDER = BASE_DIR / "sample_data"

    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16 MB upload cap
    ALLOWED_DOC_EXTENSIONS = {"pdf", "txt", "md", "docx", "csv", "xlsx", "json"}
    ALLOWED_DATA_EXTENSIONS = {"csv", "xlsx"}

    WTF_CSRF_ENABLED = True
    SEED_DEMO_DATA = True

    # Readiness decision thresholds
    READY_SCORE_THRESHOLD = 85.0
    AT_RISK_SCORE_THRESHOLD = 60.0

    # Session hardening
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"


class TestConfig(Config):
    """Isolated configuration for automated pytest suite."""

    TESTING = True
    WTF_CSRF_ENABLED = False
    SEED_DEMO_DATA = False
    SECRET_KEY = "releaseguard-test-secret"
