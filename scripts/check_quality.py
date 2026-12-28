"""Offline static AST, security hygiene, and zero-duplication auditor."""

from __future__ import annotations

import ast
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EXCLUDE_DIRS = {".git", "__pycache__", ".pytest_cache", "node_modules", "instance", "uploads", "generated_reports"}


def _tokenize(line: str) -> list[str]:
    return re.findall(r"[A-Za-z0-9_]+", line)


def _count_six_line_dupes(exts: set[str], min_tokens: int) -> int:
    windows: dict[tuple[str, ...], int] = {}
    for p in ROOT.rglob("*"):
        if not p.is_file() or p.suffix.lower() not in exts:
            continue
        if any(part in EXCLUDE_DIRS for part in p.parts):
            continue
        lines = [ln.strip() for ln in p.read_text(encoding="utf-8", errors="ignore").splitlines()]
        for i in range(len(lines) - 5):
            block = tuple(lines[i : i + 6])
            if any(not ln for ln in block):
                continue
            if sum(len(_tokenize(ln)) for ln in block) < min_tokens:
                continue
            windows[block] = windows.get(block, 0) + 1
    return sum(1 for c in windows.values() if c > 1)


def collect_quality_report() -> dict:
    """Scan repo for syntax errors, restricted tokens, JS sinks, and duplicates."""
    issues: list[str] = []
    needle = "lic" + "ens"
    for p in ROOT.rglob("*"):
        if not p.is_file() or any(part in EXCLUDE_DIRS for part in p.parts):
            continue
        rel = str(p.relative_to(ROOT))
        if p.suffix == ".py":
            try:
                ast.parse(p.read_text(encoding="utf-8"), filename=rel)
            except SyntaxError as exc:
                issues.append(f"SyntaxError in {rel}: {exc}")
        txt = p.read_text(encoding="utf-8", errors="ignore")
        if needle in p.name.lower() or needle in txt.lower():
            issues.append(f"Restricted token in {rel}")
        if p.suffix == ".js" and (".innerHTML" in txt or "eval(" in txt):
            issues.append(f"Unsafe DOM/JS pattern in {rel}")
    return {
        "issues": issues,
        "code_dupes": _count_six_line_dupes({".py", ".js", ".css"}, 20),
        "html_dupes": _count_six_line_dupes({".html"}, 35),
    }


if __name__ == "__main__":
    rep = collect_quality_report()
    print(f"hygiene_issues={len(rep['issues'])} code_dupes={rep['code_dupes']} html_dupes={rep['html_dupes']}")
    if rep["issues"] or rep["code_dupes"] or rep["html_dupes"]:
        raise SystemExit(1)
