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
