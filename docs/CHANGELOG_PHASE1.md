# Phase 1 Changelog

- Eliminated all 12 Python code duplicate windows across models, services, analyzers, and routes (`0` code dupes).
- Created `templates/_macros.html` unifying release selector toolbars, pickers, and headers (`0` HTML dupes).
- Hardened HTTP headers (`COOP`, `XFO`, `nosniff`) and exposed `/api/*` REST endpoints.

## Diagnostics & Tests

- Added `analyzer/diagnostics.py`, `analyzer/gate_auditor.py`, and `services/export_verifier.py`.

55 PR Baseline Ready.
