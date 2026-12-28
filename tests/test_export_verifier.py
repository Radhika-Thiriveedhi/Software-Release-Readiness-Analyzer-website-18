"""Tests verifying generated PDF and JSON release audit artifacts."""

from database.db import get_db
from services import report_service
from services.export_verifier import verify_export_artifact


def test_generated_pdf_passes_export_verifier(app_factory, tmp_path):
    app = app_factory("expver", seed_data=True)
    with app.app_context():
        pdf_path = report_service.generate_pdf_report(get_db(), 1, tmp_path / "pdfs")
        res = verify_export_artifact(pdf_path)
        assert res["exists"] is True and res["valid"] is True and res["size_bytes"] > 250


def test_missing_artifact_fails_gracefully(tmp_path):
    res = verify_export_artifact(tmp_path / "missing.pdf")
    assert res["exists"] is False and res["valid"] is False


def test_report_context_missing_release_raises(app_factory):
    import pytest

    app = app_factory("repcx", seed_data=False)
    with app.app_context():
        with pytest.raises(ValueError):
            report_service.build_report_context(get_db(), 9999)


def test_exported_json_passes_verifier(app_factory, tmp_path):
    client = app_factory("jsonver", seed_data=True).test_client()
    p = tmp_path / "release_audit.json"
    with client.get("/reports/1/export-json") as resp:
        p.write_bytes(resp.data)
    res = verify_export_artifact(p)
    assert res["exists"] is True and res["valid"] is True


def test_list_generated_reports_sorted(app_factory, tmp_path):
    app = app_factory("rlst", seed_data=True)
    with app.app_context():
        out_dir = tmp_path / "rlist"
        report_service.generate_pdf_report(get_db(), 1, out_dir)
        listed = report_service.list_generated_reports(out_dir)
        assert len(listed) == 1 and listed[0]["filename"].endswith(".pdf")


def test_pdf_generation_second_release(app_factory, tmp_path):
    app = app_factory("pdf2", seed_data=True)
    with app.app_context():
        pdf = report_service.generate_pdf_report(get_db(), 2, tmp_path / "pdf2")
        assert verify_export_artifact(pdf)["valid"] is True
