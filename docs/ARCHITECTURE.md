# ReleaseGuard Architecture

ReleaseGuard separates rule evaluation (`rules/`, `analyzer/`), SQLite repositories (`models/`, `database/`), domain workflows (`services/`), and Flask HTML/REST blueprints (`routes/`, `templates/`).

## Database Schema

Tables (`projects`, `releases`, `requirements`, `test_cases`, `bugs`, `documents`, `dependencies`, `release_rules`, `approvals`, `analysis_results`, `analysis_history`) live in `database/schema.sql`.
