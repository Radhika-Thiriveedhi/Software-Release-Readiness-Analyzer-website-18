"""Input validation helpers for ReleaseGuard."""

from __future__ import annotations

import re
from datetime import datetime
from typing import Iterable, Tuple

CODE_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{1,31}$")
VERSION_PATTERN = re.compile(r"^v?[0-9]+(\.[0-9]+){1,3}(-[A-Za-z0-9.-]+)?$")


def validate_non_empty(value: str | None, field_name: str, max_len: int = 240) -> Tuple[bool, str]:
    """Validate that a text field is present and within max_len."""
    cleaned = (value or "").strip()
    if not cleaned:
        return False, f"{field_name} is required."
    if len(cleaned) > max_len:
        return False, f"{field_name} must be at most {max_len} characters."
    return True, cleaned


def normalize_code(value: str | None) -> str:
    """Normalize project/entity codes cleanly."""
    return re.sub(r"\s+", "-", (value or "").strip().upper())


def validate_code(value: str | None, field_name: str = "Code") -> Tuple[bool, str]:
    """Validate an identifier code such as PAY-CORE or REL-101."""
    cleaned = normalize_code(value)
    if not CODE_PATTERN.match(cleaned):
        return (
            False,
            f"{field_name} must be 2–32 characters using letters, numbers, '.', '-', or '_'.",
        )
    return True, cleaned


def validate_version_str(value: str | None) -> Tuple[bool, str]:
    """Validate semantic/release version strings such as 1.0, 2.0.0, or v2.1-rc1."""
    cleaned = (value or "").strip()
    if not VERSION_PATTERN.match(cleaned):
        return False, "Version must look like 1.0, 2.0.0, or v2.1-rc1."
    return True, cleaned


def validate_date_str(value: str | None, field_name: str = "Target date") -> Tuple[bool, str]:
    """Validate ISO date YYYY-MM-DD."""
    cleaned = (value or "").strip()
    try:
        parsed = datetime.strptime(cleaned, "%Y-%m-%d")
        return True, parsed.strftime("%Y-%m-%d")
    except ValueError:
        return False, f"{field_name} must use YYYY-MM-DD format."


def validate_choice(value: str | None, allowed: Iterable[str], field_name: str) -> Tuple[bool, str]:
    """Validate that value belongs to an allowed set."""
    cleaned = (value or "").strip()
    allowed_list = list(allowed)
    if cleaned not in allowed_list:
        return False, f"Invalid {field_name}. Allowed: {', '.join(allowed_list)}."
    return True, cleaned
