"""Unit tests for ReleaseGuard diagnostics and gate auditing helpers."""

from analyzer.diagnostics import summarize_blocker_categories, summarize_gate_configuration
from analyzer.gate_auditor import audit_release_gate, rank_blocked_releases


def test_gate_config_and_blocker_grouping(app_factory):
    app = app_factory("diag", seed_data=False)
    cfg = summarize_gate_configuration(app.config)
    assert cfg["ready_threshold"] == 85.0 and "pdf" in cfg["doc_extensions"]
    counts = summarize_blocker_categories([{"category": "bugs"}, {"category": "bugs"}, {"category": "testing"}])
    assert counts == {"bugs": 2, "testing": 1}
