"""Release gate configuration diagnostics and threshold inventory."""

from __future__ import annotations

from typing import Any


def summarize_gate_configuration(config_obj) -> dict[str, Any]:
    """Return active score thresholds and allowed document/data extensions."""
    return {
        "ready_threshold": float(config_obj.get("READY_SCORE_THRESHOLD", 85.0)),
        "at_risk_threshold": float(config_obj.get("AT_RISK_SCORE_THRESHOLD", 60.0)),
        "doc_extensions": sorted(str(e) for e in config_obj.get("ALLOWED_DOC_EXTENSIONS", [])),
        "max_upload_mb": round(int(config_obj.get("MAX_CONTENT_LENGTH", 0)) / (1024 * 1024), 1),
    }


def summarize_blocker_categories(blockers: list[dict[str, Any]]) -> dict[str, int]:
    """Count blockers per domain category."""
    counts: dict[str, int] = {}
    for blk in blockers or []:
        cat = str(blk.get("category", "other"))
        counts[cat] = counts.get(cat, 0) + 1
    return dict(sorted(counts.items()))
