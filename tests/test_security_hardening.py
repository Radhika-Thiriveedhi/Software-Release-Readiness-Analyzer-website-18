"""Security tests covering headers, CSRF enforcement, redirect safety, and CSV escaping."""

import pytest

from utils.security import (
    audit_runtime_config,
    is_safe_path,
    is_safe_redirect_url,
    sanitize_csv_cell,
)


@pytest.mark.parametrize(
    ("target", "expected"),
    [
        ("/dashboard/", True),
        ("/releases/1", True),
        ("//evil.example/phish", False),
        ("https://external.example/hijack", False),
        ("/\\bad", False),
        ("", False),
    ],
)
def test_is_safe_redirect_url(target, expected):
    assert is_safe_redirect_url(target) is expected


def test_runtime_config_audit_and_path_containment(app_factory, tmp_path):
    app = app_factory("sec", csrf_enabled=True, seed_data=False)
    rep = audit_runtime_config(app.config)
    assert rep["csrf_enabled"] is True and rep["httponly_cookie"] is True and rep["weak_secret_warning"] is True
    assert is_safe_path(tmp_path, tmp_path / "subdir" / "file.pdf") is True
    assert is_safe_path(tmp_path, tmp_path.parent / "outside.pdf") is False


def test_coop_header_and_csrf_403(app_factory):
    client = app_factory("csrf", csrf_enabled=True, seed_data=False).test_client()
    resp = client.get("/")
    assert resp.status_code == 200
    assert resp.headers.get("Cross-Origin-Opener-Policy") == "same-origin"
    assert resp.headers.get("X-Content-Type-Options") == "nosniff"
    blocked = client.post("/projects/create", data={"code": "P-1", "name": "Blocked"})
    assert blocked.status_code == 403


def test_csv_formula_escaping_and_strong_secret():
    for bad in ("=SUM(A1:A2)", "+1+1", "-2+3", "@cmd"):
        assert sanitize_csv_cell(bad).startswith("'")
    assert sanitize_csv_cell("REQ-01") == "REQ-01"
    assert audit_runtime_config({"SECRET_KEY": "r" * 32, "WTF_CSRF_ENABLED": True, "SESSION_COOKIE_HTTPONLY": True, "MAX_CONTENT_LENGTH": 16777216})["weak_secret_warning"] is False


def test_404_error_template_renders(app_factory):
    assert app_factory("e404", seed_data=False).test_client().get("/nonexistent-rg-route").status_code == 404


def test_cookie_defaults(app_factory):
    cfg = app_factory("ck", seed_data=False).config
    assert cfg["SESSION_COOKIE_HTTPONLY"] is True and cfg["SESSION_COOKIE_SAMESITE"] == "Lax"


def test_missing_sample_returns_404(app_factory):
    assert app_factory("smp404", seed_data=False).test_client().get("/sample-data/nonexistent.csv").status_code == 404


def test_security_headers_on_404(app_factory):
    resp = app_factory("h404", seed_data=False).test_client().get("/no-such-page")
    assert resp.status_code == 404
    assert resp.headers.get("X-Content-Type-Options") == "nosniff"
    assert resp.headers.get("Cross-Origin-Opener-Policy") == "same-origin"


def test_redirect_rejects_protocol_relative():
    assert is_safe_redirect_url("//attacker.example/login") is False
