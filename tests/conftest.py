"""Shared isolated Flask application fixtures for ReleaseGuard pytest suites."""

from __future__ import annotations

import pytest

from app import create_app
from config import TestConfig


@pytest.fixture
def app_factory(tmp_path):
    """Create isolated ReleaseGuard Flask apps backed by tmp_path SQLite and exports."""

    def _build(tag: str = "rg", csrf_enabled: bool = False, seed_data: bool = True):
        class IsolatedCfg(TestConfig):
            TESTING = True
            WTF_CSRF_ENABLED = csrf_enabled
            SEED_DEMO_DATA = seed_data
            INSTANCE_DIR = tmp_path / f"inst_{tag}"
            DATABASE_PATH = INSTANCE_DIR / f"{tag}.db"
            UPLOAD_FOLDER = tmp_path / f"up_{tag}"
            REPORTS_FOLDER = tmp_path / f"rep_{tag}"

        return create_app(IsolatedCfg)

    return _build
