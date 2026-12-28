"""End-to-end ReleaseGuard workflow test from project creation to API readiness."""


def test_end_to_end_project_release_and_readiness(app_factory):
    client = app_factory("e2eflow", seed_data=False).test_client()
    client.post("/projects/create", data={"code": "E2E-1", "name": "Checkout Engine", "environment": "Production"})
    pid = client.get("/api/projects").get_json()["projects"][0]["id"]
    client.post("/releases/create", data={"project_id": str(pid), "version": "1.0.0", "title": "GA Launch", "target_date": "2027-03-01", "release_type": "minor"})
    rid = client.get("/api/releases").get_json()["releases"][0]["id"]
    assert client.post(f"/analysis/{rid}/run", data={"notes": "Initial gate run"}, follow_redirects=True).status_code == 200
    readiness = client.get(f"/api/releases/{rid}/readiness").get_json()
    assert readiness["ok"] is True and readiness["version"] == "1.0.0"
