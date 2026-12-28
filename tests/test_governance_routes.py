"""Integration tests for approvals, documents, rules, and reports blueprints."""


def test_approvals_rules_and_docs_pages_load(app_factory):
    client = app_factory("gov", seed_data=True).test_client()
    for path in ("/approvals/", "/documents/", "/rules/", "/reports/"):
        assert client.get(path).status_code == 200
    assert client.get("/reports/1/preview").status_code == 200
    with client.get("/reports/1/export-json") as exp:
        assert exp.status_code == 200 and b"readiness_score" in exp.data
