"""ReportLab PDF and JSON/CSV export generation for ReleaseGuard."""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from analyzer.release_analyzer import analyze_release
from models import approval_model, bug_model, document_model, release_model
from utils.file_handler import ensure_directory
from utils.helpers import format_bytes

# Zero-blue ReleaseGuard PDF palette (warm charcoal, paper, copper, pine, amber, crimson)
PDF_CHARCOAL = colors.HexColor("#1c1a17")
PDF_INK = colors.HexColor("#2b2723")
PDF_MUTED = colors.HexColor("#6b645a")
PDF_PAPER = colors.HexColor("#f6f4ef")
PDF_BORDER = colors.HexColor("#d6d0c4")
PDF_COPPER = colors.HexColor("#b94a24")
PDF_PINE = colors.HexColor("#2f5d43")
PDF_AMBER = colors.HexColor("#a66314")
PDF_CRIMSON = colors.HexColor("#9e2b2b")


def _decision_color(decision: str) -> colors.Color:
    val = (decision or "").upper()
    if val == "READY":
        return PDF_PINE
    if val == "AT_RISK":
        return PDF_AMBER
    return PDF_CRIMSON


def build_report_context(conn: sqlite3.Connection, release_id: int) -> Dict[str, Any]:
    """Gather complete release + latest analysis + bugs + docs + approvals for preview/PDF."""
    release = release_model.get_release_by_id(conn, release_id)
    if not release:
        raise ValueError(f"Release {release_id} not found.")

    analysis = release_model.get_latest_analysis_result(conn, release_id)
    if analysis is None:
        analysis = analyze_release(
            conn, release_id, save_result=True, analyzed_by="Report Generator", trigger_source="manual"
        )

    bugs = bug_model.list_bugs(conn, release_id)
    documents = document_model.list_documents(conn, release_id)
    approvals = approval_model.list_approvals(conn, release_id)
    history = release_model.list_analysis_history(conn, release_id=release_id, limit=10)

    return {
        "release": release,
        "analysis": analysis,
        "bugs": bugs,
        "documents": documents,
        "approvals": approvals,
        "history": history,
    }


def generate_pdf_report(
    conn: sqlite3.Connection,
    release_id: int,
    output_dir: str | Path,
) -> Path:
    """Create a formatted ReportLab PDF release readiness audit report and return its Path."""
    ctx = build_report_context(conn, release_id)
    rel = ctx["release"]
    ana = ctx["analysis"]

    dest = ensure_directory(output_dir)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    safe_code = "".join(c if c.isalnum() or c in "-_" else "_" for c in rel["project_code"])
    safe_ver = "".join(c if c.isalnum() or c in "._-" else "_" for c in rel["version"])
    pdf_path = dest / f"ReleaseGuard_{safe_code}_{safe_ver}_{stamp}.pdf"

    doc = SimpleDocTemplate(
        str(pdf_path),
        pagesize=A4,
        leftMargin=16 * mm,
        rightMargin=16 * mm,
        topMargin=16 * mm,
        bottomMargin=16 * mm,
        title=f"ReleaseGuard Readiness Report - {rel['project_name']} {rel['version']}",
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "RGTitle",
        parent=styles["Heading1"],
        fontSize=18,
        leading=22,
        textColor=PDF_CHARCOAL,
        spaceAfter=4,
    )
    subtitle_style = ParagraphStyle(
        "RGSubtitle",
        parent=styles["Normal"],
        fontSize=9.5,
        leading=13,
        textColor=PDF_MUTED,
        spaceAfter=12,
    )
    section_style = ParagraphStyle(
        "RGSection",
        parent=styles["Heading2"],
        fontSize=12,
        leading=16,
        textColor=PDF_COPPER,
        spaceBefore=12,
        spaceAfter=6,
    )
    body_style = ParagraphStyle(
        "RGBody",
        parent=styles["Normal"],
        fontSize=9,
        leading=13,
        textColor=PDF_INK,
    )

    story: List[Any] = []
    story.append(
        Paragraph(
            f"ReleaseGuard Readiness Audit — {rel['project_name']} ({rel['version']})",
            title_style,
        )
    )
    story.append(
        Paragraph(
            f"Release Title: {rel['title']}  |  Target Date: {rel['target_date']}  |  "
            f"Environment: {rel['environment']}  |  Manager: {rel['release_manager']}",
            subtitle_style,
        )
    )

    # Executive Summary Banner Table
    decision_color = _decision_color(ana["decision"])
    exec_data = [
        ["READINESS SCORE", "FINAL DECISION", "RISK LEVEL", "ACTIVE BLOCKERS"],
        [
            f"{ana['readiness_score']}%",
            ana["decision"],
            f"{ana['risk_level']} ({ana['risk_score']}/100)",
            str(ana["blocker_count"]),
        ],
    ]
    exec_table = Table(exec_data, colWidths=[43 * mm, 45 * mm, 47 * mm, 43 * mm])
    exec_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), PDF_CHARCOAL),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, 0), 8),
                ("BACKGROUND", (0, 1), (-1, 1), PDF_PAPER),
                ("TEXTCOLOR", (0, 1), (0, 1), PDF_INK),
                ("TEXTCOLOR", (1, 1), (1, 1), decision_color),
                ("TEXTCOLOR", (2, 1), (-1, 1), PDF_INK),
                ("FONTNAME", (0, 1), (-1, 1), "Helvetica-Bold"),
                ("FONTSIZE", (0, 1), (-1, 1), 12),
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("TOPPADDING", (0, 0), (-1, -1), 7),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
                ("BOX", (0, 0), (-1, -1), 0.75, PDF_BORDER),
                ("INNERGRID", (0, 0), (-1, -1), 0.5, PDF_BORDER),
            ]
        )
    )
    story.append(exec_table)
    story.append(Spacer(1, 8))

    # Domain Breakdown
    req_s = ana["requirements_summary"]
    tst_s = ana["tests_summary"]
    bug_s = ana["bugs_summary"]
    doc_s = ana["docs_summary"]
    dep_s = ana["dependencies_summary"]

    story.append(Paragraph("1. Domain Readiness Breakdown", section_style))
    domain_rows = [
        ["Domain", "Coverage / Count", "Health Summary"],
        [
            "Requirements",
            f"{req_s.get('mandatory_verified', 0)}/{req_s.get('mandatory_total', 0)} mandatory ({req_s.get('mandatory_completion_rate', 0)}%)",
            "All mandatory verified" if req_s.get("all_mandatory_passed") else "Incomplete or blocked requirements",
        ],
        [
            "Test Execution",
            f"{tst_s.get('passed', 0)}/{tst_s.get('active_total', 0)} passed ({tst_s.get('pass_rate', 0)}%)",
            f"Execution rate: {tst_s.get('execution_rate', 0)}% ({tst_s.get('failed_count', 0)} failed, {tst_s.get('pending_count', 0)} pending)",
        ],
        [
            "Defects & Bugs",
            f"{bug_s.get('open_critical', 0)} critical, {bug_s.get('open_high', 0)} high open",
            f"{bug_s.get('open_total', 0)} total unresolved defects",
        ],
        [
            "Documentation",
            f"{doc_s.get('present_required_count', 0)}/{doc_s.get('required_total', 0)} required ({doc_s.get('required_completion_rate', 0)}%)",
            f"{doc_s.get('missing_required_count', 0)} required document(s) missing",
        ],
        [
            "Dependencies",
            f"{dep_s.get('ready_count', 0)}/{dep_s.get('total', 0)} ready ({dep_s.get('ready_rate', 100)}%)",
            "All dependencies ready" if dep_s.get("all_ready") else f"{dep_s.get('unready_count', 0)} unready dependencies",
        ],
    ]
    dom_table = Table(domain_rows, colWidths=[38 * mm, 65 * mm, 75 * mm])
    dom_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), PDF_PAPER),
                ("TEXTCOLOR", (0, 0), (-1, 0), PDF_CHARCOAL),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                ("BOX", (0, 0), (-1, -1), 0.6, PDF_BORDER),
                ("INNERGRID", (0, 0), (-1, -1), 0.4, PDF_BORDER),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    story.append(dom_table)

    # Rule Gate Evaluation
    story.append(Paragraph("2. Configurable Gate Rule Evaluation", section_style))
    rule_rows = [["Rule Name", "Actual", "Target", "Weight", "Status"]]
    for r in ana["rule_results"]:
        unit = r.get("unit", "")
        act = f"{r['actual_value']}{unit}"
        tgt = f"{r['operator']} {r['threshold_value']}{unit}"
        st_txt = "PASS" if r["passed"] else ("BLOCKER FAIL" if r["is_blocker"] else "WARN FAIL")
        rule_rows.append([Paragraph(r["name"], body_style), act, tgt, f"{r['weight']}%", st_txt])
    rule_table = Table(rule_rows, colWidths=[70 * mm, 26 * mm, 32 * mm, 20 * mm, 30 * mm])
    rule_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), PDF_CHARCOAL),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
                ("BOX", (0, 0), (-1, -1), 0.6, PDF_BORDER),
                ("INNERGRID", (0, 0), (-1, -1), 0.4, PDF_BORDER),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    story.append(rule_table)

    # Blockers & Recommendations
    story.append(Paragraph("3. Active Blockers & Recommended Actions", section_style))
    if ana["blockers"]:
        for blk in ana["blockers"]:
            story.append(
                Paragraph(
                    f"<b>[{blk['severity'].upper()}] {blk['title']}</b> — {blk['detail']}",
                    body_style,
                )
            )
    else:
        story.append(Paragraph("No hard blockers detected.", body_style))

    story.append(Spacer(1, 5))
    for rec in ana["recommendations"]:
        story.append(
            Paragraph(
                f"<b>[{rec['priority']}]</b> {rec['action']} <i>(Owner: {rec['owner']})</i>",
                body_style,
            )
        )

    # Approvals
    story.append(Paragraph("4. Approval Sign-Off Trail", section_style))
    if ctx["approvals"]:
        app_rows = [["Reviewer", "Role", "Decision", "Decided At", "Comments"]]
        for ap in ctx["approvals"]:
            app_rows.append(
                [
                    ap["reviewer_name"],
                    ap["reviewer_role"],
                    ap["decision"].upper(),
                    ap.get("decided_at") or "Pending",
                    Paragraph(ap.get("comments") or "—", body_style),
                ]
            )
        app_table = Table(app_rows, colWidths=[34 * mm, 34 * mm, 26 * mm, 30 * mm, 54 * mm])
        app_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), PDF_PAPER),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, -1), 8),
                    ("BOX", (0, 0), (-1, -1), 0.6, PDF_BORDER),
                    ("INNERGRID", (0, 0), (-1, -1), 0.4, PDF_BORDER),
                    ("TOPPADDING", (0, 0), (-1, -1), 4),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ]
            )
        )
        story.append(app_table)
    else:
        story.append(Paragraph("No stakeholder approvals logged yet.", body_style))

    story.append(Spacer(1, 10))
    story.append(
        Paragraph(
            f"Generated by ReleaseGuard Governance Engine on {datetime.now().strftime('%Y-%m-%d %H:%M')}.",
            subtitle_style,
        )
    )

    doc.build(story)
    return pdf_path


def export_json_report(conn: sqlite3.Connection, release_id: int) -> str:
    """Serialize release readiness report as formatted JSON string."""
    ctx = build_report_context(conn, release_id)
    payload = {
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "project": {
            "code": ctx["release"]["project_code"],
            "name": ctx["release"]["project_name"],
        },
        "release": {
            "version": ctx["release"]["version"],
            "title": ctx["release"]["title"],
            "target_date": ctx["release"]["target_date"],
            "environment": ctx["release"]["environment"],
            "status": ctx["release"]["status"],
        },
        "analysis": ctx["analysis"],
        "approvals": ctx["approvals"],
    }
    return json.dumps(payload, indent=2)


def list_generated_reports(reports_dir: str | Path) -> List[Dict[str, Any]]:
    """List saved PDF reports in generated_reports/ sorted newest first."""
    folder = ensure_directory(reports_dir)
    files: List[Dict[str, Any]] = []
    for item in sorted(folder.glob("*.pdf"), key=lambda p: p.stat().st_mtime, reverse=True):
        stat = item.stat()
        files.append(
            {
                "filename": item.name,
                "size_display": format_bytes(stat.st_size),
                "modified_at": datetime.fromtimestamp(stat.st_mtime).strftime("%Y-%m-%d %H:%M"),
            }
        )
    return files
