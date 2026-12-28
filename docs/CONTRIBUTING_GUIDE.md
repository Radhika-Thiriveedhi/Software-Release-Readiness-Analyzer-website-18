# Contribution Guide

1. Open topic branches from `main` for every cohesive change.
2. Run `python scripts/check_quality.py` and `pytest -q` before submitting.

## Clean Code Rules

- Zero 6-line duplicate blocks across code or Jinja templates
- Zero `.innerHTML` or dynamic `eval()` calls in static JS

See [Gate Analytics](GATE_ANALYTICS.md) for blocker pressure weight formulas.
