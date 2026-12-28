"""Unit tests for blocker_detector."""

from __future__ import annotations

from analyzer.blocker_detector import detect_blockers


def test_detects_critical_bugs_missing_docs_failed_tests_and_blocked_deps():
    req_summary = {"blocked_items": [{"id": 1, "req_code": "REQ-9", "title": "Auth contract"}]}
    test_summary = {
        "failed_critical_items": [{"id": 2, "test_code": "TC-9", "title": "OAuth test", "suite": "security", "status": "failed"}],
        "failed_critical_count": 1,
    }
    bug_summary = {
        "open_critical": 1,
        "open_critical_items": [{"id": 3, "bug_code": "BUG-9", "title": "Crash on login", "status": "open", "component": "Auth"}],
    }
    doc_summary = {
        "missing_required_count": 1,
        "missing_required_items": [{"id": 4, "doc_type": "rollback_plan", "title": "Rollback Plan", "status": "missing"}],
    }
    dep_summary = {
        "unready_items": [{"id": 5, "dependency_name": "DB v12", "required_version": "12.1", "status": "blocked", "owner": "DBA"}]
    }
    rule_eval = {"failed_blockers": []}

    blockers = detect_blockers(
        req_summary, test_summary, bug_summary, doc_summary, dep_summary, rule_eval
    )
    categories = {b["category"] for b in blockers}
    assert len(blockers) == 5
    assert {"bugs", "testing", "documentation", "requirements", "dependencies"} == categories


def test_detect_blockers_clean_release_empty():
    blockers = detect_blockers({}, {}, {}, {}, {}, {"failed_blockers": []})
    assert blockers == []


def test_recommendations_clean_empty():
    from analyzer.recommendation_engine import generate_recommendations

    recs = generate_recommendations({}, {}, {}, {}, {}, {})
    assert isinstance(recs, list)
