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


def test_bulk_import_bugs_csv_service(app_factory):
    import io
    from database.db import get_db
    from services import bug_service

    app = app_factory("impbug", seed_data=True)
    with app.app_context():
        csv_bytes = io.BytesIO(b"bug_code,title,severity,priority,status,req_code\nBUG-801,Import test,high,p1,open,REQ-01\n")
        count, errs = bug_service.import_bugs_from_file(get_db(), 1, csv_bytes, "bugs.csv")
        assert count == 1 and errs == []


def test_bulk_import_tests_csv_validation(app_factory):
    import io
    from database.db import get_db
    from services import test_service

    app = app_factory("imptc", seed_data=True)
    with app.app_context():
        csv_bytes = io.BytesIO(b"test_code,title,status\nTC-801,Login check,passed\n,Missing code,failed\n")
        count, errs = test_service.import_tests_from_file(get_db(), 1, csv_bytes, "tests.csv")
        assert count == 1 and len(errs) == 1


def test_add_forms_render_cleanly(app_factory):
    client = app_factory("addf", seed_data=True).test_client()
    for path in ("/bugs/add", "/requirements/add", "/testing/add"):
        assert client.get(path).status_code == 200


def test_testing_summary_route_renders(app_factory):
    client = app_factory("tcsum", seed_data=True).test_client()
    assert client.get("/testing/summary?release_id=1").status_code == 200


def test_bug_detail_or_missing_safe(app_factory):
    client = app_factory("bugdt", seed_data=True).test_client()
    assert client.get("/bugs/1").status_code == 200
    assert client.get("/bugs/9999", follow_redirects=True).status_code == 200


def test_bug_import_missing_cols_raises(app_factory):
    import io, pytest
    from database.db import get_db
    from services import bug_service

    app = app_factory("badcolb", seed_data=True)
    with app.app_context():
        with pytest.raises(ValueError):
            bug_service.import_bugs_from_file(get_db(), 1, io.BytesIO(b"wrong,col\n1,2\n"), "bad.csv")


def test_test_import_missing_cols_raises(app_factory):
    import io, pytest
    from database.db import get_db
    from services import test_service

    app = app_factory("badcolt", seed_data=True)
    with app.app_context():
        with pytest.raises(ValueError):
            test_service.import_tests_from_file(get_db(), 1, io.BytesIO(b"wrong,col\n1,2\n"), "bad.csv")


def test_requirements_page_by_release_id(app_factory):
    assert app_factory("reqrid", seed_data=True).test_client().get("/requirements/?release_id=1").status_code == 200
