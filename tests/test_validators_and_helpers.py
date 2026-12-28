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
