#!/usr/bin/env python3
"""Read-only starter memory/wiki governance audit."""
from __future__ import annotations
import argparse, json, re
from datetime import datetime, timezone
from pathlib import Path

SECRET_PATTERNS = [
    re.compile(r"AKIA[0-9A-Z]{16}"),
    re.compile(r"gh[pousr]_[A-Za-z0-9_]{20,}"),
    re.compile(r"(?i)(api[_-]?key|password|secret|token)\s*[:=]"),
    re.compile(r"-----BEGIN (RSA |OPENSSH |EC |DSA )?" + "PRIVATE" + r" KEY-----"),
]
STALE_PATTERNS = [
    re.compile(r"\b(today|tonight|currently|right now|temporary|for now)\b", re.I),
    re.compile(r"\b(done|fixed|completed|phase [0-9]+|PR #[0-9]+)\b", re.I),
]


def read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except Exception as exc:
        return f"__READ_ERROR__ {exc}"


def memory_files(root: Path):
    names = {"MEMORY.md", "USER.md", "memory.md", "user.md"}
    for path in root.rglob("*"):
        if path.is_file() and path.name in names and ".git" not in path.parts:
            yield path


def wiki_files(root: Path):
    wiki = root / "wiki"
    if not wiki.exists():
        return []
    return [p for p in wiki.rglob("*.md") if p.is_file()]


def audit_memory(root: Path):
    findings = []
    for path in memory_files(root):
        text = read_text(path)
        rel = str(path.relative_to(root))
        lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
        seen = {}
        for idx, line in enumerate(lines, 1):
            if len(line) > 240:
                findings.append({"surface":"memory","severity":"advisory","path":rel,"line":idx,"type":"long_line","message":"Memory line is long; consider moving detail to docs."})
            norm = re.sub(r"\s+", " ", line.lower())
            if norm in seen:
                findings.append({"surface":"memory","severity":"advisory","path":rel,"line":idx,"type":"duplicate_line","message":f"Duplicate of line {seen[norm]}."})
            else:
                seen[norm] = idx
            for pat in STALE_PATTERNS:
                if pat.search(line):
                    findings.append({"surface":"memory","severity":"advisory","path":rel,"line":idx,"type":"stale_language","message":"Time-sensitive or run-status wording found."})
            for pat in SECRET_PATTERNS:
                if pat.search(line):
                    findings.append({"surface":"memory","severity":"high","path":rel,"line":idx,"type":"secret_like","message":"Secret-looking text found."})
        if len(text) > 12000:
            findings.append({"surface":"memory","severity":"medium","path":rel,"type":"oversized_memory","message":"Memory file is large; compact or demote detail."})
    return findings


def audit_wiki(root: Path):
    findings = []
    wiki = root / "wiki"
    if not wiki.exists():
        findings.append({"surface":"wiki","severity":"advisory","path":"wiki/","type":"missing_wiki","message":"No wiki directory found."})
        return findings
    if not (wiki / "index.md").exists():
        findings.append({"surface":"wiki","severity":"medium","path":"wiki/index.md","type":"missing_index","message":"Wiki index.md is missing."})
    md_files = wiki_files(root)
    existing = {str(p.relative_to(wiki)).removesuffix(".md") for p in md_files}
    existing.update({str(p.relative_to(wiki)) for p in md_files})
    for path in md_files:
        text = read_text(path)
        rel = str(path.relative_to(root))
        for match in re.finditer(r"\[\[([^\]]+)\]\]", text):
            target = match.group(1).split("|")[0].strip().removesuffix(".md")
            if target not in existing:
                findings.append({"surface":"wiki","severity":"advisory","path":rel,"type":"unresolved_wikilink","message":f"Unresolved wikilink: {target}"})
        for pat in SECRET_PATTERNS:
            if pat.search(text):
                findings.append({"surface":"wiki","severity":"high","path":rel,"type":"secret_like","message":"Secret-looking text found."})
        if len(text) > 20000:
            findings.append({"surface":"wiki","severity":"advisory","path":rel,"type":"large_page","message":"Large wiki page; consider splitting."})
    return findings


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=".")
    ap.add_argument("--out", default="reports/governance")
    args = ap.parse_args()
    root = Path(args.root).expanduser().resolve()
    out = Path(args.out).expanduser().resolve()
    out.mkdir(parents=True, exist_ok=True)
    findings = audit_memory(root) + audit_wiki(root)
    summary = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "root": str(root),
        "finding_count": len(findings),
        "high_count": sum(1 for f in findings if f.get("severity") == "high"),
        "medium_count": sum(1 for f in findings if f.get("severity") == "medium"),
        "advisory_count": sum(1 for f in findings if f.get("severity") == "advisory"),
        "findings": findings,
    }
    (out / "memory-governance-audit.json").write_text(json.dumps(summary, indent=2) + "\n")
    lines = ["# Memory Governance Summary", "", f"Root: `{root}`", f"Findings: {len(findings)}", ""]
    for f in findings[:100]:
        loc = f.get("path", "") + ((":" + str(f["line"])) if "line" in f else "")
        lines.append(f"- **{f['severity']}** `{f['type']}` {loc} — {f['message']}")
    (out / "memory-governance-summary.md").write_text("\n".join(lines) + "\n")
    print(json.dumps({k: summary[k] for k in ["finding_count", "high_count", "medium_count", "advisory_count"]}))

if __name__ == "__main__":
    main()
