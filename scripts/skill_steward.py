#!/usr/bin/env python3
"""Content-driven, debounced wake gate for generic skill governance."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

from skill_governance_audit import audit_skills

SCHEMA = "hermes.skill_steward.v1"
EVIDENCE_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.:@+-]{0,159}$")
WATCH_SUFFIXES = {".md", ".yaml", ".yml", ".json", ".py", ".sh", ".txt"}
IGNORED_PARTS = {
    ".archive",
    ".curator_backups",
    ".git",
    ".ruff_cache",
    "__pycache__",
    "archive",
    "backups",
    "cache",
    "logs",
    "node_modules",
    "reports",
    "sessions",
    "state",
}
IGNORED_NAMES = {
    ".bundled_manifest",
    ".curator_state",
    ".skills_prompt_snapshot.json",
    ".usage.json",
    ".usage.json.lock",
}
DEFAULT_WATCH_PATHS = (
    "skills",
    "skill-bundles",
    "policies/skill-governance",
    "policies/profile-skill-bundles.yaml",
    "policies/profile-architecture-policy.yaml",
    "scripts/skill_steward.py",
    "scripts/skill_edit.py",
    "scripts/skill_governance_audit.py",
    "scripts/retired_entrypoint.py",
)


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def stamp(value: datetime | None = None) -> str:
    return (value or utc_now()).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def parse_time(value: str | None) -> datetime | None:
    if not value:
        return None
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def file_hash(path: Path) -> str:
    hasher = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


def within(path: Path, root: Path) -> bool:
    try:
        path.relative_to(root)
        return True
    except ValueError:
        return False


def watch_roots(root: Path, configured: list[str] | None = None) -> list[Path]:
    roots = [root / item for item in (configured or DEFAULT_WATCH_PATHS)]
    profiles = root / "profiles"
    if profiles.is_dir() and not profiles.is_symlink():
        roots.extend(path for path in sorted(profiles.glob("*/skills")) if path.is_dir())
    return roots


def ignored(root: Path, path: Path) -> bool:
    relative = path.relative_to(root)
    return path.name in IGNORED_NAMES or any(
        part in IGNORED_PARTS or part.startswith(".") for part in relative.parts
    )


def iter_watched_files(root: Path, configured: list[str] | None = None) -> Iterable[Path]:
    seen: set[Path] = set()
    for watch_root in watch_roots(root, configured):
        candidates: Iterable[Path]
        if watch_root.is_file():
            candidates = (watch_root,)
        elif watch_root.is_dir():
            candidates = watch_root.rglob("*")
        else:
            continue
        for path in candidates:
            if not path.is_file() or path.suffix.lower() not in WATCH_SUFFIXES:
                continue
            if ignored(root, path):
                continue
            if path.is_symlink():
                raise ValueError("symlinked governed file is not allowed")
            resolved = path.resolve()
            if not within(resolved, root):
                raise ValueError("governed file escapes the configured root")
            if resolved in seen:
                continue
            seen.add(resolved)
            yield resolved


def build_manifest(root: Path, configured: list[str] | None = None) -> tuple[str, dict[str, str]]:
    manifest = {
        path.relative_to(root).as_posix(): file_hash(path)
        for path in sorted(iter_watched_files(root, configured))
    }
    encoded = json.dumps(manifest, sort_keys=True, separators=(",", ":")).encode("utf-8")
    digest = "sha256:" + hashlib.sha256(encoded).hexdigest()
    return digest, manifest


def manifest_diff(old: dict[str, str], new: dict[str, str]) -> dict[str, list[str]]:
    old_keys, new_keys = set(old), set(new)
    return {
        "added": sorted(new_keys - old_keys),
        "modified": sorted(key for key in old_keys & new_keys if old[key] != new[key]),
        "deleted": sorted(old_keys - new_keys),
    }


def empty_state() -> dict[str, Any]:
    return {
        "schema_version": SCHEMA,
        "acknowledged": None,
        "pending": None,
        "last_event": None,
        "last_outcome": None,
    }


def load_state(path: Path) -> dict[str, Any]:
    if not path.exists():
        return empty_state()
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict) or payload.get("schema_version") != SCHEMA:
        raise ValueError("unsupported steward state")
    return payload


def atomic_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, raw_temp = tempfile.mkstemp(prefix=f".{path.name}.", dir=path.parent)
    temporary = Path(raw_temp)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(payload, handle, indent=2, sort_keys=True)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.chmod(temporary, 0o600)
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def display_path(path: Path, root: Path, include_absolute_paths: bool) -> str:
    if include_absolute_paths:
        return str(path)
    if within(path, root):
        return path.relative_to(root).as_posix()
    return "<external-path>"


def validation_summary(root: Path) -> dict[str, Any]:
    findings, skill_count = audit_skills(root)
    return {
        "ok": not any(item.get("severity") == "high" for item in findings),
        "skill_count": skill_count,
        "finding_count": len(findings),
        "high_count": sum(item.get("severity") == "high" for item in findings),
        "medium_count": sum(item.get("severity") == "medium" for item in findings),
        "advisory_count": sum(item.get("severity") == "advisory" for item in findings),
    }


def write_receipt(
    root: Path,
    receipt_dir: Path,
    kind: str,
    payload: dict[str, Any],
    include_absolute_paths: bool,
) -> str:
    receipt_dir.mkdir(parents=True, exist_ok=True)
    identity = hashlib.sha256(json.dumps(payload, sort_keys=True).encode("utf-8")).hexdigest()[:12]
    path = receipt_dir / f"steward-{stamp().replace(':', '').replace('-', '')}-{kind}-{identity}.json"
    atomic_json(path, {"schema_version": SCHEMA, "kind": kind, **payload})
    return display_path(path, root, include_absolute_paths)


def common_paths(args: argparse.Namespace) -> tuple[Path, Path, Path]:
    root = Path(args.root).expanduser().resolve()
    if not root.is_dir():
        raise ValueError("root is not a directory")
    state = Path(args.state or root / "state" / "skill-steward.json").expanduser().resolve()
    receipts = Path(args.receipts or root / "reports" / "skill-steward" / "receipts").expanduser().resolve()
    return root, state, receipts


def final_gate(wake: bool, **fields: Any) -> dict[str, Any]:
    return {"wakeAgent": wake, **fields}


def bootstrap(args: argparse.Namespace) -> int:
    root, state_path, _receipts = common_paths(args)
    digest, manifest = build_manifest(root, args.watch)
    state = empty_state()
    state["acknowledged"] = {
        "digest": digest,
        "manifest": manifest,
        "at": stamp(),
        "outcome": "bootstrap",
    }
    state["last_outcome"] = {"digest": digest, "status": "bootstrap", "at": stamp()}
    atomic_json(state_path, state)
    print(json.dumps(final_gate(False, reason="baseline_bootstrapped", digest=digest, files=len(manifest)), sort_keys=True))
    return 0


def check(args: argparse.Namespace) -> int:
    root, state_path, receipt_dir = common_paths(args)
    state = load_state(state_path)
    digest, manifest = build_manifest(root, args.watch)
    acknowledged = state.get("acknowledged") or {}
    if not acknowledged:
        return bootstrap(args)
    if digest == acknowledged.get("digest"):
        if state.get("pending"):
            state["pending"] = None
            atomic_json(state_path, state)
        print(json.dumps(final_gate(False, reason="no_content_change", digest=digest, files=len(manifest)), sort_keys=True))
        return 0

    now = utc_now()
    diff = manifest_diff(acknowledged.get("manifest") or {}, manifest)
    pending = state.get("pending") or {}
    if pending.get("digest") != digest:
        pending = {
            "digest": digest,
            "manifest": manifest,
            "diff": diff,
            "first_seen_at": stamp(now),
            "last_seen_at": stamp(now),
        }
        state["pending"] = pending
        atomic_json(state_path, state)
        if not args.force and args.debounce_seconds > 0:
            print(json.dumps(final_gate(False, reason="change_debouncing", digest=digest, change_count=sum(map(len, diff.values()))), sort_keys=True))
            return 0
    else:
        pending["manifest"] = manifest
        pending["diff"] = diff
        pending["last_seen_at"] = stamp(now)
        state["pending"] = pending

    first_seen = parse_time(pending.get("first_seen_at")) or now
    stable_seconds = max(0, int((now - first_seen).total_seconds()))
    if not args.force and stable_seconds < args.debounce_seconds:
        atomic_json(state_path, state)
        print(json.dumps(final_gate(False, reason="change_debouncing", digest=digest, stable_seconds=stable_seconds), sort_keys=True))
        return 0

    last_event = state.get("last_event") or {}
    last_emitted = parse_time(last_event.get("at"))
    if (
        not args.force
        and last_event.get("digest") == digest
        and last_emitted is not None
        and (now - last_emitted).total_seconds() < args.retry_seconds
    ):
        atomic_json(state_path, state)
        print(json.dumps(final_gate(False, reason="event_already_emitted_waiting_for_ack", digest=digest), sort_keys=True))
        return 0

    event = {
        "digest": digest,
        "at": stamp(now),
        "stable_seconds": stable_seconds,
        "diff": diff,
        "validation": validation_summary(root),
    }
    event["receipt"] = write_receipt(root, receipt_dir, "event", event, args.include_absolute_paths)
    state["last_event"] = event
    atomic_json(state_path, state)
    print(json.dumps(final_gate(True, reason="stable_content_change", **event), sort_keys=True))
    return 0


def acknowledge(args: argparse.Namespace) -> int:
    root, state_path, receipt_dir = common_paths(args)
    if any(not EVIDENCE_RE.fullmatch(item) for item in args.evidence):
        print(json.dumps({"ok": False, "error": "invalid_evidence_token"}, sort_keys=True))
        return 2
    state = load_state(state_path)
    digest, manifest = build_manifest(root, args.watch)
    if digest != args.digest:
        print(json.dumps({"ok": False, "error": "digest_conflict", "expected": args.digest, "actual": digest}, sort_keys=True))
        return 2
    pending = state.get("pending") or {}
    if pending.get("digest") not in (None, digest):
        print(json.dumps({"ok": False, "error": "pending_digest_conflict"}, sort_keys=True))
        return 2
    outcome = {
        "digest": digest,
        "status": args.status,
        "at": stamp(),
        "evidence": list(args.evidence),
    }
    outcome["receipt"] = write_receipt(root, receipt_dir, "ack", outcome, args.include_absolute_paths)
    state["acknowledged"] = {
        "digest": digest,
        "manifest": manifest,
        "at": outcome["at"],
        "outcome": args.status,
        "receipt": outcome["receipt"],
    }
    state["pending"] = None
    state["last_outcome"] = outcome
    atomic_json(state_path, state)
    print(json.dumps({"ok": True, **outcome}, sort_keys=True))
    return 0


def status(args: argparse.Namespace) -> int:
    root, state_path, _receipt_dir = common_paths(args)
    state = load_state(state_path)
    digest, manifest = build_manifest(root, args.watch)
    acknowledged = state.get("acknowledged") or {}
    pending = state.get("pending") or {}
    payload = {
        "schema_version": SCHEMA,
        "root": str(root) if args.include_absolute_paths else "<governance-root>",
        "state": display_path(state_path, root, args.include_absolute_paths),
        "current_digest": digest,
        "acknowledged_digest": acknowledged.get("digest"),
        "in_sync": acknowledged.get("digest") == digest and not pending,
        "current_files": len(manifest),
        "pending_digest": pending.get("digest"),
        "pending_change_count": sum(map(len, (pending.get("diff") or {}).values())),
        "last_outcome": state.get("last_outcome"),
    }
    print(json.dumps(payload, indent=2, sort_keys=True))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=".")
    parser.add_argument("--state")
    parser.add_argument("--receipts")
    parser.add_argument("--watch", action="append", help="Root-relative path to include; repeatable")
    parser.add_argument("--include-absolute-paths", action="store_true")
    subparsers = parser.add_subparsers(dest="command", required=True)

    bootstrap_parser = subparsers.add_parser("bootstrap")
    bootstrap_parser.set_defaults(func=bootstrap)

    check_parser = subparsers.add_parser("check")
    check_parser.add_argument("--debounce-seconds", type=int, default=600)
    check_parser.add_argument("--retry-seconds", type=int, default=21_600)
    check_parser.add_argument("--force", action="store_true")
    check_parser.set_defaults(func=check)

    ack_parser = subparsers.add_parser("acknowledge")
    ack_parser.add_argument("--digest", required=True)
    ack_parser.add_argument("--status", choices=("clean", "applied", "superseded"), required=True)
    ack_parser.add_argument("--evidence", action="append", default=[])
    ack_parser.set_defaults(func=acknowledge)

    status_parser = subparsers.add_parser("status")
    status_parser.set_defaults(func=status)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return int(args.func(args))
    except Exception as exc:
        # Final CLI containment boundary: fail closed without tracebacks or raw exception text.
        print(json.dumps(final_gate(True, reason="steward_error", error=exc.__class__.__name__), sort_keys=True))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
