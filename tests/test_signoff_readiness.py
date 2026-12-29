"""Unit and API tests for stakeholder sign-off governance analytics."""

from analyzer.signoff_readiness import (
    audit_release_signoff_readiness,
    compute_approval_quorum,
    format_signoff_gate_badge,
    format_signoff_headline,
    list_pending_reviewers,
    summarize_portfolio_signoffs,
)


def test_quorum_calculation_and_badges():
    q = compute_approval_quorum([{"decision": "approved"}, {"decision": "approved"}], required_signoffs=2)
    assert q["quorum_met"] is True and q["quorum_pct"] == 100.0
    assert format_signoff_gate_badge("READY", q)["label"] == "Approved for Release"
    assert format_signoff_gate_badge("BLOCKED", q)["label"] == "Blocked"
    assert format_signoff_gate_badge("READY", {"quorum_met": False, "rejected_count": 0})["label"] == "Awaiting Sign-Off"


def test_pending_reviewers_formatting():
    names = list_pending_reviewers([
        {"reviewer_name": "Priya", "reviewer_role": "QA Lead", "decision": "pending"},
        {"reviewer_name": "Arun", "reviewer_role": "Security", "decision": "approved"},
    ])
    assert names == ["Priya (QA Lead)"]


def test_signoff_api_endpoints(app_factory):
    client = app_factory("sgapi", seed_data=True).test_client()
    port = client.get("/api/analytics/signoffs").get_json()
    assert port["ok"] is True and port["signoffs"]["evaluated_releases"] >= 2
    rid = client.get("/api/releases").get_json()["releases"][0]["id"]
    single = client.get(f"/api/releases/{rid}/signoff-audit").get_json()
    assert single["ok"] is True and single["audit"]["release_id"] == rid


def test_missing_release_signoff_404(app_factory):
    assert app_factory("sg404", seed_data=False).test_client().get("/api/releases/9999/signoff-audit").status_code == 404


def test_rejection_overrides_ready_to_blocked():
    audit = audit_release_signoff_readiness(
        {"id": 1, "version": "3.0.0"},
        {"decision": "READY"},
        [{"decision": "approved"}, {"decision": "rejected", "reviewer_name": "Sec", "reviewer_role": "Security Lead"}],
    )
    assert audit["signoff_gate"]["label"] == "Blocked"


def test_empty_portfolio_signoff_grade_a():
    assert summarize_portfolio_signoffs([]) == {"evaluated_releases": 0, "approved_releases": 0, "blocked_releases": 0, "grade": "A"}


def test_signoff_endpoint_headers(app_factory):
    resp = app_factory("sghdr", seed_data=False).test_client().get("/api/analytics/signoffs")
    assert resp.headers.get("X-Content-Type-Options") == "nosniff"
    assert resp.headers.get("Cross-Origin-Opener-Policy") == "same-origin"


def test_signoff_headline_clean_case():
    assert "Zero releases" in format_signoff_headline([{"version": "1.0", "signoff_gate": {"label": "Approved for Release"}}])


def test_portfolio_signoff_grade_b_c():
    b_res = summarize_portfolio_signoffs([{"signoff_gate": {"label": "Awaiting Sign-Off"}}])
    assert b_res["grade"] == "B" and b_res["blocked_releases"] == 0
    c_res = summarize_portfolio_signoffs([{"version": "2.0", "signoff_gate": {"label": "Blocked"}}])
    assert c_res["grade"] == "C" and c_res["blocked_releases"] == 1


def test_signoff_blocked_headline_lists_version():
    msg = format_signoff_headline([{"version": "2.5.0", "signoff_gate": {"label": "Blocked"}}])
    assert "2.5.0" in msg
