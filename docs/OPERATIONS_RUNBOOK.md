# Operations Runbook

Runtime data is stored locally in `instance/releaseguard.db`, uploaded documents in `uploads/`, and exported PDFs in `generated_reports/`.

## Verification Check

Run `python scripts/verify_platform.py` or `GET /api/health` after maintenance windows.
