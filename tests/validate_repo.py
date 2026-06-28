#!/usr/bin/env python3
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PATH_LEAK_PATTERNS = [
    re.compile(r"/Users/[A-Za-z0-9_.-]+"),
    re.compile(r"/home/[A-Za-z0-9_.-]+"),
    re.compile(r"[A-Za-z]:\\\\Users\\\\[A-Za-z0-9_.-]+"),
    re.compile(r"\.hermes/(profiles|sessions|state|logs)/"),
]
FORBIDDEN = [
    re.compile(r"gh[pousr]_[A-Za-z0-9_]{20,}"),
    re.compile(r"AKIA[0-9A-Z]{16}"),
    re.compile(r"-----BEGIN (RSA |OPENSSH |EC |DSA )?" + "PRIVATE" + r" KEY-----"),
    *PATH_LEAK_PATTERNS,
]
SKIP_DIRS = {".git", "reports", "__pycache__"}
REPORT_FORBIDDEN = PATH_LEAK_PATTERNS


def tracked_files():
    for path in ROOT.rglob("*"):
        if path.is_file() and not any(part in SKIP_DIRS for part in path.relative_to(ROOT).parts):
            yield path


def scan_static_files() -> list[str]:
    errors: list[str] = []
    for path in tracked_files():
        text = path.read_text(encoding="utf-8", errors="ignore")
        rel = path.relative_to(ROOT)
        for pattern in FORBIDDEN:
            if pattern.search(text):
                errors.append(f"sensitive pattern in {rel}: {pattern.pattern}")
    return errors


def scan_generated_reports(report_dir: Path) -> list[str]:
    errors: list[str] = []
    for path in report_dir.rglob("*"):
        if not path.is_file():
            continue
        text = path.read_text(encoding="utf-8", errors="ignore")
        rel = path.relative_to(ROOT)
        for pattern in REPORT_FORBIDDEN:
            if pattern.search(text):
                errors.append(f"unredacted generated report path in {rel}: {pattern.pattern}")
    return errors


def main() -> int:
    errors = scan_static_files()
    report_dir = ROOT / "reports/test"
    subprocess.check_call([
        sys.executable,
        "scripts/run_governance_checks.py",
        "--root",
        "examples/sample-hermes-home",
        "--out",
        "reports/test",
    ], cwd=ROOT)
    errors.extend(scan_generated_reports(report_dir))
    if errors:
        print("\n".join(errors))
        return 1
    print("validation ok")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
