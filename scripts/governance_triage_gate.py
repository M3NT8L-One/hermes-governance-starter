#!/usr/bin/env python3
"""Fail-closed JSON wake gate for on-demand governance audit reports."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


def load(path: Path) -> dict[str, Any]:
    if not path.is_file():
        raise FileNotFoundError("governance report is missing")
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise TypeError("governance report must be an object")
    return payload


def count(report: dict[str, Any], severity: str) -> int:
    key = f"{severity}_count"
    if key in report:
        return int(report[key])
    findings = report.get("findings", [])
    if not isinstance(findings, list):
        raise TypeError("report findings must be a list")
    return sum(isinstance(item, dict) and item.get("severity") == severity for item in findings)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report-dir", default="reports/governance")
    parser.add_argument("--memory-report")
    parser.add_argument("--skill-report")
    parser.add_argument("--medium-threshold", type=int, default=1)
    parser.add_argument("--include-absolute-paths", action="store_true")
    args = parser.parse_args(argv)
    try:
        report_dir = Path(args.report_dir).expanduser().resolve()
        memory_path = Path(args.memory_report).expanduser().resolve() if args.memory_report else report_dir / "memory-governance-audit.json"
        skill_path = Path(args.skill_report).expanduser().resolve() if args.skill_report else report_dir / "skill-governance-audit.json"
        reports = [load(memory_path), load(skill_path)]
        high = sum(count(report, "high") for report in reports)
        medium = sum(count(report, "medium") for report in reports)
        advisory = sum(count(report, "advisory") for report in reports)
        findings = high + medium + advisory
        wake = high > 0 or medium >= args.medium_threshold
        display_dir = str(report_dir) if args.include_absolute_paths else "<report-dir>"
        print(
            json.dumps(
                {
                    "wakeAgent": wake,
                    "reason": "governance_attention_needed" if wake else "no_actionable_findings",
                    "high": high,
                    "medium": medium,
                    "advisory": advisory,
                    "total_findings": findings,
                    "report_dir": display_dir,
                },
                sort_keys=True,
            )
        )
        return 0
    except (OSError, ValueError, TypeError, json.JSONDecodeError) as exc:
        print(
            json.dumps(
                {
                    "wakeAgent": True,
                    "reason": "governance_gate_error",
                    "error": exc.__class__.__name__,
                },
                sort_keys=True,
            )
        )
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
