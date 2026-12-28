# Release Gate & Bottleneck Analytics

`analyzer/gate_analytics.py` weights blockers (`critical=30`, `high=15`, `medium=6`, `low=2`) into a `0..100` deployment pressure index and ranks domain deficits.

## Portfolio Rollup

`summarize_portfolio_gate_analytics` reports average pressure index and count of blocker-free releases.

## Day 1 Milestone

All unit, integration, and security header checks in `tests/test_gate_analytics.py` pass.
