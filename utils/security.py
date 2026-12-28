"""Security helpers for CSRF protection, path containment, and HTTP headers."""

from __future__ import annotations

import secrets
from pathlib import Path

from flask import Response, session


def generate_csrf_token() -> str:
    """Get or create a per-session CSRF token."""
    token = session.get("_rg_csrf_token")
    if not token:
        token = secrets.token_urlsafe(32)
        session["_rg_csrf_token"] = token
    return token


def validate_csrf_token(submitted_token: str | None) -> bool:
    """Verify submitted CSRF token using constant-time comparison."""
    expected = session.get("_rg_csrf_token")
    if not expected or not submitted_token:
        return False
    return secrets.compare_digest(str(expected), str(submitted_token))


def is_safe_path(base_dir: str | Path, candidate: str | Path) -> bool:
    """Ensure candidate resolves inside base_dir to prevent path traversal."""
    try:
        base_resolved = Path(base_dir).resolve()
        candidate_resolved = Path(candidate).resolve()
        candidate_resolved.relative_to(base_resolved)
        return True
    except (ValueError, OSError):
        return False


def apply_security_headers(response: Response) -> Response:
    """Attach standard web hardening headers without breaking Chart.js/Bootstrap CDNs."""
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
    response.headers.setdefault("Cross-Origin-Opener-Policy", "same-origin")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    return response

from typing import Any
from urllib.parse import urlparse


def is_safe_redirect_url(target: str) -> bool:
    """Validate that a redirect destination stays strictly on local origin."""
    cleaned = (target or "").strip()
    if not cleaned or cleaned.startswith("//") or "\\" in cleaned:
        return False
    parsed = urlparse(cleaned)
    return not parsed.scheme and not parsed.netloc and cleaned.startswith("/")


def sanitize_csv_cell(value: Any) -> str:
    """Escape leading spreadsheet formula characters to mitigate formula injection."""
    if value is None:
        return ""
    text = str(value)
    if text and text[0] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + text
    return text


def audit_runtime_config(config_obj) -> dict[str, Any]:
    """Summarize Flask runtime security flags without revealing secret strings."""
    secret = str(config_obj.get("SECRET_KEY", ""))
    weak = len(secret) < 20 or "dev-session" in secret or "test-secret" in secret
    return {
        "csrf_enabled": bool(config_obj.get("WTF_CSRF_ENABLED", False)),
        "httponly_cookie": bool(config_obj.get("SESSION_COOKIE_HTTPONLY", False)),
        "samesite": str(config_obj.get("SESSION_COOKIE_SAMESITE", "")),
        "testing": bool(config_obj.get("TESTING", False)),
        "max_content_mb": round(int(config_obj.get("MAX_CONTENT_LENGTH", 0)) / (1024 * 1024), 2),
        "weak_secret_warning": weak,
    }
