#!/usr/bin/env python3
"""Wake gate for governance audits.

Prints nothing on clean/advisory-only runs. Prints a short wake summary when
high/medium findings are present. This makes it suitable for quiet cron use.
"""
from __future__ import annotations
import argparse, json
from pathlib import Path


def load(path: Path):
    if not path.exists():
        return None
    return json.loads(path.read_text())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--report-dir", default="reports/governance")
    ap.add_argument("--medium-threshold", type=int, default=1)
    args = ap.parse_args()
    report_dir = Path(args.report_dir).expanduser().resolve()
    reports = [
        load(report_dir / "memory-governance-audit.json"),
        load(report_dir / "skill-governance-audit.json"),
    ]
    reports = [r for r in reports if r]
    if not reports:
        print(f"WAKE: governance reports missing in {report_dir}")
        return
    high = sum(r.get("high_count", 0) for r in reports)
    medium = sum(r.get("medium_count", 0) for r in reports)
    findings = sum(r.get("finding_count", 0) for r in reports)
    if high or medium >= args.medium_threshold:
        print(f"WAKE: governance attention needed: high={high} medium={medium} total_findings={findings} report_dir={report_dir}")

if __name__ == "__main__":
    main()
