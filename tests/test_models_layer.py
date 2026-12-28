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
