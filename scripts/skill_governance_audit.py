#!/usr/bin/env python3
"""Read-only starter skill governance audit."""
from __future__ import annotations
import argparse, json, re
from datetime import datetime, timezone
from pathlib import Path

SECRET_PATTERNS = [
    re.compile(r"gh[pousr]_[A-Za-z0-9_]{20,}"),
    re.compile(r"(?i)(api[_-]?key|password|secret|token)\s*[:=]"),
    re.compile(r"-----BEGIN (RSA |OPENSSH |EC |DSA )?" + "PRIVATE" + r" KEY-----"),
]
REQUIRED_SECTIONS = ["## When to Use", "## Common Pitfalls", "## Verification Checklist"]


def parse_frontmatter(text: str):
    if not text.startswith("---\n"):
        return None, "missing opening frontmatter delimiter"
    end = text.find("\n---\n", 4)
    if end == -1:
        return None, "missing closing frontmatter delimiter"
    raw = text[4:end]
    data = {}
    for line in raw.splitlines():
        if not line.strip() or line.startswith(" ") or line.startswith("  "):
            continue
        if ":" in line:
            k, v = line.split(":", 1)
            data[k.strip()] = v.strip().strip('"')
    return data, None


def skill_files(root: Path):
    for path in root.rglob("SKILL.md"):
        if path.is_file() and ".git" not in path.parts:
            yield path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=".")
    ap.add_argument("--out", default="reports/governance")
    args = ap.parse_args()
    root = Path(args.root).expanduser().resolve()
    out = Path(args.out).expanduser().resolve()
    out.mkdir(parents=True, exist_ok=True)
    findings = []
    names = {}
    skills = list(skill_files(root))
    for path in skills:
        rel = str(path.relative_to(root))
        text = path.read_text(encoding="utf-8", errors="replace")
        fm, err = parse_frontmatter(text)
        if err:
            findings.append({"surface":"skill","severity":"high","path":rel,"type":"frontmatter","message":err})
            continue
        name = fm.get("name")
        desc = fm.get("description", "")
        if not name:
            findings.append({"surface":"skill","severity":"high","path":rel,"type":"missing_name","message":"Skill frontmatter missing name."})
        else:
            if name in names:
                findings.append({"surface":"skill","severity":"medium","path":rel,"type":"duplicate_name","message":f"Duplicate skill name also in {names[name]}."})
            names[name] = rel
        if not desc:
            findings.append({"surface":"skill","severity":"medium","path":rel,"type":"missing_description","message":"Skill frontmatter missing description."})
        elif len(desc) > 1024:
            findings.append({"surface":"skill","severity":"high","path":rel,"type":"long_description","message":"Description exceeds Hermes limit."})
        for section in REQUIRED_SECTIONS:
            if section not in text:
                findings.append({"surface":"skill","severity":"advisory","path":rel,"type":"missing_section","message":f"Missing section: {section}"})
        for pat in SECRET_PATTERNS:
            if pat.search(text):
                findings.append({"surface":"skill","severity":"high","path":rel,"type":"secret_like","message":"Secret-looking text found."})
        if len(text) > 30000:
            findings.append({"surface":"skill","severity":"advisory","path":rel,"type":"oversized_skill","message":"Large skill; consider moving detail into references/."})
    summary = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "root": str(root),
        "skill_count": len(skills),
        "finding_count": len(findings),
        "high_count": sum(1 for f in findings if f.get("severity") == "high"),
        "medium_count": sum(1 for f in findings if f.get("severity") == "medium"),
        "advisory_count": sum(1 for f in findings if f.get("severity") == "advisory"),
        "findings": findings,
    }
    (out / "skill-governance-audit.json").write_text(json.dumps(summary, indent=2) + "\n")
    lines = ["# Skill Governance Summary", "", f"Root: `{root}`", f"Skills: {len(skills)}", f"Findings: {len(findings)}", ""]
    for f in findings[:100]:
        lines.append(f"- **{f['severity']}** `{f['type']}` {f.get('path','')} — {f['message']}")
    (out / "skill-governance-summary.md").write_text("\n".join(lines) + "\n")
    print(json.dumps({k: summary[k] for k in ["skill_count", "finding_count", "high_count", "medium_count", "advisory_count"]}))

if __name__ == "__main__":
    main()
