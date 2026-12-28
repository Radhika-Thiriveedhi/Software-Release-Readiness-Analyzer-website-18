"""Repository-layer SQLite query tests across ReleaseGuard models."""

from database.db import get_db
from models import approval_model, bug_model, release_model, rule_model


def test_model_joined_queries_seeded(app_factory):
    app = app_factory("modsq", seed_data=True)
    with app.app_context():
        conn = get_db()
        approvals = approval_model.list_approvals(conn)
        assert len(approvals) >= 1 and "project_code" in approvals[0]
        assert approval_model.get_approval_by_id(conn, approvals[0]["id"]) is not None
        assert isinstance(rule_model.list_rules(conn), list)
        assert isinstance(rule_model.list_rules(conn, release_id=1, include_global=False), list)


def test_history_and_bug_model(app_factory):
    app = app_factory("modbh", seed_data=True)
    with app.app_context():
        conn = get_db()
        assert isinstance(release_model.list_analysis_history(conn, release_id=1), list)
        assert isinstance(release_model.list_analysis_history(conn, release_id=None), list)
        bid = bug_model.create_bug(conn, 1, "BUG-991", "Memory leak on pool close")
        assert bid > 0


def test_seed_demo_idempotent(app_factory):
    from services.project_service import list_projects, seed_demo_if_empty

    app = app_factory("idem", seed_data=True)
    with app.app_context():
        conn = get_db()
        first = len(list_projects(conn))
        seed_demo_if_empty(conn)
        assert len(list_projects(conn)) == first
