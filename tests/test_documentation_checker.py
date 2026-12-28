"""Unit tests for documentation_checker."""

from __future__ import annotations

from analyzer.documentation_checker import check_documentation


def test_missing_and_present_required_documents():
    docs = [
        {"id": 1, "doc_type": "release_notes", "title": "Release Notes", "required": 1, "status": "approved"},
        {"id": 2, "doc_type": "test_report", "title": "Test Report", "required": 1, "status": "uploaded"},
        {"id": 3, "doc_type": "security_audit", "title": "Security Audit", "required": 1, "status": "missing"},
        {"id": 4, "doc_type": "rollback_plan", "title": "Rollback Plan", "required": 1, "status": "draft"},
        {"id": 5, "doc_type": "api_changelog", "title": "API Changelog", "required": 0, "status": "missing"},
    ]
    res = check_documentation(docs)
    assert res["required_total"] == 4
    assert res["present_required_count"] == 2
    assert res["missing_required_count"] == 2
    assert res["required_completion_rate"] == 50.0
    assert res["all_required_present"] is False


def test_doc_checker_missing_flagged():
    from analyzer.documentation_checker import check_documentation

    out = check_documentation([{"id": 1, "is_required": 1, "status": "missing", "doc_type": "qa_report"}])
    assert out["missing_required_count"] == 1


def test_doc_checker_approved_clean():
    from analyzer.documentation_checker import check_documentation

    out = check_documentation([{"id": 1, "is_required": 1, "status": "approved", "doc_type": "qa_report"}])
    assert out["missing_required_count"] == 0
