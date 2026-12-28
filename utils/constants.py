"""Domain constants and metadata catalogs for ReleaseGuard."""

from __future__ import annotations

RELEASE_TYPES = ("major", "minor", "patch", "hotfix")
RELEASE_ENVIRONMENTS = ("Production", "Staging", "UAT", "Sandbox")
RELEASE_STATUSES = (
    "planning",
    "in_testing",
    "ready",
    "at_risk",
    "blocked",
    "approved",
    "released",
    "rejected",
)
RELEASE_DECISIONS = ("READY", "AT_RISK", "BLOCKED")

REQUIREMENT_CATEGORIES = (
    "functional",
    "security",
    "performance",
    "compliance",
    "infrastructure",
)
REQUIREMENT_PRIORITIES = ("critical", "high", "medium", "low")
REQUIREMENT_STATUSES = ("pending", "in_progress", "verified", "blocked")

TEST_SUITES = ("unit", "integration", "e2e", "regression", "security", "performance")
TEST_PRIORITIES = ("critical", "high", "medium", "low")
TEST_STATUSES = ("passed", "failed", "pending", "blocked", "skipped")

BUG_SEVERITIES = ("critical", "high", "medium", "low")
BUG_PRIORITIES = ("p0", "p1", "p2", "p3")
BUG_STATUSES = ("open", "in_progress", "resolved", "verified", "wont_fix")
UNRESOLVED_BUG_STATUSES = ("open", "in_progress")

DOC_TYPES = (
    ("release_notes", "Release Notes"),
    ("test_report", "QA Test Summary Report"),
    ("security_audit", "Security & Vulnerability Audit"),
    ("rollback_plan", "Rollback & Recovery Plan"),
    ("deployment_runbook", "Deployment Runbook"),
    ("compliance_signoff", "Compliance Checklist"),
    ("api_changelog", "API & Schema Changelog"),
)
DOC_STATUSES = ("missing", "draft", "uploaded", "approved")

DEPENDENCY_TYPES = ("service", "database_migration", "library", "external_api", "release")
DEPENDENCY_STATUSES = ("ready", "pending", "blocked", "failed")

RULE_CATEGORIES = (
    "requirements",
    "testing",
    "bugs",
    "documentation",
    "dependencies",
    "custom",
)

RULE_OPERATORS = {
    ">=": "At least (>=)",
    "<=": "At most (<=)",
    "==": "Exactly equal (==)",
    "!=": "Not equal (!=)",
    ">": "Greater than (>)",
    "<": "Less than (<)",
}

# Single source of truth for metrics supported by the Rule Engine & Custom Rule Builder
RULE_METRICS = {
    "mandatory_req_completion_pct": {
        "label": "Mandatory Requirements Verified (%)",
        "category": "requirements",
        "unit": "%",
        "description": "Percentage of mandatory release requirements in verified status.",
    },
    "total_req_completion_pct": {
        "label": "All Requirements Verified (%)",
        "category": "requirements",
        "unit": "%",
        "description": "Percentage of all release requirements in verified status.",
    },
    "blocked_requirements_count": {
        "label": "Blocked Requirements Count",
        "category": "requirements",
        "unit": "count",
        "description": "Total number of requirements currently marked blocked.",
    },
    "changed_requirements_count": {
        "label": "Changed Requirements Pending Re-Verification",
        "category": "requirements",
        "unit": "count",
        "description": "Number of requirements modified after planning that need impact review.",
    },
    "test_execution_pct": {
        "label": "Test Execution Completion (%)",
        "category": "testing",
        "unit": "%",
        "description": "Percentage of non-skipped test cases that have been executed (passed/failed/blocked).",
    },
    "test_pass_pct": {
        "label": "Test Pass Rate (%)",
        "category": "testing",
        "unit": "%",
        "description": "Percentage of total active test cases currently passing.",
    },
    "failed_critical_tests": {
        "label": "Failed Critical Test Cases",
        "category": "testing",
        "unit": "count",
        "description": "Number of critical-priority test cases currently failing or blocked.",
    },
    "pending_tests_count": {
        "label": "Pending Test Cases Count",
        "category": "testing",
        "unit": "count",
        "description": "Number of test cases still waiting for execution.",
    },
    "open_critical_bugs": {
        "label": "Unresolved Critical Bugs",
        "category": "bugs",
        "unit": "count",
        "description": "Number of open or in-progress critical severity defects.",
    },
    "open_high_bugs": {
        "label": "Unresolved High-Severity Bugs",
        "category": "bugs",
        "unit": "count",
        "description": "Number of open or in-progress high severity defects.",
    },
    "open_total_bugs": {
        "label": "Total Unresolved Bugs",
        "category": "bugs",
        "unit": "count",
        "description": "Total open or in-progress defects across all severities.",
    },
    "required_docs_completion_pct": {
        "label": "Required Documents Uploaded/Approved (%)",
        "category": "documentation",
        "unit": "%",
        "description": "Percentage of mandatory release artifacts uploaded or approved.",
    },
    "missing_required_docs": {
        "label": "Missing Required Documents",
        "category": "documentation",
        "unit": "count",
        "description": "Number of mandatory release documents still missing or in draft.",
    },
    "dependency_ready_pct": {
        "label": "Dependencies Ready (%)",
        "category": "dependencies",
        "unit": "%",
        "description": "Percentage of release dependencies verified as ready.",
    },
    "blocked_dependencies_count": {
        "label": "Unready/Blocked Dependencies",
        "category": "dependencies",
        "unit": "count",
        "description": "Number of dependencies in pending, blocked, or failed state.",
    },
}

REVIEWER_ROLES = (
    "Release Manager",
    "QA Lead",
    "Security Lead",
    "Engineering Manager",
    "Product Owner",
    "VP Engineering",
)

APPROVAL_DECISIONS = ("pending", "approved", "changes_requested", "rejected")
