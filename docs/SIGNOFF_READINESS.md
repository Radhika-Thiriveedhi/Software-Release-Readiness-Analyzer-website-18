# Stakeholder Sign-Off & Governance Analytics

`analyzer/signoff_readiness.py` tracks reviewer quorum (`required_signoffs=2`), rejection overrides, pending reviewers, and combined promotion status.

## Governance Badges

- `Approved for Release`: `decision == READY` and quorum satisfied.
- `Awaiting Sign-Off`: technically ready/at-risk awaiting pending reviewers.
- `Blocked`: technical gate `BLOCKED` or stakeholder rejection present.

## Verification Coverage

Covered by unit, API integration, and security header checks in `tests/test_signoff_readiness.py`.
