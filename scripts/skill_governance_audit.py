#!/usr/bin/env python3
"""Read-only starter skill governance audit."""
from __future__ import annotations

import argparse
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

SECRET_PATTERNS = [
    re.compile(r"gh[pousr]_[A-Za-z0-9_]{20,}"),
    re.compile(r"(?i)(api[_-]?key|password|secret|token)\s*[:=]"),
    re.compile(r"-----BEGIN (RSA |OPENSSH |EC |DSA )?" + "PRIVATE" + r" KEY-----"),
]
REQUIRED_SECTIONS = ["## When to Use", "## Common Pitfalls", "## Verification Checklist"]
SKIP_DIRS = {".git", "reports", "state", "logs", "sessions", "__pycache__"}
Finding = dict[str, Any]


def should_skip(path: Path) -> bool:
    return any(part in SKIP_DIRS for part in path.parts)


def read_text(path: Path) -> tuple[str | None, str | None]:
    try:
        return path.read_text(encoding="utf-8", errors="replace"), None
    except OSError as exc:
        return None, exc.__class__.__name__


def parse_frontmatter(text: str) -> tuple[dict[str, str] | None, str | None]:
    if not text.startswith("---\n"):
        return None, "missing opening frontmatter delimiter"
    end = text.find("\n---\n", 4)
    if end == -1:
        return None, "missing closing frontmatter delimiter"
    raw = text[4:end]
    data: dict[str, str] = {}
    for line in raw.splitlines():
        if not line.strip() or line.startswith(" "):
            continue
        if ":" in line:
            key, value = line.split(":", 1)
            data[key.strip()] = value.strip().strip('"')
    return data, None


def skill_files(root: Path) -> list[Path]:
    return [p for p in root.rglob("SKILL.md") if p.is_file() and not should_skip(p.relative_to(root))]


def finding(surface: str, severity: str, path: str, kind: str, message: str) -> Finding:
    return {"surface": surface, "severity": severity, "path": path, "type": kind, "message": message}


def audit_skills(root: Path) -> tuple[list[Finding], int]:
    findings: list[Finding] = []
    names: dict[str, str] = {}
    skills = skill_files(root)
    for path in skills:
        rel = str(path.relative_to(root))
        text, read_error = read_text(path)
        if read_error:
            findings.append(finding("skill", "medium", rel, "read_error", f"Could not read file: {read_error}"))
            continue
        if text is None:
            continue
        fm, err = parse_frontmatter(text)
        if err:
            findings.append(finding("skill", "high", rel, "frontmatter", err))
            continue
        if fm is None:
            findings.append(finding("skill", "high", rel, "frontmatter", "frontmatter parser returned no data"))
            continue
        name = fm.get("name")
        desc = fm.get("description", "")
        if not name:
            findings.append(finding("skill", "high", rel, "missing_name", "Skill frontmatter missing name."))
        elif name in names:
            findings.append(finding("skill", "medium", rel, "duplicate_name", f"Duplicate skill name also in {names[name]}."))
        else:
            names[name] = rel
        if not desc:
            findings.append(finding("skill", "medium", rel, "missing_description", "Skill frontmatter missing description."))
        elif len(desc) > 1024:
            findings.append(finding("skill", "high", rel, "long_description", "Description exceeds Hermes limit."))
        for section in REQUIRED_SECTIONS:
            if section not in text:
                findings.append(finding("skill", "advisory", rel, "missing_section", f"Missing section: {section}"))
        if any(pat.search(text) for pat in SECRET_PATTERNS):
            findings.append(finding("skill", "high", rel, "secret_like", "Secret-looking text found."))
        if len(text) > 30_000:
            findings.append(finding("skill", "advisory", rel, "oversized_skill", "Large skill; consider moving detail into references/."))
    return findings, len(skills)


def write_reports(out: Path, root: Path, findings: list[Finding], skill_count: int, include_absolute_paths: bool = False) -> dict[str, Any]:
    root_display = str(root) if include_absolute_paths else "<audit-root>"
    summary = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "root": root_display,
        "root_path_redacted": not include_absolute_paths,
        "skill_count": skill_count,
        "finding_count": len(findings),
        "high_count": sum(1 for f in findings if f.get("severity") == "high"),
        "medium_count": sum(1 for f in findings if f.get("severity") == "medium"),
        "advisory_count": sum(1 for f in findings if f.get("severity") == "advisory"),
        "findings": findings,
    }
    (out / "skill-governance-audit.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    lines = ["# Skill Governance Summary", "", f"Root: `{root_display}`", f"Skills: {skill_count}", f"Findings: {len(findings)}", ""]
    for item in findings[:100]:
        lines.append(f"- **{item['severity']}** `{item['type']}` {item.get('path', '')} — {item['message']}")
    (out / "skill-governance-summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return summary


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", default=".", help="Hermes-like root to inspect")
    ap.add_argument("--out", default="reports/governance", help="Directory for JSON/Markdown reports")
    ap.add_argument("--include-absolute-paths", action="store_true", help="Write absolute root paths into reports. Defaults to redacted for safer sharing.")
    args = ap.parse_args()
    root = Path(args.root).expanduser().resolve()
    if not root.exists() or not root.is_dir():
        ap.error("--root must be an existing directory")
    out = Path(args.out).expanduser().resolve()
    out.mkdir(parents=True, exist_ok=True)
    findings, skill_count = audit_skills(root)
    summary = write_reports(out, root, findings, skill_count, args.include_absolute_paths)
    print(json.dumps({k: summary[k] for k in ["skill_count", "finding_count", "high_count", "medium_count", "advisory_count"]}))


if __name__ == "__main__":
    main()
