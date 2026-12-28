"""Verification tests wrapping offline static quality and end-to-end smoke runners."""

from scripts.check_quality import collect_quality_report


def test_quality_auditor_zero_issues():
    rep = collect_quality_report()
    assert rep["issues"] == []
    assert rep["code_dupes"] == 0
    assert rep["html_dupes"] == 0
