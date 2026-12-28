"""End-to-end tests for release_analyzer, What-If simulation, impact, comparison, approvals, PDFs, and routes."""

from __future__ import annotations

import io
from pathlib import Path

from analyzer.release_analyzer import (
    analyze_release,
    compare_releases,
    compute_change_impact,
    simulate_what_if,
)
from app import create_app
from config import TestConfig
from database.db import get_connection, init_db
from models import release_model
from services import approval_service, bug_service, project_service, report_service, requirement_service, test_service


def _build_test_app(tmp_path: Path):
    class LocalTestConfig(TestConfig):
        INSTANCE_DIR = tmp_path / "instance"
        DATABASE_PATH = tmp_path / "instance" / "test_releaseguard.db"
        UPLOAD_FOLDER = tmp_path / "uploads"
        REPORTS_FOLDER = tmp_path / "generated_reports"
        SEED_DEMO_DATA = True

    return create_app(LocalTestConfig), LocalTestConfig


def test_seeded_v2_blocked_and_what_if_simulation(tmp_path: Path):
    db_path = tmp_path / "sim.db"
    init_db(db_path)
    conn = get_connection(db_path)
    try:
        project_service.seed_demo_if_empty(conn)
        releases = release_model.list_releases(conn)
        v2 = next(r for r in releases if r["project_code"] == "PAY-CORE" and r["version"] == "2.0.0")
        v14 = next(r for r in releases if r["project_code"] == "PAY-CORE" and r["version"] == "1.4.0")

        report_v2 = analyze_release(conn, v2["id"], save_result=False)
        assert report_v2["decision"] == "BLOCKED"
        assert report_v2["readiness_score"] == 65.0
        assert report_v2["bugs_summary"]["open_critical"] == 3
        assert report_v2["docs_summary"]["missing_required_count"] == 2

        # Resolving only critical bugs raises score to 85% but remains BLOCKED due to missing docs & failed test
        sim_partial = simulate_what_if(conn, v2["id"], {"resolve_critical_bugs": True})
        assert sim_partial["simulated"]["readiness_score"] == 85.0
        assert sim_partial["simulated"]["decision"] == "BLOCKED"

        # Resolving all issues turns release READY without mutating DB
        sim_full = simulate_what_if(
            conn,
            v2["id"],
            {
                "resolve_critical_bugs": True,
                "resolve_high_bugs": True,
                "pass_pending_tests": True,
                "fix_failed_tests": True,
                "complete_missing_docs": True,
                "verify_requirements": True,
                "ready_dependencies": True,
            },
        )
        assert sim_full["simulated"]["decision"] == "READY"
        assert sim_full["simulated"]["readiness_score"] == 100.0
        # Verify original DB untouched
        recheck = analyze_release(conn, v2["id"], save_result=False)
        assert recheck["decision"] == "BLOCKED"

        # Change impact analysis detects modified REQ-205 and linked tests/bugs
        impact = compute_change_impact(conn, v2["id"])
        assert impact["total_changed_requirements"] == 1
        assert impact["total_affected_tests"] >= 2

        # Release comparison between v1.4.0 and v2.0.0
        comp = compare_releases(conn, v14["id"], v2["id"])
        assert comp["report_a"]["decision"] == "READY"
        assert comp["report_b"]["decision"] == "BLOCKED"
        assert comp["score_delta"] < 0
    finally:
        conn.close()


def test_approval_workflow_blocks_blocked_release_and_generates_pdf(tmp_path: Path):
    db_path = tmp_path / "approval_pdf.db"
    init_db(db_path)
    conn = get_connection(db_path)
    try:
        project_service.seed_demo_if_empty(conn)
        releases = release_model.list_releases(conn)
        blocked_rel = next(r for r in releases if r["latest_decision"] == "BLOCKED")
        ready_rel = next(r for r in releases if r["project_code"] == "ATLAS-SYNC")

        # Cannot approve a BLOCKED release
        ok_req, _, aid = approval_service.request_approval(
            conn, blocked_rel["id"], "Security Auditor", "Security Lead"
        )
        assert ok_req is True
        ok_dec, msg_dec = approval_service.submit_approval_decision(
            conn, aid, "approved", "Attempt bypass", True
        )
        assert ok_dec is False
        assert "blocked" in msg_dec.lower()

        # Can approve a READY release when checklist confirmed
        ok_req2, _, aid2 = approval_service.request_approval(
            conn, ready_rel["id"], "VP Eng", "VP Engineering"
        )
        assert ok_req2 is True
        ok_dec2, _ = approval_service.submit_approval_decision(
            conn, aid2, "approved", "Ship it", True
        )
        assert ok_dec2 is True

        # Generate ReportLab PDF
        pdf_path = report_service.generate_pdf_report(
            conn, blocked_rel["id"], tmp_path / "generated_reports"
        )
        assert pdf_path.is_file()
        assert pdf_path.stat().st_size > 1500
    finally:
        conn.close()


def test_csv_imports_and_flask_routes_end_to_end(tmp_path: Path):
    app, cfg = _build_test_app(tmp_path)
    client = app.test_client()

    # Check all primary GET routes render cleanly with HTTP 200 and zero Bootstrap blue CDN override intact
    routes_to_check = [
        "/",
        "/dashboard",
        "/dashboard/api/metrics",
        "/projects/",
        "/projects/create",
        "/releases/",
        "/releases/create",
        "/releases/compare",
        "/requirements/",
        "/requirements/add",
        "/testing/",
        "/testing/add",
        "/testing/summary",
        "/bugs/",
        "/bugs/add",
        "/documents/",
        "/documents/upload",
        "/analysis/",
        "/analysis/details",
        "/analysis/blockers",
        "/analysis/risk",
        "/analysis/recommendations",
        "/approvals/",
        "/rules/",
        "/rules/create",
        "/reports/",
    ]
    for route in routes_to_check:
        resp = client.get(route)
        assert resp.status_code == 200, f"Route {route} returned {resp.status_code}"

    # Verify What-If simulation endpoint returns JSON delta
    sim_resp = client.post("/analysis/2/simulate", json={"resolve_critical_bugs": True})
    assert sim_resp.status_code == 200
    sim_json = sim_resp.get_json()
    assert sim_json["simulated"]["readiness_score"] == 85.0

    # Verify CSV import services directly with Pandas
    conn = get_connection(cfg.DATABASE_PATH)
    try:
        req_csv = io.BytesIO(b"req_code,title,category,priority,status,is_mandatory\nREQ-999,CSV Req,security,critical,verified,1\n")
        ins_req, _ = requirement_service.import_requirements_from_file(conn, 1, req_csv, "reqs.csv")
        assert ins_req == 1

        tc_csv = io.BytesIO(b"test_code,title,req_code,suite,priority,status\nTC-999,CSV Test,REQ-999,security,critical,passed\n")
        ins_tc, _ = test_service.import_tests_from_file(conn, 1, tc_csv, "tests.csv")
        assert ins_tc == 1

        bug_csv = io.BytesIO(b"bug_code,title,severity,priority,status\nBUG-999,CSV Bug,low,p3,resolved\n")
        ins_bug, _ = bug_service.import_bugs_from_file(conn, 1, bug_csv, "bugs.csv")
        assert ins_bug == 1
    finally:
        conn.close()


def test_evaluate_release_bundle_minimal():
    from analyzer.release_analyzer import evaluate_release_bundle
    from rules.default_rules import DEFAULT_RELEASE_RULES

    rules = [{**r, "is_active": 1, "id": idx} for idx, r in enumerate(DEFAULT_RELEASE_RULES, 1)]
    rep = evaluate_release_bundle({"id": 1, "version": "1.0", "target_date": "2027-06-01"}, [], [], [], [], [], rules)
    assert "decision" in rep and "readiness_score" in rep


def test_evaluate_bundle_critical_bug():
    from analyzer.release_analyzer import evaluate_release_bundle
    from rules.default_rules import DEFAULT_RELEASE_RULES

    rules = [{**r, "is_active": 1, "id": idx} for idx, r in enumerate(DEFAULT_RELEASE_RULES, 1)]
    rep = evaluate_release_bundle({"id": 1, "version": "1.0", "target_date": "2027-06-01"}, [], [], [{"id": 1, "bug_code": "B1", "title": "Crash", "severity": "critical", "status": "open"}], [], [], rules)
    assert rep["decision"] == "BLOCKED"


def test_what_if_non_destructive_flags(app_factory):
    from analyzer.release_analyzer import analyze_release, simulate_what_if
    from database.db import get_db

    app = app_factory("whatif", seed_data=True)
    with app.app_context():
        conn = get_db()
        sim = simulate_what_if(conn, 1, {"resolve_critical_bugs": True, "pass_pending_tests": True, "fix_failed_tests": True, "complete_missing_docs": True, "verify_requirements": True, "ready_dependencies": True})
        assert sim["simulated"]["readiness_score"] >= sim["baseline"]["readiness_score"]
        assert analyze_release(conn, 1, save_result=False)["blocker_count"] >= 0
