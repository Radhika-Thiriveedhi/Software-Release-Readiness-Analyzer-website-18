"""Unit tests for ReleaseGuard diagnostics and gate auditing helpers."""

from analyzer.diagnostics import summarize_blocker_categories, summarize_gate_configuration
from analyzer.gate_auditor import audit_release_gate, rank_blocked_releases


def test_gate_config_and_blocker_grouping(app_factory):
    app = app_factory("diag", seed_data=False)
    cfg = summarize_gate_configuration(app.config)
    assert cfg["ready_threshold"] == 85.0 and "pdf" in cfg["doc_extensions"]
    counts = summarize_blocker_categories([{"category": "bugs"}, {"category": "bugs"}, {"category": "testing"}])
    assert counts == {"bugs": 2, "testing": 1}


def test_gate_audit_and_ranking():
    assert audit_release_gate({"decision": "READY", "blocker_count": 0, "readiness_score": 92.0})["passed"] is True
    assert audit_release_gate({"decision": "BLOCKED", "blocker_count": 1, "readiness_score": 88.0})["passed"] is False
    ranked = rank_blocked_releases([{"version": "1.0", "latest_decision": "READY", "latest_score": 90}, {"version": "2.0", "latest_decision": "BLOCKED", "latest_score": 65}])
    assert ranked[0]["version"] == "2.0"


def test_empty_blocker_categories():
    assert summarize_blocker_categories([]) == {}


def test_rank_multi_status_order():
    items = [
        {"version": "1.1", "latest_decision": "READY", "latest_score": 95},
        {"version": "2.0", "latest_decision": "BLOCKED", "latest_score": 70},
        {"version": "2.1", "latest_decision": "BLOCKED", "latest_score": 45},
    ]
    ranked = rank_blocked_releases(items)
    assert [r["version"] for r in ranked] == ["2.1", "2.0", "1.1"]
