#!/usr/bin/env python3
"""Wake gate for governance audits.

Prints nothing on clean/advisory-only runs. Prints a short wake summary when
high/medium findings are present. This makes it suitable for quiet cron use.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


def load(path: Path) -> dict[str, Any] | None:
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--report-dir", default="reports/governance")
    ap.add_argument("--medium-threshold", type=int, default=1)
    ap.add_argument("--include-absolute-paths", action="store_true", help="Print absolute report path in wake message. Defaults to redacted for safer sharing.")
    args = ap.parse_args()
    report_dir = Path(args.report_dir).expanduser().resolve()
    reports = [
        load(report_dir / "memory-governance-audit.json"),
        load(report_dir / "skill-governance-audit.json"),
    ]
    reports = [report for report in reports if report]
    if not reports:
        display_dir = str(report_dir) if args.include_absolute_paths else "<report-dir>"
        print(f"WAKE: governance reports missing in {display_dir}")
        return
    high = sum(int(report.get("high_count", 0)) for report in reports)
    medium = sum(int(report.get("medium_count", 0)) for report in reports)
    findings = sum(int(report.get("finding_count", 0)) for report in reports)
    if high > 0 or medium >= args.medium_threshold:
        display_dir = str(report_dir) if args.include_absolute_paths else "<report-dir>"
        print(f"WAKE: governance attention needed: high={high} medium={medium} total_findings={findings} report_dir={display_dir}")


if __name__ == "__main__":
    main()
