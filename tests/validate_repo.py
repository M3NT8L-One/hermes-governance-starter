#!/usr/bin/env python3
from __future__ import annotations
import re, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FORBIDDEN = [
    re.compile(r"gh[pousr]_[A-Za-z0-9_]{20,}"),
    re.compile(r"AKIA[0-9A-Z]{16}"),
    re.compile(r"-----BEGIN (RSA |OPENSSH |EC |DSA )?" + "PRIVATE" + r" KEY-----"),
]
PRIVATE_TERMS = []


def tracked_files():
    skip = {".git", "reports", "__pycache__"}
    for p in ROOT.rglob("*"):
        if p.is_file() and not any(part in skip for part in p.relative_to(ROOT).parts):
            yield p


def main():
    errors = []
    for path in tracked_files():
        text = path.read_text(encoding="utf-8", errors="ignore")
        rel = path.relative_to(ROOT)
        for pat in FORBIDDEN:
            if pat.search(text):
                errors.append(f"secret-like pattern in {rel}")
        for term in PRIVATE_TERMS:
            if term in text:
                errors.append(f"private/context-specific term {term!r} in {rel}")
    # Exercise demo audits.
    subprocess.check_call([sys.executable, str(ROOT / "scripts/run_governance_checks.py"), "--root", str(ROOT / "examples/sample-hermes-home"), "--out", str(ROOT / "reports/test")])
    if errors:
        print("\n".join(errors))
        return 1
    print("validation ok")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
