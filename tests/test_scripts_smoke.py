"""Verification tests wrapping offline static quality and end-to-end smoke runners."""

from scripts.check_quality import collect_quality_report


def test_quality_auditor_zero_issues():
    rep = collect_quality_report()
    assert rep["issues"] == []
    assert rep["code_dupes"] == 0
    assert rep["html_dupes"] == 0


def test_verify_platform_smoke_succeeds():
    from scripts.verify_platform import run_smoke_verification

    out = run_smoke_verification()
    assert out["ok"] is True and out["release_count"] >= 1


def test_ci_workflow_exists():
    from pathlib import Path

    wf = Path(__file__).resolve().parent.parent / ".github/workflows/ci.yml"
    assert wf.is_file() and "pytest -q" in wf.read_text(encoding="utf-8")


def test_quality_report_exact_zero_dict():
    assert collect_quality_report() == {"issues": [], "code_dupes": 0, "html_dupes": 0}


def test_smoke_reports_positive_projects():
    from scripts.verify_platform import run_smoke_verification

    assert run_smoke_verification()["project_count"] >= 1


def test_smoke_checks_analytics_endpoints():
    from scripts.verify_platform import run_smoke_verification

    assert run_smoke_verification().get("analytics_checked") is True
