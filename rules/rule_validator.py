"""Validation for custom and editable release readiness rules."""

from __future__ import annotations

import re
from typing import Any, Dict, Tuple

from utils.constants import RULE_CATEGORIES, RULE_METRICS, RULE_OPERATORS
from utils.helpers import safe_float


def generate_rule_key(name: str) -> str:
    """Create a deterministic slug key from rule name."""
    slug = re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")
    return slug or "custom_rule"


def validate_rule_payload(payload: Dict[str, Any]) -> Tuple[bool, str, Dict[str, Any]]:
    """Validate and normalize rule payload from forms or API requests."""
    name = str(payload.get("name") or "").strip()
    if not name or len(name) > 120:
        return False, "Rule name is required and must be under 120 characters.", {}

    category = str(payload.get("category") or "custom").strip()
    if category not in RULE_CATEGORIES:
        return False, f"Invalid rule category: {category}.", {}

    metric = str(payload.get("metric") or "").strip()
    if metric not in RULE_METRICS:
        return False, f"Unsupported metric '{metric}'.", {}

    operator = str(payload.get("operator") or "").strip()
    if operator not in RULE_OPERATORS:
        return False, f"Unsupported operator '{operator}'.", {}

    raw_threshold = payload.get("threshold_value")
    try:
        threshold_value = float(raw_threshold)
    except (TypeError, ValueError):
        return False, "Threshold value must be a valid number.", {}

    if RULE_METRICS[metric]["unit"] == "%" and not (0.0 <= threshold_value <= 100.0):
        return False, "Percentage thresholds must be between 0 and 100.", {}
    if RULE_METRICS[metric]["unit"] == "count" and threshold_value < 0:
        return False, "Count thresholds cannot be negative.", {}

    weight = safe_float(payload.get("weight"), 10.0)
    if weight <= 0 or weight > 100:
        return False, "Rule weight must be greater than 0 and at most 100.", {}

    release_id_raw = payload.get("release_id")
    release_id = int(release_id_raw) if str(release_id_raw or "").strip().isdigit() else None

    rule_key = str(payload.get("rule_key") or "").strip() or generate_rule_key(name)
    cleaned = {
        "name": name,
        "rule_key": rule_key,
        "category": category,
        "metric": metric,
        "operator": operator,
        "threshold_value": round(threshold_value, 2),
        "weight": round(weight, 2),
        "is_blocker": 1 if payload.get("is_blocker") in (1, True, "1", "true", "on") else 0,
        "is_active": 1 if payload.get("is_active", 1) in (1, True, "1", "true", "on") else 0,
        "description": str(payload.get("description") or "").strip(),
        "release_id": release_id,
    }
    return True, "", cleaned
