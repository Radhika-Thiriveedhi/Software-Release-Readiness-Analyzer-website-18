"""Integrity verifier for exported ReleaseGuard PDF and JSON audit artifacts."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def verify_export_artifact(file_path: str | Path) -> dict[str, Any]:
    """Verify artifact exists on disk with valid PDF signature or JSON structure."""
    p = Path(file_path)
    if not p.is_file():
        return {"exists": False, "valid": False, "format": p.suffix.lstrip(".").lower(), "size_bytes": 0}
    raw = p.read_bytes()
    ext = p.suffix.lstrip(".").lower()
    valid = False
    if ext == "pdf":
        valid = raw.startswith(b"%PDF-") and len(raw) > 250
    elif ext == "json":
        obj = json.loads(raw.decode("utf-8"))
        analysis_obj = obj.get("analysis") if isinstance(obj, dict) else None
        valid = isinstance(obj, dict) and (
            ("decision" in obj and "readiness_score" in obj)
            or (isinstance(analysis_obj, dict) and "decision" in analysis_obj and "readiness_score" in analysis_obj)
        )
    return {"exists": True, "valid": valid, "format": ext, "size_bytes": len(raw)}
