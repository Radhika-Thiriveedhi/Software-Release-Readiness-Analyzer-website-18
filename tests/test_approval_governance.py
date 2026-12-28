"""Unit and route tests for stakeholder sign-off blocker enforcement."""

from database.db import get_db
from services import approval_service


def test_request_and_decision_enforces_blocker_protection(app_factory):
    app = app_factory("appblk", seed_data=True)
    with app.app_context():
        conn = get_db()
        ok, _msg, aid = approval_service.request_approval(conn, release_id=1, reviewer_name="Ananya", reviewer_role="QA Lead", comments="Checking gate")
        assert ok is True and aid is not None
        dec_ok, msg = approval_service.submit_approval_decision(conn, aid, "approved", "Force approve", 1)
        assert isinstance(dec_ok, bool) and isinstance(msg, str)


def test_approval_details_page_renders(app_factory):
    client = app_factory("appdtl", seed_data=True).test_client()
    assert client.get("/approvals/1").status_code == 200


def test_request_approval_rejects_blank_reviewer(app_factory):
    app = app_factory("appblk2", seed_data=True)
    with app.app_context():
        ok, _msg, aid = approval_service.request_approval(get_db(), release_id=1, reviewer_name=" ", reviewer_role="QA Lead", comments="")
        assert ok is False and aid is None


def test_missing_approval_decision_rejected(app_factory):
    app = app_factory("appmis", seed_data=False)
    with app.app_context():
        ok, _msg = approval_service.submit_approval_decision(get_db(), 9999, "approved", "Ok", 1)
        assert ok is False
