#!/usr/bin/env python3
"""Run starter memory and skill governance audits."""
from __future__ import annotations
import argparse, subprocess, sys
from pathlib import Path


def run(cmd):
    print("+", " ".join(str(c) for c in cmd))
    subprocess.check_call([str(c) for c in cmd])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=".")
    ap.add_argument("--out", default="reports/governance")
    args = ap.parse_args()
    here = Path(__file__).resolve().parent
    out = Path(args.out).expanduser().resolve()
    out.mkdir(parents=True, exist_ok=True)
    py = sys.executable
    run([py, here / "memory_governance_audit.py", "--root", args.root, "--out", out])
    run([py, here / "skill_governance_audit.py", "--root", args.root, "--out", out])
    run([py, here / "seed_kanban_cards.py", "--report-dir", out, "--out", out / "kanban-card-drafts.jsonl"])
    run([py, here / "governance_triage_gate.py", "--report-dir", out])

if __name__ == "__main__":
    main()
