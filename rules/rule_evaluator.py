"""Safe rule evaluation logic without dynamic eval()."""

from __future__ import annotations

from typing import Any, Callable, Dict

from utils.constants import RULE_METRICS

_COMPARATORS: Dict[str, Callable[[float, float], bool]] = {
    ">=": lambda actual, target: actual >= target,
    "<=": lambda actual, target: actual <= target,
    "==": lambda actual, target: abs(actual - target) < 1e-9,
    "!=": lambda actual, target: abs(actual - target) >= 1e-9,
    ">": lambda actual, target: actual > target,
    "<": lambda actual, target: actual < target,
}


def evaluate_rule(rule: Dict[str, Any], metrics: Dict[str, float]) -> Dict[str, Any]:
    """Evaluate a single release rule against computed release metrics."""
    metric_key = rule["metric"]
    operator = rule["operator"]
    threshold = float(rule["threshold_value"])
    weight = float(rule["weight"])
    is_blocker = bool(rule["is_blocker"])

    actual_value = float(metrics.get(metric_key, 0.0))
    comparator = _COMPARATORS.get(operator)
    if comparator is None:
        raise ValueError(f"Unsupported rule operator: {operator}")

    passed = bool(comparator(actual_value, threshold))
    metric_meta = RULE_METRICS.get(metric_key, {})
    unit = metric_meta.get("unit", "")

    def _fmt(val: float) -> str:
        if unit == "%":
            return f"{val:.1f}%"
        return f"{int(val)}" if float(val).is_integer() else f"{val:.2f}"

    status_label = "PASSED" if passed else ("BLOCKER_FAILED" if is_blocker else "WARNING_FAILED")
    message = (
        f"{rule['name']}: actual {_fmt(actual_value)} {operator} target {_fmt(threshold)}"
        + (" (Passed)" if passed else " (Failed)")
    )

    return {
        "rule_id": rule.get("id"),
        "rule_key": rule.get("rule_key", ""),
        "name": rule["name"],
        "category": rule.get("category", "custom"),
        "metric": metric_key,
        "metric_label": metric_meta.get("label", metric_key),
        "operator": operator,
        "threshold_value": threshold,
        "actual_value": round(actual_value, 2),
        "unit": unit,
        "weight": weight,
        "earned_weight": weight if passed else 0.0,
        "is_blocker": is_blocker,
        "passed": passed,
        "status": status_label,
        "description": rule.get("description", ""),
        "message": message,
    }
