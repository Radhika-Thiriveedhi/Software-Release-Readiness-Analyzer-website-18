# Release Gate Scoring Model

`calculate_readiness` aggregates rule weights (`READY >= 85%`, `AT_RISK >= 60%`) while overriding any failing hard blocker to `BLOCKED`.
