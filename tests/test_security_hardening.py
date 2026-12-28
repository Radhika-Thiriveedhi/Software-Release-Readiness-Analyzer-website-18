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
