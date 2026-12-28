# REST API Reference

- `GET /api/health` — Database telemetry and runtime security config audit.
- `GET /api/diagnostics` — Gate score thresholds and portfolio blocked/ready counts.
- `GET /api/projects` — Project rollups.
- `GET /api/releases` — Release candidates filterable by `?environment=`.

## Release Readiness Endpoint

- `GET /api/releases/<id>/readiness` — Live decision (`READY` / `AT_RISK` / `BLOCKED`), readiness score, risk score, and active blockers.
