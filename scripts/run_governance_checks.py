#!/usr/bin/env python3
"""Run starter memory and skill governance audits."""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path


def run(label: str, cmd: list[object]) -> None:
    print(f"+ {label}")
    subprocess.check_call([str(part) for part in cmd])


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", default=".", help="Hermes-like root to inspect")
    ap.add_argument("--out", default="reports/governance", help="Directory for JSON/Markdown reports")
    ap.add_argument("--card-min-severity", choices=["advisory", "medium", "high"], default="medium")
    ap.add_argument("--seed-cards", action="store_true", help="Draft Kanban cards for qualifying findings. Off by default; use only for durable multi-step work.")
    ap.add_argument("--include-absolute-paths", action="store_true", help="Include absolute paths in reports/wake messages/card drafts. Defaults to redacted for safer sharing.")
    args = ap.parse_args()
    here = Path(__file__).resolve().parent
    out = Path(args.out).expanduser()
    out.mkdir(parents=True, exist_ok=True)
    py = sys.executable
    path_args = ["--include-absolute-paths"] if args.include_absolute_paths else []
    run("memory_governance_audit", [py, here / "memory_governance_audit.py", "--root", args.root, "--out", out, *path_args])
    run("skill_governance_audit", [py, here / "skill_governance_audit.py", "--root", args.root, "--out", out, *path_args])
    if args.seed_cards:
        run(
            "seed_kanban_cards",
            [
                py,
                here / "seed_kanban_cards.py",
                "--report-dir",
                out,
                "--out",
                out / "kanban-card-drafts.jsonl",
                "--min-severity",
                args.card_min_severity,
                *path_args,
            ],
        )
    run("governance_triage_gate", [py, here / "governance_triage_gate.py", "--report-dir", out, *path_args])


if __name__ == "__main__":
    main()
