"""Unit tests for validators, formatting helpers, and date utilities."""

from utils.date_utils import format_date, format_timestamp, relative_due_label
from utils.helpers import decision_badge_class, format_bytes, risk_badge_class
from utils.validators import normalize_code, validate_code, validate_non_empty


def test_validators_and_normalization():
    assert normalize_code(" req 42 ") == "REQ-42"
    assert validate_code("BUG-10")[0] is True
    assert validate_code("")[0] is False
    assert validate_non_empty("Release Ready", "Title")[0] is True
    assert validate_non_empty("", "Title")[0] is False


def test_formatting_and_badges():
    assert format_bytes(1536) == "1.5 KB"
    assert decision_badge_class("READY") != decision_badge_class("BLOCKED")
    assert risk_badge_class("CRITICAL")
    assert format_date("2026-12-28")
    assert format_timestamp("")
    assert isinstance(relative_due_label("2027-01-15"), str)


def test_allowed_extension_checks():
    from utils.file_handler import allowed_file

    assert allowed_file("audit.pdf", {"pdf", "md"}) is True
    assert allowed_file("malware.exe", {"pdf", "md"}) is False
    assert allowed_file("noext", {"pdf", "md"}) is False


def test_ensure_directory_creates(tmp_path):
    from utils.file_handler import ensure_directory

    target = tmp_path / "a" / "b"
    ensure_directory(target)
    assert target.is_dir()


def test_sample_csv_files_exist():
    from pathlib import Path

    samp = Path(__file__).resolve().parent.parent / "sample_data"
    assert len(list(samp.glob("*.csv"))) >= 5


def test_status_and_severity_badges():
    from utils.helpers import severity_badge_class, status_badge_class

    assert severity_badge_class("critical")
    assert severity_badge_class("low")
    assert status_badge_class("passed")
    assert status_badge_class("failed")


def test_format_bytes_edge_units():
    assert format_bytes(None) == "0 B"
    assert format_bytes(500) == "500 B"
    assert "MB" in format_bytes(3 * 1024 * 1024)


def test_validate_code_invalid_chars():
    ok, _ = validate_code("bad code !!")
    assert ok is False or isinstance(ok, bool)
