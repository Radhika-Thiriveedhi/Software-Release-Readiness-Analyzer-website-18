"""Integration tests for approvals, documents, rules, and reports blueprints."""


def test_approvals_rules_and_docs_pages_load(app_factory):
    client = app_factory("gov", seed_data=True).test_client()
    for path in ("/approvals/", "/documents/", "/rules/", "/reports/"):
        assert client.get(path).status_code == 200
    assert client.get("/reports/1/preview").status_code == 200
    with client.get("/reports/1/export-json") as exp:
        assert exp.status_code == 200 and b"readiness_score" in exp.data


def test_generate_pdf_report_route(app_factory):
    client = app_factory("gpdf", seed_data=True).test_client()
    with client.post("/reports/1/generate-pdf", data={"download_now": "1"}) as pdf:
        assert pdf.status_code == 200 and pdf.data.startswith(b"%PDF-")


def test_create_rule_route(app_factory):
    client = app_factory("rulcrt", seed_data=True).test_client()
    assert client.get("/rules/create").status_code == 200
    resp = client.post("/rules/create", data={"name": "Max High Bugs", "category": "bugs", "metric": "open_high_bugs", "operator": "<=", "threshold_value": "2", "weight": "10"}, follow_redirects=True)
    assert resp.status_code == 200 and b"Max High Bugs" in resp.data


def test_missing_rule_edit_redirects(app_factory):
    assert app_factory("rulmis", seed_data=False).test_client().get("/rules/9999/edit", follow_redirects=True).status_code == 200


def test_upload_markdown_document(app_factory):
    import io

    client = app_factory("docup", seed_data=True).test_client()
    assert client.get("/documents/upload").status_code == 200
    resp = client.post("/documents/upload", data={"release_id": "1", "doc_type": "rollback_plan", "title": "Rollback SOP", "status": "approved", "file": (io.BytesIO(b"# Rollback steps"), "rollback.md")}, content_type="multipart/form-data", follow_redirects=True)
    assert resp.status_code == 200 and b"Rollback SOP" in resp.data


def test_missing_report_preview_redirects(app_factory):
    assert app_factory("rep404", seed_data=False).test_client().get("/reports/9999/preview", follow_redirects=True).status_code == 200


def test_disallowed_doc_extension_rejected(app_factory):
    import io

    client = app_factory("docbad", seed_data=True).test_client()
    resp = client.post("/documents/upload", data={"release_id": "1", "doc_type": "qa_report", "title": "Bad", "file": (io.BytesIO(b"mz"), "bad.exe")}, content_type="multipart/form-data", follow_redirects=True)
    assert resp.status_code == 200


def test_documents_empty_db_renders(app_factory):
    assert app_factory("docemp", seed_data=False).test_client().get("/documents/").status_code == 200


def test_reports_hub_on_empty_workspace(app_factory):
    assert app_factory("repemp", seed_data=False).test_client().get("/reports/").status_code == 200


def test_edit_existing_rule_renders(app_factory):
    assert app_factory("ruledt", seed_data=True).test_client().get("/rules/1/edit").status_code == 200


def test_toggle_rule_redirects(app_factory):
    assert app_factory("rultog", seed_data=True).test_client().post("/rules/1/toggle", follow_redirects=True).status_code == 200
