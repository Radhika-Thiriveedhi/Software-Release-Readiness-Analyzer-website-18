# Release Gate Scoring Model

`calculate_readiness` aggregates rule weights (`READY >= 85%`, `AT_RISK >= 60%`) while overriding any failing hard blocker to `BLOCKED`.

## Risk Score

`analyze_risk` blends open critical defects, test pass gaps, missing required docs, changed scope, unready dependencies, and schedule proximity into a bounded `0..100` score.
