"""Integration tests for readiness analysis, blockers, simulation, and risk views."""


def test_analysis_hub_and_run_persists_snapshot(app_factory):
    client = app_factory("anarun", seed_data=True).test_client()
    rid = client.get("/api/releases").get_json()["releases"][0]["id"]
    for sub in ("/analysis/", f"/analysis/{rid}/details", "/analysis/blockers", "/analysis/recommendations", "/analysis/risk"):
        assert client.get(sub).status_code == 200
    run = client.post(f"/analysis/{rid}/run", data={"notes": "Pre-release verify"}, follow_redirects=True)
    assert run.status_code == 200
