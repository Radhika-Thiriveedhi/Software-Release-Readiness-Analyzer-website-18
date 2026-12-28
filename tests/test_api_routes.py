"""Integration tests for ReleaseGuard JSON REST API endpoints."""


def test_api_health_projects_and_releases(app_factory):
    client = app_factory("apipr", seed_data=True).test_client()
    h = client.get("/api/health").get_json()
    assert h["ok"] is True and h["total_projects"] >= 1 and h["total_releases"] >= 1
    assert client.get("/api/projects").get_json()["count"] >= 1
    assert client.get("/api/releases").get_json()["count"] >= 1


def test_api_readiness_diagnostics_and_404(app_factory):
    client = app_factory("apird", seed_data=True).test_client()
    rid = client.get("/api/releases").get_json()["releases"][0]["id"]
    rep = client.get(f"/api/releases/{rid}/readiness").get_json()
    assert rep["ok"] is True and rep["release_id"] == rid
    diag = client.get("/api/diagnostics").get_json()
    assert diag["ok"] is True and "gate_config" in diag
    assert client.get("/api/releases/9999/readiness").status_code == 404
