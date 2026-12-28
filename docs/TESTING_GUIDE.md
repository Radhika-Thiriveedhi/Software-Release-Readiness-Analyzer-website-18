# Testing & QA Guide

```bash
python scripts/check_quality.py
python scripts/verify_platform.py
pytest -v
```

## Isolated Fixtures

`tests/conftest.py` exposes `app_factory(tmp_path, csrf_enabled=..., seed_data=...)` cleanly.

## Zero-Duplication Guard

`scripts/check_quality.py` fails CI if any 6-line Python/JS/CSS or HTML duplicate block appears.
