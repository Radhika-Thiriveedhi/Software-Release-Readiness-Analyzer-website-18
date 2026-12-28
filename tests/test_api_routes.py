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


def test_main_and_dashboard_pages(app_factory):
    for seeded in (False, True):
        c = app_factory(f"dash_{seeded}", seed_data=seeded).test_client()
        assert c.get("/").status_code == 200 and c.get("/dashboard").status_code == 200


def test_api_releases_environment_filter(app_factory):
    client = app_factory("apienvf", seed_data=True).test_client()
    none_res = client.get("/api/releases?environment=staging_nonexistent").get_json()
    assert none_res["ok"] is True and none_res["count"] == 0


def test_api_security_headers(app_factory):
    client = app_factory("apihdr", seed_data=True).test_client()
    for p in ("/api/health", "/api/projects", "/api/releases", "/api/diagnostics"):
        r = client.get(p)
        assert r.headers.get("Cross-Origin-Opener-Policy") == "same-origin"
        assert r.headers.get("X-Content-Type-Options") == "nosniff"


def test_api_empty_workspace_counts(app_factory):
    c = app_factory("apiemp", seed_data=False).test_client()
    assert c.get("/api/projects").get_json()["count"] == 0
    assert c.get("/api/releases").get_json()["count"] == 0


def test_api_diagnostics_empty_safe(app_factory):
    d = app_factory("demp", seed_data=False).test_client().get("/api/diagnostics").get_json()
    assert d["ok"] is True and d["portfolio_status"]["blocked_count"] == 0


def test_api_projects_fields_present(app_factory):
    items = app_factory("apipf", seed_data=True).test_client().get("/api/projects").get_json()["projects"]
    assert all("code" in p and "name" in p for p in items)


def test_api_release_readiness_blockers_list(app_factory):
    res = app_factory("apiblk", seed_data=True).test_client().get("/api/releases/1/readiness").get_json()
    assert isinstance(res["blockers"], list) and res["decision"] in {"READY", "AT_RISK", "BLOCKED"}


def test_health_release_count_matches_list(app_factory):
    c = app_factory("hlthcnt", seed_data=True).test_client()
    h = c.get("/api/health").get_json()
    rels = c.get("/api/releases").get_json()
    assert h["total_releases"] == rels["count"]


def test_api_projects_count_consistency(app_factory):
    res = app_factory("pjcnt", seed_data=True).test_client().get("/api/projects").get_json()
    assert res["count"] == len(res["projects"])
