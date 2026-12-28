"""Integration tests for ReleaseGuard JSON REST API endpoints."""


def test_api_health_projects_and_releases(app_factory):
    client = app_factory("apipr", seed_data=True).test_client()
    h = client.get("/api/health").get_json()
    assert h["ok"] is True and h["total_projects"] >= 1 and h["total_releases"] >= 1
    assert client.get("/api/projects").get_json()["count"] >= 1
    assert client.get("/api/releases").get_json()["count"] >= 1
