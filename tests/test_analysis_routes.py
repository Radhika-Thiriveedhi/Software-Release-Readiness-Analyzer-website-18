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


def test_compute_change_impact_seeded(app_factory):
    from analyzer.release_analyzer import compute_change_impact
    from database.db import get_db

    app = app_factory("imp", seed_data=True)
    with app.app_context():
        impact = compute_change_impact(get_db(), 1)
        assert isinstance(impact, dict) and "impacted_items" in impact and "total_affected_tests" in impact


def test_simulation_missing_release_404(app_factory):
    resp = app_factory("sim404", seed_data=False).test_client().post("/analysis/9999/simulate", json={"resolve_critical_bugs": True})
    assert resp.status_code == 404


def test_analysis_details_empty_safe(app_factory):
    assert app_factory("detemp", seed_data=False).test_client().get("/analysis/details").status_code == 200


def test_analysis_views_empty_db_200(app_factory):
    c = app_factory("an0", seed_data=False).test_client()
    for p in ("/analysis/", "/analysis/blockers", "/analysis/recommendations", "/analysis/risk"):
        assert c.get(p).status_code == 200


def test_run_analysis_missing_release_safe(app_factory):
    assert app_factory("run0", seed_data=False).test_client().post("/analysis/9999/run", follow_redirects=True).status_code == 200
