"""Integration tests for bug, requirement, and test case management routes."""


def test_bug_requirement_and_test_views_and_adds(app_factory):
    client = app_factory("ent", seed_data=True).test_client()
    for path in ("/bugs/", "/requirements/", "/testing/"):
        assert client.get(path).status_code == 200
    assert client.post("/bugs/add", data={"release_id": "1", "bug_code": "BUG-701", "title": "Payment timeout spike", "severity": "high", "status": "open"}, follow_redirects=True).status_code == 200
    assert client.post("/requirements/add", data={"release_id": "1", "req_code": "REQ-701", "title": "Enforce TLS 1.3", "category": "Security"}, follow_redirects=True).status_code == 200


def test_add_test_case_route(app_factory):
    client = app_factory("tcadd", seed_data=True).test_client()
    resp = client.post("/testing/add", data={"release_id": "1", "test_code": "TC-701", "title": "Verify TLS 1.3 handshake", "suite": "security", "status": "passed"}, follow_redirects=True)
    assert resp.status_code == 200
