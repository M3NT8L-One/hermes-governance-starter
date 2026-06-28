#!/usr/bin/env python3
"""Read-only starter memory/wiki governance audit."""
from __future__ import annotations

import argparse
import json
import re
from collections.abc import Iterable
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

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
MEMORY_FILENAMES = {"MEMORY.md", "USER.md", "memory.md", "user.md"}
SKIP_DIRS = {".git", "reports", "state", "logs", "sessions", "__pycache__"}

Finding = dict[str, Any]


def should_skip(path: Path) -> bool:
    return any(part in SKIP_DIRS for part in path.parts)


def read_text(path: Path) -> tuple[str | None, str | None]:
    try:
        return path.read_text(encoding="utf-8", errors="replace"), None
    except OSError as exc:  # defensive for odd filesystems/permissions
        return None, exc.__class__.__name__


def memory_files(root: Path) -> Iterable[Path]:
    for path in root.rglob("*"):
        if path.is_file() and path.name in MEMORY_FILENAMES and not should_skip(path.relative_to(root)):
            yield path


def wiki_files(root: Path) -> list[Path]:
    wiki = root / "wiki"
    if not wiki.exists():
        return []
    return [p for p in wiki.rglob("*.md") if p.is_file() and not should_skip(p.relative_to(root))]


def finding(surface: str, severity: str, path: str, kind: str, message: str, line: int | None = None) -> Finding:
    item: Finding = {"surface": surface, "severity": severity, "path": path, "type": kind, "message": message}
    if line is not None:
        item["line"] = line
    return item


def audit_memory(root: Path) -> list[Finding]:
    findings: list[Finding] = []
    for path in memory_files(root):
        text, read_error = read_text(path)
        rel = str(path.relative_to(root))
        if read_error:
            findings.append(finding("memory", "medium", rel, "read_error", f"Could not read file: {read_error}"))
            continue
        if text is None:
            continue
        lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
        seen: dict[str, int] = {}
        for idx, line in enumerate(lines, 1):
            if len(line) > 240:
                findings.append(finding("memory", "advisory", rel, "long_line", "Memory line is long; consider moving detail to docs.", idx))
            norm = re.sub(r"\s+", " ", line.lower())
            if norm in seen:
                findings.append(finding("memory", "advisory", rel, "duplicate_line", f"Duplicate of line {seen[norm]}.", idx))
            else:
                seen[norm] = idx
            if any(pat.search(line) for pat in STALE_PATTERNS):
                findings.append(finding("memory", "advisory", rel, "stale_language", "Time-sensitive or run-status wording found.", idx))
            if any(pat.search(line) for pat in SECRET_PATTERNS):
                findings.append(finding("memory", "high", rel, "secret_like", "Secret-looking text found.", idx))
        if len(text) > 12_000:
            findings.append(finding("memory", "medium", rel, "oversized_memory", "Memory file is large; compact or demote detail."))
    return findings


def audit_wiki(root: Path) -> list[Finding]:
    findings: list[Finding] = []
    wiki = root / "wiki"
    if not wiki.exists():
        return [finding("wiki", "advisory", "wiki/", "missing_wiki", "No wiki directory found.")]
    if not (wiki / "index.md").exists():
        findings.append(finding("wiki", "medium", "wiki/index.md", "missing_index", "Wiki index.md is missing."))
    md_files = wiki_files(root)
    existing = {str(p.relative_to(wiki)).removesuffix(".md") for p in md_files}
    existing.update({str(p.relative_to(wiki)) for p in md_files})
    for path in md_files:
        text, read_error = read_text(path)
        rel = str(path.relative_to(root))
        if read_error:
            findings.append(finding("wiki", "medium", rel, "read_error", f"Could not read file: {read_error}"))
            continue
        if text is None:
            continue
        for match in re.finditer(r"\[\[([^\]]+)\]\]", text):
            target = match.group(1).split("|")[0].strip().removesuffix(".md")
            if target not in existing:
                findings.append(finding("wiki", "advisory", rel, "unresolved_wikilink", f"Unresolved wikilink: {target}"))
        if any(pat.search(text) for pat in SECRET_PATTERNS):
            findings.append(finding("wiki", "high", rel, "secret_like", "Secret-looking text found."))
        if len(text) > 20_000:
            findings.append(finding("wiki", "advisory", rel, "large_page", "Large wiki page; consider splitting."))
    return findings


def write_reports(out: Path, root: Path, findings: list[Finding], include_absolute_paths: bool = False) -> dict[str, Any]:
    root_display = str(root) if include_absolute_paths else "<audit-root>"
    summary = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "root": root_display,
        "root_path_redacted": not include_absolute_paths,
        "finding_count": len(findings),
        "high_count": sum(1 for f in findings if f.get("severity") == "high"),
        "medium_count": sum(1 for f in findings if f.get("severity") == "medium"),
        "advisory_count": sum(1 for f in findings if f.get("severity") == "advisory"),
        "findings": findings,
    }
    (out / "memory-governance-audit.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    lines = ["# Memory Governance Summary", "", f"Root: `{root_display}`", f"Findings: {len(findings)}", ""]
    for item in findings[:100]:
        loc = item.get("path", "") + ((":" + str(item["line"])) if "line" in item else "")
        lines.append(f"- **{item['severity']}** `{item['type']}` {loc} — {item['message']}")
    (out / "memory-governance-summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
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
    summary = write_reports(out, root, audit_memory(root) + audit_wiki(root), args.include_absolute_paths)
    print(json.dumps({k: summary[k] for k in ["finding_count", "high_count", "medium_count", "advisory_count"]}))


if __name__ == "__main__":
    main()
