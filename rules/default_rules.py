"""Default release readiness gate rules."""

from __future__ import annotations

import sqlite3
from typing import Any, Dict, List

from models import rule_model

DEFAULT_RELEASE_RULES: List[Dict[str, Any]] = [
    {
        "rule_key": "mandatory_requirements_complete",
        "name": "Mandatory Requirements Verified",
        "category": "requirements",
        "metric": "mandatory_req_completion_pct",
        "operator": ">=",
        "threshold_value": 100.0,
        "weight": 20.0,
        "is_blocker": 1,
        "is_active": 1,
        "description": "Every mandatory functional, security, and compliance requirement must be verified.",
    },
    {
        "rule_key": "minimum_test_execution",
        "name": "Minimum Test Execution Completion",
        "category": "testing",
        "metric": "test_execution_pct",
        "operator": ">=",
        "threshold_value": 95.0,
        "weight": 15.0,
        "is_blocker": 0,
        "is_active": 1,
        "description": "At least 95% of non-skipped test cases must be executed prior to deployment.",
    },
    {
        "rule_key": "minimum_test_pass_rate",
        "name": "Minimum Test Pass Rate",
        "category": "testing",
        "metric": "test_pass_pct",
        "operator": ">=",
        "threshold_value": 90.0,
        "weight": 20.0,
        "is_blocker": 1,
        "is_active": 1,
        "description": "At least 90% of active release test cases must pass without failures.",
    },
    {
        "rule_key": "no_open_critical_bugs",
        "name": "Zero Unresolved Critical Bugs",
        "category": "bugs",
        "metric": "open_critical_bugs",
        "operator": "==",
        "threshold_value": 0.0,
        "weight": 20.0,
        "is_blocker": 1,
        "is_active": 1,
        "description": "No open or in-progress critical severity bugs may exist in the release candidate.",
    },
    {
        "rule_key": "high_severity_bug_ceiling",
        "name": "High-Severity Bug Ceiling",
        "category": "bugs",
        "metric": "open_high_bugs",
        "operator": "<=",
        "threshold_value": 2.0,
        "weight": 10.0,
        "is_blocker": 0,
        "is_active": 1,
        "description": "At most 2 unresolved high-severity defects may remain with approved mitigation.",
    },
    {
        "rule_key": "required_documentation_complete",
        "name": "Required Release Documentation Present",
        "category": "documentation",
        "metric": "required_docs_completion_pct",
        "operator": ">=",
        "threshold_value": 100.0,
        "weight": 10.0,
        "is_blocker": 1,
        "is_active": 1,
        "description": "All mandatory release notes, test summaries, security audits, and runbooks must be uploaded or approved.",
    },
    {
        "rule_key": "service_dependencies_ready",
        "name": "Service & Migration Dependencies Ready",
        "category": "dependencies",
        "metric": "dependency_ready_pct",
        "operator": ">=",
        "threshold_value": 100.0,
        "weight": 5.0,
        "is_blocker": 1,
        "is_active": 1,
        "description": "Upstream services, database migrations, and external APIs must be verified ready.",
    },
]


def ensure_default_rules(conn: sqlite3.Connection) -> int:
    """Seed default global rules if no rules exist yet. Returns count inserted."""
    row = conn.execute("SELECT COUNT(*) AS cnt FROM release_rules").fetchone()
    if row and row["cnt"] > 0:
        return 0
    inserted = 0
    for rule in DEFAULT_RELEASE_RULES:
        rule_model.create_rule(conn, **rule)
        inserted += 1
    return inserted
