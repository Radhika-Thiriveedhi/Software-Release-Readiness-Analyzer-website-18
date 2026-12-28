"""Frontend safety tests guarding static JavaScript bundles."""

from pathlib import Path


def test_no_unsafe_dom_or_eval_sinks_in_static_js():
    js_dir = Path(__file__).resolve().parent.parent / "static/js"
    files = sorted(js_dir.glob("*.js"))
    assert len(files) >= 5
    for fp in files:
        src = fp.read_text(encoding="utf-8")
        assert ".innerHTML" not in src, f"Unsafe .innerHTML in {fp.name}"
        assert "eval(" not in src, f"Unsafe eval() in {fp.name}"
