"""Unit and API tests for severity-weighted release gate analytics."""

from analyzer.gate_analytics import (
    compute_blocker_pressure_index,
    format_bottleneck_headline,
    rank_domain_bottlenecks,
    summarize_portfolio_gate_analytics,
    summarize_release_gate_analytics,
)


def test_blocker_pressure_and_headline():
    assert compute_blocker_pressure_index([])["pressure_band"] == "Clear"
    crit = compute_blocker_pressure_index([{"severity": "critical"}, {"severity": "critical"}])
    assert crit["pressure_index"] == 60.0 and crit["pressure_band"] == "Critical"
    assert "All release domains" in format_bottleneck_headline([{"domain": "testing", "score": 95.0}])


def test_domain_bottleneck_ranking():
    ranked = rank_domain_bottlenecks({"testing": 72.0, "bugs": 40.0, "documentation": 95.0})
    assert ranked[0]["domain"] == "bugs" and ranked[0]["deficit"] == 60.0
    assert "bugs (40.0%)" in format_bottleneck_headline(ranked)


def test_summarize_release_gate_empty():
    out = summarize_release_gate_analytics({"id": 9, "version": "1.0.0"}, {})
    assert out["release_id"] == 9 and out["weakest_domain"] == "none"
