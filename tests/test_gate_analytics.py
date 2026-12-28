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
