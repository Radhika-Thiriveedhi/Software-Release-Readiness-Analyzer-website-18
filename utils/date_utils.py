"""Date parsing and human-friendly schedule helpers."""

from __future__ import annotations

from datetime import date, datetime
from typing import Optional


def parse_date(value: str | None) -> Optional[date]:
    """Parse YYYY-MM-DD or ISO timestamp into a date object."""
    if not value:
        return None
    raw = str(value).strip()
    for fmt in ("%Y-%m-%d", "%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S"):
        try:
            return datetime.strptime(raw[:19], fmt).date()
        except ValueError:
            continue
    return None


def days_until(target_date_str: str | None, reference: Optional[date] = None) -> Optional[int]:
    """Return integer days from reference date (default today) to target_date_str."""
    parsed = parse_date(target_date_str)
    if parsed is None:
        return None
    today = reference or date.today()
    return (parsed - today).days


def format_date(value: str | None) -> str:
    """Format date string as 'Dec 28, 2026'."""
    parsed = parse_date(value)
    if parsed is None:
        return value or "—"
    return parsed.strftime("%b %d, %Y")


def format_timestamp(value: str | None) -> str:
    """Format SQLite timestamp string into readable 'YYYY-MM-DD HH:MM'."""
    if not value:
        return "—"
    raw = str(value).strip()
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d"):
        try:
            dt = datetime.strptime(raw[:19], fmt)
            return dt.strftime("%Y-%m-%d %H:%M") if len(raw) > 10 else dt.strftime("%Y-%m-%d")
        except ValueError:
            continue
    return raw[:16]


def relative_due_label(target_date_str: str | None) -> str:
    """Return humanized countdown label such as 'In 4 days' or '2 days overdue'."""
    delta = days_until(target_date_str)
    if delta is None:
        return "No target date"
    if delta == 0:
        return "Due today"
    if delta == 1:
        return "Tomorrow"
    if delta > 1:
        return f"In {delta} days"
    overdue = abs(delta)
    return "1 day overdue" if overdue == 1 else f"{overdue} days overdue"
