#!/usr/bin/env python3
"""Convert governance audit findings into generic Kanban-card JSONL drafts.

This script does not call a Kanban API. It writes draft cards for review or import.
"""
from __future__ import annotations
import argparse, json
from pathlib import Path


def load_findings(path: Path):
    if not path.exists():
        return []
    data = json.loads(path.read_text())
    return data.get("findings", [])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--report-dir", default="reports/governance")
    ap.add_argument("--out", default="reports/governance/kanban-card-drafts.jsonl")
    args = ap.parse_args()
    report_dir = Path(args.report_dir).expanduser().resolve()
    findings = []
    for name in ["memory-governance-audit.json", "skill-governance-audit.json"]:
        findings.extend(load_findings(report_dir / name))
    cards = []
    for i, f in enumerate(findings, 1):
        if f.get("severity") == "advisory":
            continue
        cards.append({
            "title": f"Governance: {f.get('type')} in {f.get('path')}",
            "risk": "high" if f.get("severity") == "high" else "medium",
            "target_surface": f.get("surface"),
            "source_report_dir": str(report_dir),
            "body": {
                "finding": f,
                "acceptance": [
                    "Confirm finding or mark false positive with reason.",
                    "Apply the smallest scoped fix or write a proposal.",
                    "Rerun targeted governance audit.",
                    "Attach evidence before closing.",
                ],
                "reviewer_required": f.get("severity") in {"high", "medium"},
            },
        })
    out = Path(args.out).expanduser().resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("".join(json.dumps(c) + "\n" for c in cards))
    print(json.dumps({"cards_written": len(cards), "out": str(out)}))

if __name__ == "__main__":
    main()
