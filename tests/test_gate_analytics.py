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


def test_gate_analytics_api_endpoints(app_factory):
    client = app_factory("gtapi", seed_data=True).test_client()
    port = client.get("/api/analytics/gates").get_json()
    assert port["ok"] is True and port["analytics"]["evaluated_releases"] >= 2
    rid = client.get("/api/releases").get_json()["releases"][0]["id"]
    single = client.get(f"/api/releases/{rid}/gate-analytics").get_json()
    assert single["ok"] is True and single["analytics"]["release_id"] == rid


def test_gate_analytics_missing_404(app_factory):
    assert app_factory("gt404", seed_data=False).test_client().get("/api/releases/9999/gate-analytics").status_code == 404


def test_empty_portfolio_summary_zero():
    assert summarize_portfolio_gate_analytics([]) == {"evaluated_releases": 0, "average_pressure": 0.0, "clear_releases": 0}


def test_blocker_pressure_capped_100():
    res = compute_blocker_pressure_index([{"severity": "critical"}] * 10)
    assert res["pressure_index"] == 100.0 and res["pressure_band"] == "Critical"


def test_gate_analytics_security_headers(app_factory):
    resp = app_factory("gthdr", seed_data=False).test_client().get("/api/analytics/gates")
    assert resp.headers.get("X-Content-Type-Options") == "nosniff"
    assert resp.headers.get("Cross-Origin-Opener-Policy") == "same-origin"


def test_pressure_bands_moderate_elevated():
    assert compute_blocker_pressure_index([{"severity": "high"}])["pressure_band"] == "Moderate"
    assert compute_blocker_pressure_index([{"severity": "high"}, {"severity": "high"}])["pressure_band"] == "Elevated"


def test_portfolio_mixed_clear_count():
    out = summarize_portfolio_gate_analytics([
        {"pressure": {"blocker_count": 0, "pressure_index": 0.0}},
        {"pressure": {"blocker_count": 2, "pressure_index": 45.0}},
    ])
    assert out["evaluated_releases"] == 2 and out["clear_releases"] == 1 and out["average_pressure"] == 22.5


def test_unknown_blocker_severity_default():
    res = compute_blocker_pressure_index([{"severity": "unknown"}])
    assert res["pressure_index"] == 6.0
