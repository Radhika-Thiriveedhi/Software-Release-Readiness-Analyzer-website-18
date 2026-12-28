PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS projects (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    code TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    description TEXT DEFAULT '',
    owner TEXT NOT NULL DEFAULT 'Engineering Lead',
    repository_url TEXT DEFAULT '',
    environment TEXT NOT NULL DEFAULT 'Production',
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS releases (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id INTEGER NOT NULL,
    version TEXT NOT NULL,
    title TEXT NOT NULL,
    release_type TEXT NOT NULL DEFAULT 'minor',
    target_date TEXT NOT NULL,
    environment TEXT NOT NULL DEFAULT 'Production',
    status TEXT NOT NULL DEFAULT 'planning',
    release_manager TEXT NOT NULL DEFAULT 'Release Manager',
    notes TEXT DEFAULT '',
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE,
    UNIQUE (project_id, version)
);

CREATE TABLE IF NOT EXISTS requirements (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    release_id INTEGER NOT NULL,
    req_code TEXT NOT NULL,
    title TEXT NOT NULL,
    description TEXT DEFAULT '',
    category TEXT NOT NULL DEFAULT 'functional',
    priority TEXT NOT NULL DEFAULT 'high',
    status TEXT NOT NULL DEFAULT 'pending',
    owner TEXT NOT NULL DEFAULT 'Product Team',
    is_mandatory INTEGER NOT NULL DEFAULT 1,
    changed_flag INTEGER NOT NULL DEFAULT 0,
    impact_notes TEXT DEFAULT '',
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (release_id) REFERENCES releases(id) ON DELETE CASCADE,
    UNIQUE (release_id, req_code)
);

CREATE TABLE IF NOT EXISTS test_cases (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    release_id INTEGER NOT NULL,
    requirement_id INTEGER,
    test_code TEXT NOT NULL,
    title TEXT NOT NULL,
    suite TEXT NOT NULL DEFAULT 'regression',
    priority TEXT NOT NULL DEFAULT 'high',
    status TEXT NOT NULL DEFAULT 'pending',
    executed_by TEXT DEFAULT '',
    duration_seconds REAL DEFAULT 0.0,
    last_run_at TEXT DEFAULT '',
    notes TEXT DEFAULT '',
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (release_id) REFERENCES releases(id) ON DELETE CASCADE,
    FOREIGN KEY (requirement_id) REFERENCES requirements(id) ON DELETE SET NULL,
    UNIQUE (release_id, test_code)
);

CREATE TABLE IF NOT EXISTS bugs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    release_id INTEGER NOT NULL,
    requirement_id INTEGER,
    test_case_id INTEGER,
    bug_code TEXT NOT NULL,
    title TEXT NOT NULL,
    description TEXT DEFAULT '',
    severity TEXT NOT NULL DEFAULT 'medium',
    priority TEXT NOT NULL DEFAULT 'p2',
    status TEXT NOT NULL DEFAULT 'open',
    component TEXT NOT NULL DEFAULT 'Core',
    assignee TEXT DEFAULT 'Unassigned',
    reported_by TEXT DEFAULT 'QA Engineer',
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    resolved_at TEXT DEFAULT '',
    FOREIGN KEY (release_id) REFERENCES releases(id) ON DELETE CASCADE,
    FOREIGN KEY (requirement_id) REFERENCES requirements(id) ON DELETE SET NULL,
    FOREIGN KEY (test_case_id) REFERENCES test_cases(id) ON DELETE SET NULL,
    UNIQUE (release_id, bug_code)
);

CREATE TABLE IF NOT EXISTS documents (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    release_id INTEGER NOT NULL,
    doc_type TEXT NOT NULL,
    title TEXT NOT NULL,
    required INTEGER NOT NULL DEFAULT 1,
    status TEXT NOT NULL DEFAULT 'missing',
    file_name TEXT DEFAULT '',
    file_path TEXT DEFAULT '',
    file_size INTEGER DEFAULT 0,
    uploaded_by TEXT DEFAULT '',
    uploaded_at TEXT DEFAULT '',
    notes TEXT DEFAULT '',
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (release_id) REFERENCES releases(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS release_dependencies (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    release_id INTEGER NOT NULL,
    dependency_name TEXT NOT NULL,
    dependency_type TEXT NOT NULL DEFAULT 'service',
    required_version TEXT DEFAULT '',
    status TEXT NOT NULL DEFAULT 'pending',
    owner TEXT DEFAULT 'Platform Team',
    notes TEXT DEFAULT '',
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (release_id) REFERENCES releases(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS release_rules (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    release_id INTEGER,
    rule_key TEXT NOT NULL,
    name TEXT NOT NULL,
    category TEXT NOT NULL DEFAULT 'custom',
    metric TEXT NOT NULL,
    operator TEXT NOT NULL,
    threshold_value REAL NOT NULL,
    weight REAL NOT NULL DEFAULT 10.0,
    is_blocker INTEGER NOT NULL DEFAULT 0,
    is_active INTEGER NOT NULL DEFAULT 1,
    description TEXT DEFAULT '',
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (release_id) REFERENCES releases(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS analysis_results (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    release_id INTEGER NOT NULL,
    readiness_score REAL NOT NULL,
    decision TEXT NOT NULL,
    risk_level TEXT NOT NULL,
    risk_score REAL NOT NULL DEFAULT 0.0,
    blocker_count INTEGER NOT NULL DEFAULT 0,
    rule_pass_count INTEGER NOT NULL DEFAULT 0,
    rule_fail_count INTEGER NOT NULL DEFAULT 0,
    requirements_summary_json TEXT NOT NULL DEFAULT '{}',
    tests_summary_json TEXT NOT NULL DEFAULT '{}',
    bugs_summary_json TEXT NOT NULL DEFAULT '{}',
    docs_summary_json TEXT NOT NULL DEFAULT '{}',
    dependencies_summary_json TEXT NOT NULL DEFAULT '{}',
    rule_results_json TEXT NOT NULL DEFAULT '[]',
    blockers_json TEXT NOT NULL DEFAULT '[]',
    risk_factors_json TEXT NOT NULL DEFAULT '[]',
    recommendations_json TEXT NOT NULL DEFAULT '[]',
    analyzed_by TEXT NOT NULL DEFAULT 'ReleaseGuard Engine',
    analyzed_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (release_id) REFERENCES releases(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS analysis_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    release_id INTEGER NOT NULL,
    analysis_result_id INTEGER,
    readiness_score REAL NOT NULL,
    decision TEXT NOT NULL,
    risk_level TEXT NOT NULL,
    blocker_count INTEGER NOT NULL DEFAULT 0,
    open_critical_bugs INTEGER NOT NULL DEFAULT 0,
    test_pass_rate REAL NOT NULL DEFAULT 0.0,
    requirements_completion_rate REAL NOT NULL DEFAULT 0.0,
    docs_completion_rate REAL NOT NULL DEFAULT 0.0,
    trigger_source TEXT NOT NULL DEFAULT 'manual',
    notes TEXT DEFAULT '',
    recorded_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (release_id) REFERENCES releases(id) ON DELETE CASCADE,
    FOREIGN KEY (analysis_result_id) REFERENCES analysis_results(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS approvals (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    release_id INTEGER NOT NULL,
    analysis_result_id INTEGER,
    reviewer_name TEXT NOT NULL,
    reviewer_role TEXT NOT NULL,
    decision TEXT NOT NULL DEFAULT 'pending',
    comments TEXT DEFAULT '',
    checklist_confirmed INTEGER NOT NULL DEFAULT 0,
    decided_at TEXT DEFAULT '',
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (release_id) REFERENCES releases(id) ON DELETE CASCADE,
    FOREIGN KEY (analysis_result_id) REFERENCES analysis_results(id) ON DELETE SET NULL
);

CREATE INDEX IF NOT EXISTS idx_releases_project ON releases(project_id);
CREATE INDEX IF NOT EXISTS idx_requirements_release ON requirements(release_id);
CREATE INDEX IF NOT EXISTS idx_test_cases_release ON test_cases(release_id);
CREATE INDEX IF NOT EXISTS idx_bugs_release ON bugs(release_id);
CREATE INDEX IF NOT EXISTS idx_documents_release ON documents(release_id);
CREATE INDEX IF NOT EXISTS idx_dependencies_release ON release_dependencies(release_id);
CREATE INDEX IF NOT EXISTS idx_rules_release ON release_rules(release_id);
CREATE INDEX IF NOT EXISTS idx_analysis_release ON analysis_results(release_id);
CREATE INDEX IF NOT EXISTS idx_history_release ON analysis_history(release_id);
CREATE INDEX IF NOT EXISTS idx_approvals_release ON approvals(release_id);
