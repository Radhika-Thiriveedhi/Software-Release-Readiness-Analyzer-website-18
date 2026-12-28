"""Integration tests for project and release Flask routes."""


def test_project_create_edit_and_delete_flow(app_factory):
    client = app_factory("prjrt", seed_data=False).test_client()
    assert client.get("/projects/").status_code == 200
    resp = client.post("/projects/create", data={"code": "RG-10", "name": "Checkout Core", "environment": "Production"}, follow_redirects=True)
    assert resp.status_code == 200 and b"Checkout Core" in resp.data
    pid = client.get("/api/projects").get_json()["projects"][0]["id"]
    assert client.post(f"/projects/{pid}/edit", data={"name": "Checkout v2", "environment": "Production"}, follow_redirects=True).status_code == 200
    assert client.post(f"/projects/{pid}/delete", follow_redirects=True).status_code == 200
