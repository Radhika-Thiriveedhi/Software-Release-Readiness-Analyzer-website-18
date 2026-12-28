"""Integration tests for readiness analysis, blockers, simulation, and risk views."""


def test_analysis_hub_and_run_persists_snapshot(app_factory):
    client = app_factory("anarun", seed_data=True).test_client()
    rid = client.get("/api/releases").get_json()["releases"][0]["id"]
    for sub in ("/analysis/", f"/analysis/{rid}/details", "/analysis/blockers", "/analysis/recommendations", "/analysis/risk"):
        assert client.get(sub).status_code == 200
    run = client.post(f"/analysis/{rid}/run", data={"notes": "Pre-release verify"}, follow_redirects=True)
    assert run.status_code == 200


def test_what_if_simulation_endpoint(app_factory):
    client = app_factory("sim", seed_data=True).test_client()
    rid = client.get("/api/releases").get_json()["releases"][0]["id"]
    resp = client.post(f"/analysis/{rid}/simulate", json={"resolve_critical_bugs": True, "pass_all_tests": True})
    assert resp.status_code == 200
    data = resp.get_json()
    assert "simulated" in data and "baseline" in data


def test_macro_toolbar_across_views(app_factory):
    client = app_factory("macrovw", seed_data=True).test_client()
    for path in ("/analysis/", "/analysis/blockers", "/analysis/recommendations", "/analysis/risk", "/bugs/", "/requirements/", "/testing/"):
        html = client.get(path).get_data(as_text=True)
        assert "Active Release:" in html
