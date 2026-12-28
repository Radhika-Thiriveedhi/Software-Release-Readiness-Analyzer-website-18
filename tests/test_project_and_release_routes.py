"""Integration tests for project and release Flask routes."""


def test_project_create_edit_and_delete_flow(app_factory):
    client = app_factory("prjrt", seed_data=False).test_client()
    assert client.get("/projects/").status_code == 200
    resp = client.post("/projects/create", data={"code": "RG-10", "name": "Checkout Core", "environment": "Production"}, follow_redirects=True)
    assert resp.status_code == 200 and b"Checkout Core" in resp.data
    pid = client.get("/api/projects").get_json()["projects"][0]["id"]
    assert client.post(f"/projects/{pid}/edit", data={"name": "Checkout v2", "environment": "Production"}, follow_redirects=True).status_code == 200
    assert client.post(f"/projects/{pid}/delete", follow_redirects=True).status_code == 200


def test_release_views_and_compare(app_factory):
    client = app_factory("relvw", seed_data=True).test_client()
    rid = client.get("/api/releases").get_json()["releases"][0]["id"]
    for path in ("/releases/", f"/releases/{rid}", f"/releases/{rid}/overview", "/releases/compare"):
        assert client.get(path).status_code == 200
    assert client.get("/releases/9999", follow_redirects=True).status_code == 200


def test_project_invalid_code_rejected(app_factory):
    client = app_factory("prjbad", seed_data=False).test_client()
    resp = client.post("/projects/create", data={"code": "", "name": "Valid"}, follow_redirects=True)
    assert resp.status_code == 200 and client.get("/api/projects").get_json()["count"] == 0


def test_edit_missing_project_safe(app_factory):
    resp = app_factory("prjmis", seed_data=False).test_client().post("/projects/9999/edit", data={"name": "Nope"}, follow_redirects=True)
    assert resp.status_code == 200


def test_session_switches_active_release(app_factory):
    client = app_factory("sess", seed_data=True).test_client()
    rids = [r["id"] for r in client.get("/api/releases").get_json()["releases"]]
    assert len(rids) >= 2
    assert client.get(f"/analysis/?release_id={rids[-1]}").status_code == 200


def test_missing_release_overview_redirects(app_factory):
    resp = app_factory("relov404", seed_data=False).test_client().get("/releases/9999/overview", follow_redirects=True)
    assert resp.status_code == 200 and b"not found" in resp.data


def test_release_compare_two_seeded(app_factory):
    client = app_factory("relcmp", seed_data=True).test_client()
    rids = [r["id"] for r in client.get("/api/releases").get_json()["releases"]]
    resp = client.get(f"/releases/compare?base_id={rids[0]}&target_id={rids[1]}")
    assert resp.status_code == 200


def test_create_release_route_post(app_factory):
    client = app_factory("relcrt", seed_data=True).test_client()
    assert client.get("/releases/create").status_code == 200
    resp = client.post("/releases/create", data={"project_id": "1", "version": "9.0.0", "title": "Major Nine", "target_date": "2027-08-01", "release_type": "major"}, follow_redirects=True)
    assert resp.status_code == 200 and b"9.0.0" in resp.data


def test_delete_missing_project_safe(app_factory):
    resp = app_factory("delmis", seed_data=False).test_client().post("/projects/9999/delete", follow_redirects=True)
    assert resp.status_code == 200 and b"not found" in resp.data
