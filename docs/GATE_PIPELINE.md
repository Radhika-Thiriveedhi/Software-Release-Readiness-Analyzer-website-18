# ReleaseGuard Gate Evaluation Pipeline

ReleaseGuard computes normalized domain metrics (`requirements`, `testing`, `bugs`, `documentation`, `dependencies`), evaluates weighted rules (`evaluate_rules`), identifies hard blockers (`detect_blockers`), predicts operational risk, and enforces READY/AT_RISK/BLOCKED deployment gates.

## Blocker Override

Any failing blocker rule (`is_blocker = 1`) or open critical defect/test forces decision `BLOCKED` regardless of weighted percentage score.

## Metric Snapshot

All domain checks feed into `build_metrics_snapshot` before `evaluate_rules` scores every policy.
