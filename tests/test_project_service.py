"""Unit and integration tests for project_service."""

from __future__ import annotations

import io
from pathlib import Path

from database.db import get_connection, init_db
from services import project_service


def _setup_conn(tmp_path: Path):
    db_path = tmp_path / "test_projects.db"
    init_db(db_path)
    return get_connection(db_path)


def test_create_list_update_delete_project(tmp_path: Path):
    conn = _setup_conn(tmp_path)
    try:
        ok, msg, pid = project_service.create_project(
            conn,
            code="core-pay",
            name="Core Payment Service",
            description="Settlement engine",
            owner="Ananya",
            environment="Production",
        )
        assert ok is True
        assert pid is not None
        assert "created" in msg.lower()

        dup_ok, dup_msg, dup_id = project_service.create_project(
            conn, code="CORE-PAY", name="Duplicate"
        )
        assert dup_ok is False
        assert dup_id is None
        assert "already exists" in dup_msg.lower()

        projects = project_service.list_projects(conn)
        assert len(projects) == 1
        assert projects[0]["code"] == "CORE-PAY"

        upd_ok, _ = project_service.update_project(
            conn, pid, "Core Payment v2", "Updated desc", "Vikram", "https://git.local/core", "Staging"
        )
        assert upd_ok is True
        fetched = project_service.get_project_with_releases(conn, pid)
        assert fetched["name"] == "Core Payment v2"
        assert fetched["environment"] == "Staging"

        assert project_service.delete_project(conn, pid) is True
        assert project_service.list_projects(conn) == []
    finally:
        conn.close()


def test_import_projects_csv(tmp_path: Path):
    conn = _setup_conn(tmp_path)
    try:
        csv_bytes = io.BytesIO(
            b"code,name,description,owner,environment\n"
            b"AUTH-1,Auth Service,OAuth provider,Devika,Production\n"
            b"SEARCH-2,Search API,Catalog indexer,Rohan,Staging\n"
        )
        created, errors = project_service.import_projects_from_file(conn, csv_bytes, "projects.csv")
        assert created == 2
        assert errors == []
        assert len(project_service.list_projects(conn)) == 2
    finally:
        conn.close()


def test_missing_project_returns_none(tmp_path):
    from database.db import get_connection, init_db
    from services import project_service

    init_db(tmp_path / "p.db")
    conn = get_connection(tmp_path / "p.db")
    try:
        assert project_service.get_project_with_releases(conn, 9999) is None
    finally:
        conn.close()
