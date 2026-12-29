# ReleaseGuard — Software Release Readiness Analyzer

**ReleaseGuard** is a Flask + Python web application built for engineering, QA, security, and release management teams to evaluate whether a software release candidate is genuinely ready for production deployment.

Rather than simply displaying project progress bars, ReleaseGuard evaluates configurable gate rules across requirements, test execution, open defects, required documentation, and upstream dependencies — enforcing hard deployment blockers even when overall completion percentages look high.

---

## Core Capabilities

1. **Executive Dashboard & Telemetry**
   - Portfolio totals for projects, releases, ready / at-risk / blocked status counts, and average readiness score.
   - Chart.js visualizations for readiness distribution, release-by-release scores, and score progression across runs.

2. **Project & Release Version Lifecycle**
   - Manage multi-project software portfolios (`PAY-CORE`, `CLINIC-WEB`, `ATLAS-SYNC`).
   - Track semantic release versions (`1.4.0`, `2.0.0`, `3.1.0`), target dates, environments, release managers, and service/migration dependencies.

3. **Requirements, QA Testing, Defects & Release Documentation**
   - Mandatory vs optional requirement tracking with **Change Impact Analysis** tracing modified requirements to impacted test cases and open bugs.
   - Test case tracking (`passed`, `failed`, `pending`, `blocked`, `skipped`) with suite-level Chart.js breakdowns.
   - Defect tracking by severity (`critical`, `high`, `medium`, `low`) with blocker detection.
   - Release document checklist and real file uploads (`.pdf`, `.md`, `.txt`, `.docx`, `.csv`, `.xlsx`, `.json`).
   - **Pandas Bulk Import**: Upload `.csv` or `.xlsx` files using templates in `sample_data/`.

4. **Configurable Readiness Analyzer & Decision Engine**
   - **Rule Engine & Custom Rule Builder**: Define weighted rules across metrics (`open_critical_bugs == 0`, `test_pass_pct >= 90`, `required_docs_completion_pct >= 100`, etc.), scoped globally or per release, marked as **Hard Blocker** or **Warning**.
   - **Hard Blocker Override**: Any failing blocker rule forces the final decision to `BLOCKED` regardless of weighted score percentage.
   - **Risk Prediction**: Computes a 0–100 risk score and risk level (`LOW`, `MEDIUM`, `HIGH`, `CRITICAL`) from defect density, test gaps, missing docs, changed requirements, dependencies, and schedule proximity.
   - **What-If Simulation**: Interactively simulate resolving critical bugs, passing pending tests, or uploading missing documents without altering database records.
   - **Release Comparison**: Compare two release candidates side-by-side across readiness scores, defect counts, and rule outcomes.

5. **Approval Governance & ReportLab PDF Audits**
   - Multi-role approval workflow (`QA Lead`, `Security Lead`, `Engineering Manager`, `Release Manager`) with automated blocker protection preventing sign-off on `BLOCKED` releases.
   - Printable HTML audit preview, **ReportLab PDF** export saved to `generated_reports/`, and JSON readiness export.

---

## Tech Stack

- **Backend**: Python 3.11, Flask 3.0, Werkzeug
- **Database**: SQLite3 (`database/schema.sql`, `instance/releaseguard.db`)
- **Data Processing**: Pandas, OpenPyXL
- **Reporting**: ReportLab (PDF), JSON
- **Frontend**: HTML5, CSS3, Bootstrap 5, JavaScript, Chart.js (warm paper, charcoal, copper & forest pine design system)
- **Testing**: Pytest

---

## Quick Start

```bash
cd ReleaseGuard
pip install -r requirements.txt
python app.py
```

Open `http://127.0.0.1:5058` in your browser. On first launch, ReleaseGuard initializes `instance/releaseguard.db`, seeds default release rules, and populates realistic enterprise sample projects (including `PayStream Core Gateway v2.0.0` at ~65% Blocked and `v1.4.0` Ready for comparison).

---

## Running Automated Tests

```bash
cd ReleaseGuard
pytest
```

All unit, integration, rule-engine, blocker, simulation, PDF report, and HTTP route tests reside under `tests/`.

## Documentation & REST APIs

- [Architecture Overview](docs/ARCHITECTURE.md) | [Security Posture](docs/SECURITY.md)
- [REST API Reference](docs/API_REFERENCE.md) | [Testing Guide](docs/TESTING_GUIDE.md)
- [Gate Scoring](docs/GATE_SCORING.md) | [Gate Pipeline](docs/GATE_PIPELINE.md)

```bash
python scripts/check_quality.py
python scripts/verify_platform.py
```

## Analytics & Governance APIs

- Gate Pressure & Bottlenecks (`GET /api/analytics/gates`) — [docs/GATE_ANALYTICS.md](docs/GATE_ANALYTICS.md)
- Stakeholder Sign-Off Readiness (`GET /api/analytics/signoffs`) — [docs/SIGNOFF_READINESS.md](docs/SIGNOFF_READINESS.md)
- [Contributors Roster](docs/CONTRIBUTORS.md) & [Contribution Guide](docs/CONTRIBUTING_GUIDE.md)

## Release Baseline

Version `1.0.0` — Offline-verified Software Release Readiness & Gate Governance Analyzer.
