"""Unit tests for release_service."""

from __future__ import annotations

from pathlib import Path

from database.db import get_connection, init_db
from services import project_service, release_service


def _setup_conn(tmp_path: Path):
    db_path = tmp_path / "test_releases.db"
    init_db(db_path)
    return get_connection(db_path)


def test_create_release_and_dependencies(tmp_path: Path):
    conn = _setup_conn(tmp_path)
    try:
        _, _, pid = project_service.create_project(conn, "API-GW", "API Gateway")
        ok, _, rid = release_service.create_release(
            conn,
            project_id=pid,
            version="2.0.0",
            title="Gateway v2 Rollout",
            target_date="2027-02-01",
            release_type="major",
            environment="Production",
            release_manager="Vikram Nair",
            seed_standard_docs=True,
        )
        assert ok is True
        assert rid is not None

        # Duplicate version should be rejected
        dup_ok, dup_msg, _ = release_service.create_release(
            conn, pid, "2.0.0", "Duplicate", "2027-02-01"
        )
        assert dup_ok is False
        assert "already exists" in dup_msg.lower()

        dep_ok, _ = release_service.add_dependency(
            conn, rid, "Auth Service", "service", "3.1", "pending", "IAM"
        )
        assert dep_ok is True

        overview = release_service.get_release_overview(conn, rid)
        assert overview is not None
        assert overview["release"]["version"] == "2.0.0"
        assert len(overview["dependencies"]) == 1
        assert overview["analysis"]["docs_summary"]["required_total"] == 4
    finally:
        conn.close()


def test_dashboard_summary_counts(tmp_path: Path):
    conn = _setup_conn(tmp_path)
    try:
        project_service.seed_demo_if_empty(conn)
        dash = release_service.get_dashboard_summary(conn)
        assert dash["total_projects"] >= 3
        assert dash["total_releases"] >= 4
        assert dash["ready_releases"] >= 2
        assert dash["blocked_releases"] >= 1
        assert dash["at_risk_releases"] >= 1
    finally:
        conn.close()


def test_missing_release_overview_none(tmp_path):
    conn = _setup_conn(tmp_path)
    try:
        assert release_service.get_release_overview(conn, 9999) is None
    finally:
        conn.close()


def test_compare_releases_delta_keys(tmp_path):
    from analyzer.release_analyzer import compare_releases

    conn = _setup_conn(tmp_path)
    try:
        project_service.seed_demo_if_empty(conn)
        rels = release_service.release_model.list_releases(conn)
        cmp_res = compare_releases(conn, rels[0]["id"], rels[1]["id"])
        assert "release_a" in cmp_res and "release_b" in cmp_res and "score_delta" in cmp_res
    finally:
        conn.close()
