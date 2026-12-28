"""Business logic for projects, project CSV imports, and realistic demo seeding."""

from __future__ import annotations

import sqlite3
from typing import Any, Dict, List, Optional, Tuple

from analyzer.release_analyzer import analyze_release
from models import (
    approval_model,
    bug_model,
    document_model,
    project_model,
    release_model,
    requirement_model,
    test_model,
)
from rules.default_rules import ensure_default_rules
from utils.constants import RELEASE_ENVIRONMENTS
from utils.file_handler import read_tabular_file
from utils.validators import normalize_code, validate_code, validate_non_empty


def create_project(
    conn: sqlite3.Connection,
    code: str,
    name: str,
    description: str = "",
    owner: str = "Engineering Lead",
    repository_url: str = "",
    environment: str = "Production",
) -> Tuple[bool, str, Optional[int]]:
    """Validate and create a software project."""
    ok_code, code_or_err = validate_code(code, "Project code")
    if not ok_code:
        return False, code_or_err, None

    ok_name, name_or_err = validate_non_empty(name, "Project name", max_len=120)
    if not ok_name:
        return False, name_or_err, None

    if project_model.get_project_by_code(conn, code_or_err):
        return False, f"Project code '{code_or_err}' already exists.", None

    env = environment if environment in RELEASE_ENVIRONMENTS else "Production"
    owner_clean = (owner or "").strip() or "Engineering Lead"
    pid = project_model.create_project(
        conn,
        code=code_or_err,
        name=name_or_err,
        description=(description or "").strip(),
        owner=owner_clean,
        repository_url=(repository_url or "").strip(),
        environment=env,
    )
    return True, f"Project '{name_or_err}' created.", pid


def list_projects(conn: sqlite3.Connection) -> List[Dict[str, Any]]:
    """Return projects enriched with release rollups."""
    return project_model.list_projects(conn)


def get_project_with_releases(
    conn: sqlite3.Connection, project_id: int
) -> Optional[Dict[str, Any]]:
    """Return project dict alongside its releases and latest scores."""
    project = project_model.get_project_by_id(conn, project_id)
    if not project:
        return None
    releases = release_model.list_releases(conn, project_id=project_id)
    project["releases"] = releases
    return project


def update_project(
    conn: sqlite3.Connection,
    project_id: int,
    name: str,
    description: str,
    owner: str,
    repository_url: str,
    environment: str,
) -> Tuple[bool, str]:
    """Update project metadata."""
    ok_name, name_or_err = validate_non_empty(name, "Project name", max_len=120)
    if not ok_name:
        return False, name_or_err
    env = environment if environment in RELEASE_ENVIRONMENTS else "Production"
    updated = project_model.update_project(
        conn,
        project_id,
        name_or_err,
        (description or "").strip(),
        (owner or "").strip() or "Engineering Lead",
        (repository_url or "").strip(),
        env,
    )
    return (True, "Project updated.") if updated else (False, "Project not found.")


def delete_project(conn: sqlite3.Connection, project_id: int) -> bool:
    """Delete a project."""
    return project_model.delete_project(conn, project_id)


def import_projects_from_file(
    conn: sqlite3.Connection, file_storage, filename: str
) -> Tuple[int, List[str]]:
    """Bulk import projects from CSV/Excel using Pandas."""
    df = read_tabular_file(file_storage, filename)
    required_cols = {"code", "name"}
    if not required_cols.issubset(set(df.columns)):
        raise ValueError("Project import file must contain 'code' and 'name' columns.")

    created = 0
    errors: List[str] = []
    for idx, row in df.iterrows():
        code = normalize_code(str(row.get("code", "")))
        name = str(row.get("name", "")).strip()
        if not code or not name:
            errors.append(f"Row {idx + 2}: missing code or name.")
            continue
        if project_model.get_project_by_code(conn, code):
            continue
        ok, msg, _ = create_project(
            conn,
            code=code,
            name=name,
            description=str(row.get("description", "")),
            owner=str(row.get("owner", "Engineering Lead")),
            repository_url=str(row.get("repository_url", "")),
            environment=str(row.get("environment", "Production")),
        )
        if ok:
            created += 1
        else:
            errors.append(f"Row {idx + 2}: {msg}")
    return created, errors


def seed_demo_if_empty(conn: sqlite3.Connection) -> None:
    """Seed realistic enterprise projects, releases, artifacts, history, and approvals if empty."""
    ensure_default_rules(conn)
    row = conn.execute("SELECT COUNT(*) AS cnt FROM projects").fetchone()
    if row and row["cnt"] > 0:
        return

    # 1. PayStream Core Gateway
    p_pay = project_model.create_project(
        conn,
        code="PAY-CORE",
        name="PayStream Core Gateway",
        description="High-throughput payment clearing, webhook signing, and ledger settlement service.",
        owner="Ananya Deshmukh",
        repository_url="https://git.internal.corp/payments/paystream-core",
        environment="Production",
    )

    # Release v1.4.0 (Released & Ready - great comparison baseline)
    r_pay_14 = release_model.create_release(
        conn,
        project_id=p_pay,
        version="1.4.0",
        title="SEPA Instant & Ledger Reconciliation",
        release_type="minor",
        target_date="2026-12-10",
        environment="Production",
        status="released",
        release_manager="Vikram Nair",
        notes="Production release completed with zero rollback incidents.",
    )
    for code, title, cat in (
        ("REQ-1401", "Idempotent SEPA settlement endpoint", "functional"),
        ("REQ-1402", "TLS 1.3 mutual auth for clearing partners", "security"),
        ("REQ-1403", "99.95% p95 latency under 180ms load", "performance"),
        ("REQ-1404", "PCI-DSS audit log retention hook", "compliance"),
    ):
        req_id = requirement_model.create_requirement(
            conn, r_pay_14, code, title, category=cat, priority="critical", status="verified", owner="Payments Core", is_mandatory=1
        )
        test_model.create_test_case(
            conn, r_pay_14, f"TC-{code.split('-')[1]}A", f"Verify {title}", requirement_id=req_id, suite="integration", priority="critical", status="passed", executed_by="CI Runner", duration_seconds=12.4
        )
        test_model.create_test_case(
            conn, r_pay_14, f"TC-{code.split('-')[1]}B", f"Regression suite for {code}", requirement_id=req_id, suite="regression", priority="high", status="passed", executed_by="Meera Patel", duration_seconds=19.2
        )
    bug_model.create_bug(
        conn, r_pay_14, "BUG-1401", "Rounding drift on JPY settlement decimals", severity="high", priority="p1", status="verified", component="Ledger", assignee="Rohan Kulkarni", resolved_at="2026-12-06 16:40:00"
    )
    for dtype, title in (
        ("release_notes", "Release Notes v1.4.0"),
        ("test_report", "QA Execution & Load Summary v1.4.0"),
        ("security_audit", "Security Penetration Sign-Off v1.4.0"),
        ("rollback_plan", "Rollback & DB Restore Runbook v1.4.0"),
    ):
        document_model.create_document(
            conn, r_pay_14, dtype, title, required=1, status="approved", file_name=f"{dtype}_v1.4.0.pdf", uploaded_by="Vikram Nair", uploaded_at="2026-12-08 11:20:00"
        )
    release_model.add_dependency(conn, r_pay_14, "LedgerDB Schema v22", "database_migration", "v22", "ready", "DBA Guild")
    release_model.add_dependency(conn, r_pay_14, "AuthGateway Token Service", "service", "3.1.2", "ready", "IAM Team")

    # Seed earlier historical run for v1.4.0 before final pass
    conn.execute(
        """
        INSERT INTO analysis_history (
            release_id, readiness_score, decision, risk_level, blocker_count,
            open_critical_bugs, test_pass_rate, requirements_completion_rate,
            docs_completion_rate, trigger_source, notes, recorded_at
        )
        VALUES (?, 76.5, 'AT_RISK', 'MEDIUM', 1, 0, 87.5, 100.0, 75.0, 'manual', 'Pre-freeze QA pass', '2026-12-05 14:15:00')
        """,
        (r_pay_14,),
    )
    conn.commit()
    res_14 = analyze_release(conn, r_pay_14, save_result=True, analyzed_by="Vikram Nair", trigger_source="manual", notes="Final production sign-off check")
    approval_model.create_approval(conn, r_pay_14, "Meera Patel", "QA Lead", "approved", "All regression and load checks green.", 1, res_14.get("id"))
    approval_model.create_approval(conn, r_pay_14, "Vikram Nair", "Release Manager", "approved", "Deployment window verified.", 1, res_14.get("id"))

    # Release v2.0.0 (Blocked at ~65.0% matching illustrative prompt scenario!)
    r_pay_20 = release_model.create_release(
        conn,
        project_id=p_pay,
        version="2.0.0",
        title="Multi-Currency Real-Time Clearing Engine",
        release_type="major",
        target_date="2027-01-04",
        environment="Production",
        status="blocked",
        release_manager="Vikram Nair",
        notes="Major architecture upgrade introducing async settlement workers and v2 webhooks.",
    )
    req20_ids = {}
    for code, title, cat, prio, mand, changed, impact in (
        ("REQ-201", "Multi-currency FX quote lock API", "functional", "critical", 1, 0, ""),
        ("REQ-202", "HMAC-SHA512 webhook signature rotation", "security", "critical", 1, 0, ""),
        ("REQ-203", "Async clearing worker dead-letter replay", "infrastructure", "high", 1, 0, ""),
        ("REQ-204", "SOX transaction ledger immutability audit", "compliance", "critical", 1, 0, ""),
        ("REQ-205", "Dynamic retry backoff header for merchants", "functional", "medium", 0, 1, "Retry-After header format updated from seconds to RFC-9110 HTTP-date."),
        ("REQ-206", "Batch settlement CSV export v2", "functional", "low", 0, 0, ""),
    ):
        req20_ids[code] = requirement_model.create_requirement(
            conn,
            r_pay_20,
            code,
            title,
            category=cat,
            priority=prio,
            status="verified" if mand or code == "REQ-206" else "in_progress",
            owner="Payments Platform",
            is_mandatory=mand,
            changed_flag=changed,
            impact_notes=impact,
        )

    # 12 test cases: 8 passed, 1 failed critical, 3 pending -> execution=75.0%, pass=66.7%
    test_specs = [
        ("TC-201", "FX quote lock atomic commit", req20_ids["REQ-201"], "integration", "critical", "passed", "Meera Patel"),
        ("TC-202", "FX quote expiry rejection", req20_ids["REQ-201"], "unit", "high", "passed", "CI Runner"),
        ("TC-203", "HMAC-SHA512 key rotation handshake", req20_ids["REQ-202"], "security", "critical", "passed", "Arjun Verma"),
        ("TC-204", "Reject tampered webhook signature", req20_ids["REQ-202"], "security", "critical", "passed", "Arjun Verma"),
        ("TC-205", "Dead-letter queue worker replay", req20_ids["REQ-203"], "integration", "high", "passed", "CI Runner"),
        ("TC-206", "SOX immutable audit append test", req20_ids["REQ-204"], "regression", "critical", "passed", "Meera Patel"),
        ("TC-207", "Merchant retry header parsing", req20_ids["REQ-205"], "unit", "medium", "passed", "CI Runner"),
        ("TC-208", "Batch settlement CSV column schema", req20_ids["REQ-206"], "regression", "low", "passed", "Meera Patel"),
        ("TC-209", "Concurrent webhook dual-key grace window", req20_ids["REQ-202"], "e2e", "critical", "failed", "Meera Patel"),
        ("TC-210", "Retry-After HTTP-date header validation", req20_ids["REQ-205"], "e2e", "high", "pending", ""),
        ("TC-211", "Sustained 2500 TPS clearing soak test", req20_ids["REQ-201"], "performance", "critical", "pending", ""),
        ("TC-212", "Failover cutover under DB replica lag", req20_ids["REQ-203"], "e2e", "high", "pending", ""),
    ]
    tc_map = {}
    for code, title, rid, suite, prio, status, tester in test_specs:
        tc_map[code] = test_model.create_test_case(
            conn, r_pay_20, code, title, requirement_id=rid, suite=suite, priority=prio, status=status, executed_by=tester, duration_seconds=15.0 if tester else 0.0
        )

    # 3 unresolved critical bugs, 2 unresolved high bugs, 2 resolved medium
    bug_model.create_bug(
        conn, r_pay_20, "BUG-201", "Webhook dual-key verification rejects active secondary key during rotation",
        description="Race condition in key cache refresh drops valid webhook signatures for 30s.",
        severity="critical", priority="p0", status="open", component="Webhook Signer", assignee="Rohan Kulkarni", reported_by="Meera Patel",
        requirement_id=req20_ids["REQ-202"], test_case_id=tc_map["TC-209"]
    )
    bug_model.create_bug(
        conn, r_pay_20, "BUG-204", "Idempotency key collision allows duplicate FX settlement on gateway timeout",
        description="Retry within 500ms window bypasses unique lock when Redis failover triggers.",
        severity="critical", priority="p0", status="in_progress", component="Clearing Engine", assignee="Ananya Deshmukh", reported_by="QA Automation",
        requirement_id=req20_ids["REQ-201"]
    )
    bug_model.create_bug(
        conn, r_pay_20, "BUG-207", "Vault KMS lease renewal deadlocks settlement consumer threads",
        description="Under load, synchronous KMS renewal blocks Tokio/worker pool.",
        severity="critical", priority="p0", status="open", component="KMS Client", assignee="Unassigned", reported_by="Load Harness",
        requirement_id=req20_ids["REQ-204"]
    )
    bug_model.create_bug(
        conn, r_pay_20, "BUG-211", "DLQ replay skips merchant callback metadata on batch > 500",
        severity="high", priority="p1", status="open", component="Async Worker", assignee="Rohan Kulkarni", reported_by="Meera Patel",
        requirement_id=req20_ids["REQ-203"]
    )
    bug_model.create_bug(
        conn, r_pay_20, "BUG-214", "Retry-After header outputs integer seconds instead of HTTP-date",
        severity="high", priority="p1", status="in_progress", component="API Edge", assignee="Siddharth Rao", reported_by="Meera Patel",
        requirement_id=req20_ids["REQ-205"], test_case_id=tc_map["TC-210"]
    )
    bug_model.create_bug(
        conn, r_pay_20, "BUG-218", "CSV export omits timezone offset in header metadata",
        severity="medium", priority="p2", status="resolved", component="Reporting", assignee="Siddharth Rao", reported_by="Meera Patel",
        requirement_id=req20_ids["REQ-206"], resolved_at="2026-12-24 10:15:00"
    )

    # 4 required docs: 2 present, 2 missing -> 50%
    document_model.create_document(
        conn, r_pay_20, "release_notes", "Release Notes v2.0.0", required=1, status="approved", file_name="release_notes_v2.0.0.md", uploaded_by="Vikram Nair", uploaded_at="2026-12-23 09:30:00"
    )
    document_model.create_document(
        conn, r_pay_20, "api_changelog", "API & Schema Changelog v2.0.0", required=1, status="uploaded", file_name="api_changelog_v2.0.0.pdf", uploaded_by="Ananya Deshmukh", uploaded_at="2026-12-25 14:10:00"
    )
    document_model.create_document(
        conn, r_pay_20, "test_report", "QA Test Summary Report v2.0.0", required=1, status="missing", notes="Awaiting performance soak and E2E pass completion."
    )
    document_model.create_document(
        conn, r_pay_20, "rollback_plan", "Rollback & Recovery Plan v2.0.0", required=1, status="missing", notes="Needs dual-schema downgrade validation."
    )

    # 3 dependencies: 2 ready, 1 pending -> 66.7%
    release_model.add_dependency(conn, r_pay_20, "PostgreSQL 16 Schema v24", "database_migration", "v24", "ready", "DBA Guild")
    release_model.add_dependency(conn, r_pay_20, "AuthGateway Token Service", "service", "3.2.0", "ready", "IAM Team")
    release_model.add_dependency(conn, r_pay_20, "Settlement Webhook Queue", "service", "2.1.0", "pending", "Platform Infra", "Staging cluster rollout in progress.")

    # Historical snapshots before current v2.0.0 run
    for ts, score, dec, risk, blk, crit, pass_r, req_r, doc_r, note in (
        ("2026-12-18 10:00:00", 44.0, "BLOCKED", "CRITICAL", 8, 4, 41.7, 75.0, 25.0, "Initial alpha freeze assessment"),
        ("2026-12-22 15:30:00", 54.5, "BLOCKED", "CRITICAL", 7, 3, 58.3, 100.0, 50.0, "Mandatory requirements verified"),
    ):
        conn.execute(
            """
            INSERT INTO analysis_history (
                release_id, readiness_score, decision, risk_level, blocker_count,
                open_critical_bugs, test_pass_rate, requirements_completion_rate,
                docs_completion_rate, trigger_source, notes, recorded_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'manual', ?, ?)
            """,
            (r_pay_20, score, dec, risk, blk, crit, pass_r, req_r, doc_r, note, ts),
        )
    conn.commit()
    res_20 = analyze_release(conn, r_pay_20, save_result=True, analyzed_by="Vikram Nair", trigger_source="manual", notes="Release candidate RC2 readiness gate")
    approval_model.create_approval(conn, r_pay_20, "Meera Patel", "QA Lead", "changes_requested", "Blocked on BUG-201, BUG-204, BUG-207 and soak test completion.", 0, res_20.get("id"))
    approval_model.create_approval(conn, r_pay_20, "Arjun Verma", "Security Lead", "pending", "Waiting for webhook key rotation fix verification.", 0, res_20.get("id"))

    # 2. ClinicPulse Patient Portal (v3.1.0 - AT_RISK)
    p_clinic = project_model.create_project(
        conn,
        code="CLINIC-WEB",
        name="ClinicPulse Patient Portal",
        description="HIPAA-compliant appointment scheduling, lab results viewer, and telehealth intake portal.",
        owner="Kavya Iyer",
        repository_url="https://git.internal.corp/health/clinicpulse-portal",
        environment="Production",
    )
    r_clinic_31 = release_model.create_release(
        conn,
        project_id=p_clinic,
        version="3.1.0",
        title="Telehealth Intake & Lab PDF Encryption",
        release_type="minor",
        target_date="2027-01-08",
        environment="Staging",
        status="at_risk",
        release_manager="Kavya Iyer",
        notes="Minor clinical release; 3 high-severity UX/audit bugs under review.",
    )
    c_req1 = requirement_model.create_requirement(conn, r_clinic_31, "REQ-3101", "HIPAA encrypted lab PDF download", category="security", priority="critical", status="verified", owner="Security Team", is_mandatory=1)
    c_req2 = requirement_model.create_requirement(conn, r_clinic_31, "REQ-3102", "Pre-visit consent e-signature flow", category="compliance", priority="critical", status="verified", owner="Compliance", is_mandatory=1)
    c_req3 = requirement_model.create_requirement(conn, r_clinic_31, "REQ-3103", "Video intake bandwidth fallback", category="functional", priority="high", status="verified", owner="Web Team", is_mandatory=1, changed_flag=1, impact_notes="Adjusted ICE timeout from 8s to 12s.")
    for idx in range(1, 11):
        test_model.create_test_case(
            conn, r_clinic_31, f"TC-31{idx:02d}", f"ClinicPulse verification case #{idx}",
            requirement_id=c_req1 if idx <= 4 else (c_req2 if idx <= 7 else c_req3),
            suite="security" if idx <= 3 else "regression",
            priority="high",
            status="passed",
            executed_by="QA Automation",
        )
    test_model.create_test_case(conn, r_clinic_31, "TC-3111", "Low-bandwidth WebRTC fallback test", requirement_id=c_req3, suite="e2e", priority="medium", status="pending")
    for b_idx, b_title in enumerate((
        "Consent PDF timestamp displays UTC instead of clinic timezone",
        "Safari mobile audio mute toggle flickers on resume",
        "Screen reader focus skips lab attachment accordion",
    ), start=1):
        bug_model.create_bug(
            conn, r_clinic_31, f"BUG-31{b_idx}", b_title, severity="high", priority="p1", status="open", component="Patient UI", assignee="Dev Squad"
        )
    for dtype, title in (
        ("release_notes", "ClinicPulse Release Notes v3.1.0"),
        ("test_report", "HIPAA QA Verification Report v3.1.0"),
        ("security_audit", "Security Scan & Encryption Sign-Off v3.1.0"),
    ):
        document_model.create_document(conn, r_clinic_31, dtype, title, required=1, status="approved", file_name=f"{dtype}_v3.1.0.pdf", uploaded_by="Kavya Iyer", uploaded_at="2026-12-26 12:00:00")
    release_model.add_dependency(conn, r_clinic_31, "EHR FHIR Connector", "external_api", "2.4", "ready", "Integrations")
    res_31 = analyze_release(conn, r_clinic_31, save_result=True, analyzed_by="Kavya Iyer", trigger_source="manual", notes="Staging sign-off review")
    approval_model.create_approval(conn, r_clinic_31, "Kavya Iyer", "Engineering Manager", "pending", "Reviewing 3 high UX bugs and changed WebRTC timeout.", 0, res_31.get("id"))

    # 3. Atlas Inventory Sync (v1.2.0 - READY & APPROVED)
    p_atlas = project_model.create_project(
        conn,
        code="ATLAS-SYNC",
        name="Atlas Inventory Sync",
        description="Real-time warehouse stock reconciliation bridge for SAP and Shopify fulfillment nodes.",
        owner="Devika Menon",
        repository_url="https://git.internal.corp/supplychain/atlas-sync",
        environment="Production",
    )
    r_atlas_12 = release_model.create_release(
        conn,
        project_id=p_atlas,
        version="1.2.0",
        title="Multi-Warehouse SKU Reservation Delta Sync",
        release_type="minor",
        target_date="2026-12-30",
        environment="Production",
        status="approved",
        release_manager="Devika Menon",
        notes="All QA, security, and runbook gates passed; cleared for production rollout.",
    )
    for code, title in (
        ("REQ-1201", "Idempotent SKU reservation delta webhook"),
        ("REQ-1202", "Dead-stock threshold alert batching"),
        ("REQ-1203", "Zero-downtime index backfill migration"),
    ):
        rid = requirement_model.create_requirement(conn, r_atlas_12, code, title, category="functional", priority="high", status="verified", owner="Supply Chain Core", is_mandatory=1)
        test_model.create_test_case(conn, r_atlas_12, f"TC-{code.split('-')[1]}1", f"Unit verify {title}", requirement_id=rid, suite="unit", priority="high", status="passed", executed_by="CI Runner")
        test_model.create_test_case(conn, r_atlas_12, f"TC-{code.split('-')[1]}2", f"E2E verify {title}", requirement_id=rid, suite="e2e", priority="critical", status="passed", executed_by="Nikhil Joshi")
    for dtype, title in (
        ("release_notes", "Atlas Sync Release Notes v1.2.0"),
        ("test_report", "QA Regression Sign-Off v1.2.0"),
        ("rollback_plan", "Atlas Rollback Runbook v1.2.0"),
    ):
        document_model.create_document(conn, r_atlas_12, dtype, title, required=1, status="approved", file_name=f"{dtype}_v1.2.0.pdf", uploaded_by="Devika Menon", uploaded_at="2026-12-27 10:15:00")
    release_model.add_dependency(conn, r_atlas_12, "Warehouse Redis Cluster", "service", "7.2", "ready", "SRE Team")
    res_atlas = analyze_release(conn, r_atlas_12, save_result=True, analyzed_by="Devika Menon", trigger_source="manual", notes="Production deployment readiness check")
    approval_model.create_approval(conn, r_atlas_12, "Nikhil Joshi", "QA Lead", "approved", "100% test execution and zero open defects.", 1, res_atlas.get("id"))
    approval_model.create_approval(conn, r_atlas_12, "Devika Menon", "Release Manager", "approved", "Runbook and rollback checklist confirmed.", 1, res_atlas.get("id"))
