#!/usr/bin/env python3
"""Exact-revision transactional edits for generic skill source files."""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import re
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

SCHEMA = "hermes.skill_edit.v1"
MAX_SKILL_CHARS = 30_000
NAME_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{0,63}$")
SECRET_RE = re.compile(
    r"(?i)(?:api[_-]?key|access[_-]?token|client[_-]?secret|password)\s*[:=]\s*['\"]?[A-Za-z0-9_./+=-]{12,}"
)
PRIVATE_PATH_RE = re.compile(r"(?:/Users/[^/\s]+|/home/[^/\s]+|[A-Za-z]:\\Users\\[^\\\s]+)")
PRIVATE_RUNTIME_RE = re.compile(r"(?:^|[\s`'\"])(?:~?/)?\.hermes/(?:profiles|sessions|state|logs)/")
LINK_RE = re.compile(r"\[[^\]]+\]\(([^)]+)\)")


def stamp() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def digest_bytes(content: bytes) -> str:
    return "sha256:" + hashlib.sha256(content).hexdigest()


def atomic_bytes(path: Path, content: bytes, mode: int | None = None) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, raw_temp = tempfile.mkstemp(prefix=f".{path.name}.", dir=path.parent)
    temporary = Path(raw_temp)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())
        os.chmod(temporary, mode if mode is not None else 0o600)
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def atomic_json(path: Path, payload: dict[str, Any]) -> None:
    atomic_bytes(path, (json.dumps(payload, indent=2, sort_keys=True) + "\n").encode("utf-8"), 0o600)


def within(path: Path, root: Path) -> bool:
    try:
        path.relative_to(root)
        return True
    except ValueError:
        return False


def resolve_root(value: str) -> Path:
    root = Path(value).expanduser().resolve()
    if not root.is_dir():
        raise ValueError("root is not a directory")
    return root


def resolve_target(root: Path, value: str, *, must_exist: bool = True) -> Path:
    raw = Path(value).expanduser()
    candidate = raw if raw.is_absolute() else root / raw
    lexical = Path(os.path.abspath(candidate))
    if not within(lexical, root):
        raise ValueError("mutation target escapes configured root")
    cursor = root
    for part in lexical.relative_to(root).parts:
        cursor = cursor / part
        if cursor.is_symlink():
            raise ValueError("symlinked mutation target is not allowed")
    resolved = lexical.resolve()
    if not within(resolved, root):
        raise ValueError("mutation target escapes configured root")
    if must_exist and not resolved.is_file():
        raise ValueError("mutation target is not a file")
    return resolved


def relative(root: Path, path: Path) -> str:
    return path.relative_to(root).as_posix()


def frontmatter(text: str) -> dict[str, str]:
    if not text.startswith("---\n"):
        return {}
    end = text.find("\n---\n", 4)
    if end < 0:
        return {}
    values: dict[str, str] = {}
    for line in text[4:end].splitlines():
        if ":" not in line:
            continue
        key, value = line.split(":", 1)
        values[key.strip()] = value.strip().strip("'\"")
    return values


def skill_root_for(target: Path, root: Path) -> Path:
    current = target.parent
    while within(current, root):
        if (current / "SKILL.md").is_file():
            return current
        if current == root:
            break
        current = current.parent
    raise ValueError("target is not inside a skill directory")


def protected_provenance(target: Path, root: Path) -> str | None:
    current = target.parent
    while within(current, root):
        if (current / ".bundled_manifest").exists():
            return "bundled_manifest"
        if (current / ".generated_manifest").exists() or (current / ".generated").exists():
            return "generated"
        if current == root:
            break
        current = current.parent

    skill_root = skill_root_for(target, root)
    metadata = frontmatter((skill_root / "SKILL.md").read_text(encoding="utf-8"))
    provenance = metadata.get("provenance", "").lower()
    if provenance:
        if provenance == "local":
            return None
        if provenance in {"bundled", "external", "upstream", "generated", "unknown"}:
            return provenance
        return "unknown"

    local_root = (root / "skills").resolve()
    if local_root.is_dir() and within(skill_root, local_root):
        return None
    profiles = root / "profiles"
    if profiles.is_dir() and not profiles.is_symlink():
        for profile_root in profiles.glob("*/skills"):
            resolved_profile_root = profile_root.resolve()
            if (
                profile_root.is_dir()
                and not profile_root.is_symlink()
                and within(skill_root, resolved_profile_root)
            ):
                return None
    return "unknown"


def validate_content(target: Path, root: Path, content: str) -> dict[str, list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    if "\x00" in content:
        errors.append("nul_byte")
    if SECRET_RE.search(content):
        errors.append("secret_like_value")
    if PRIVATE_PATH_RE.search(content):
        errors.append("private_absolute_path")
    if PRIVATE_RUNTIME_RE.search(content):
        errors.append("private_runtime_path")
    if target.name == "SKILL.md":
        metadata = frontmatter(content)
        if not metadata:
            errors.append("missing_or_malformed_frontmatter")
        else:
            name = metadata.get("name", "")
            description = metadata.get("description", "")
            if not NAME_RE.fullmatch(name):
                errors.append("invalid_skill_name")
            if not description:
                errors.append("missing_description")
            elif len(description) > 1024:
                errors.append("description_too_long")
        if len(content) > MAX_SKILL_CHARS:
            errors.append("skill_too_large")
        for heading in ("## When to Use", "## Common Pitfalls", "## Verification Checklist"):
            if heading not in content:
                warnings.append("missing_section:" + heading)

    skill_root = skill_root_for(target, root)
    for link in LINK_RE.findall(content):
        destination = link.split("#", 1)[0].strip()
        if not destination or "://" in destination or destination.startswith(("mailto:", "#")):
            continue
        linked = (target.parent / destination).resolve()
        if not within(linked, skill_root):
            errors.append("link_escapes_skill_root")
        elif not linked.exists():
            warnings.append("missing_link:" + destination)
    return {"errors": sorted(set(errors)), "warnings": sorted(set(warnings))}


def proposal_dirs(root: Path) -> tuple[Path, Path, Path]:
    base = root / "state" / "skill-edit"
    return base / "proposals", base / "backups", root / "reports" / "skill-edit" / "receipts"


def load_json(path: Path, expected_schema: str = SCHEMA) -> dict[str, Any]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict) or payload.get("schema_version") != expected_schema:
        raise ValueError("unsupported transaction document")
    return payload


def load_command(args: argparse.Namespace) -> int:
    root = resolve_root(args.root)
    target = resolve_target(root, args.path)
    reason = protected_provenance(target, root)
    content = target.read_bytes()
    print(
        json.dumps(
            {
                "ok": True,
                "path": relative(root, target),
                "revision": digest_bytes(content),
                "bytes": len(content),
                "protected_provenance": reason,
            },
            sort_keys=True,
        )
    )
    return 0


def propose_command(args: argparse.Namespace) -> int:
    root = resolve_root(args.root)
    target = resolve_target(root, args.path)
    reason = protected_provenance(target, root)
    if reason:
        print(json.dumps({"ok": False, "error": "protected_provenance", "class": reason}, sort_keys=True))
        return 2
    current = target.read_bytes()
    current_revision = digest_bytes(current)
    if current_revision != args.revision:
        print(json.dumps({"ok": False, "error": "revision_conflict", "actual": current_revision}, sort_keys=True))
        return 2
    proposed = Path(args.content_file).expanduser().read_bytes()
    try:
        text = proposed.decode("utf-8")
    except UnicodeDecodeError:
        print(json.dumps({"ok": False, "error": "content_not_utf8"}, sort_keys=True))
        return 2
    validation = validate_content(target, root, text)
    if validation["errors"]:
        print(json.dumps({"ok": False, "error": "validation_failed", "validation": validation}, sort_keys=True))
        return 2
    payload = {
        "schema_version": SCHEMA,
        "kind": "proposal",
        "created_at": stamp(),
        "target": relative(root, target),
        "base_revision": current_revision,
        "proposed_revision": digest_bytes(proposed),
        "content_b64": base64.b64encode(proposed).decode("ascii"),
        "validation": validation,
    }
    identity = hashlib.sha256(json.dumps(payload, sort_keys=True).encode("utf-8")).hexdigest()
    proposals, _backups, _receipts = proposal_dirs(root)
    path = proposals / f"{identity}.json"
    atomic_json(path, payload)
    print(
        json.dumps(
            {
                "ok": True,
                "proposal_id": identity,
                "proposal": relative(root, path),
                "target": payload["target"],
                "base_revision": current_revision,
                "proposed_revision": payload["proposed_revision"],
                "validation": validation,
            },
            sort_keys=True,
        )
    )
    return 0


def proposal_path(root: Path, proposal_id: str) -> Path:
    if not re.fullmatch(r"[0-9a-f]{64}", proposal_id):
        raise ValueError("invalid proposal identifier")
    proposals, _backups, _receipts = proposal_dirs(root)
    path = proposals / f"{proposal_id}.json"
    if not path.is_file():
        raise ValueError("proposal not found")
    return path


def apply_command(args: argparse.Namespace) -> int:
    root = resolve_root(args.root)
    proposal = load_json(proposal_path(root, args.proposal_id))
    target = resolve_target(root, str(proposal["target"]))
    reason = protected_provenance(target, root)
    if reason:
        print(json.dumps({"ok": False, "error": "protected_provenance", "class": reason}, sort_keys=True))
        return 2
    original = target.read_bytes()
    actual_revision = digest_bytes(original)
    if actual_revision != proposal.get("base_revision"):
        print(json.dumps({"ok": False, "error": "revision_conflict", "actual": actual_revision}, sort_keys=True))
        return 2
    proposed = base64.b64decode(str(proposal["content_b64"]), validate=True)
    if digest_bytes(proposed) != proposal.get("proposed_revision"):
        raise ValueError("proposal content digest mismatch")
    validation = validate_content(target, root, proposed.decode("utf-8"))
    if validation["errors"]:
        print(json.dumps({"ok": False, "error": "validation_failed", "validation": validation}, sort_keys=True))
        return 2

    _proposals, backups, receipts = proposal_dirs(root)
    backup = backups / f"{args.proposal_id}.bak"
    receipt = receipts / f"apply-{args.proposal_id}.json"
    mode = target.stat().st_mode & 0o777
    atomic_bytes(backup, original, 0o600)
    receipt_written = False
    try:
        atomic_bytes(target, proposed, mode)
        if digest_bytes(target.read_bytes()) != proposal["proposed_revision"]:
            raise OSError("post-write verification failed")
        receipt_payload = {
            "schema_version": SCHEMA,
            "kind": "apply",
            "created_at": stamp(),
            "proposal_id": args.proposal_id,
            "target": proposal["target"],
            "base_revision": proposal["base_revision"],
            "result_revision": proposal["proposed_revision"],
            "backup": relative(root, backup),
            "validation": validation,
        }
        atomic_json(receipt, receipt_payload)
        receipt_written = True
    finally:
        if not receipt_written:
            atomic_bytes(target, original, mode)
            backup.unlink(missing_ok=True)
    print(json.dumps({"ok": True, "receipt": relative(root, receipt), "target": proposal["target"], "revision": proposal["proposed_revision"]}, sort_keys=True))
    return 0


def rollback_command(args: argparse.Namespace) -> int:
    root = resolve_root(args.root)
    receipt_candidate = root / args.receipt
    receipt = receipt_candidate.resolve()
    receipts_root = (root / "reports" / "skill-edit" / "receipts").resolve()
    if not within(receipt, receipts_root) or not receipt.is_file():
        raise ValueError("receipt is outside the managed receipt directory")
    applied = load_json(receipt)
    if applied.get("kind") != "apply":
        raise ValueError("receipt is not an apply receipt")
    target = resolve_target(root, str(applied["target"]))
    current = target.read_bytes()
    if digest_bytes(current) != applied.get("result_revision"):
        print(json.dumps({"ok": False, "error": "revision_conflict", "actual": digest_bytes(current)}, sort_keys=True))
        return 2
    backup = resolve_target(root, str(applied["backup"]))
    restored = backup.read_bytes()
    if digest_bytes(restored) != applied.get("base_revision"):
        raise ValueError("backup digest mismatch")
    mode = target.stat().st_mode & 0o777
    atomic_bytes(target, restored, mode)
    rollback_receipt = receipts_root / f"rollback-{applied['proposal_id']}.json"
    payload = {
        "schema_version": SCHEMA,
        "kind": "rollback",
        "created_at": stamp(),
        "proposal_id": applied["proposal_id"],
        "target": applied["target"],
        "from_revision": applied["result_revision"],
        "result_revision": applied["base_revision"],
    }
    atomic_json(rollback_receipt, payload)
    print(json.dumps({"ok": True, "receipt": relative(root, rollback_receipt), "target": applied["target"], "revision": applied["base_revision"]}, sort_keys=True))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=".")
    subparsers = parser.add_subparsers(dest="command", required=True)

    load_parser = subparsers.add_parser("load")
    load_parser.add_argument("--path", required=True)
    load_parser.set_defaults(func=load_command)

    propose_parser = subparsers.add_parser("propose")
    propose_parser.add_argument("--path", required=True)
    propose_parser.add_argument("--revision", required=True)
    propose_parser.add_argument("--content-file", required=True)
    propose_parser.set_defaults(func=propose_command)

    apply_parser = subparsers.add_parser("apply")
    apply_parser.add_argument("--proposal-id", required=True)
    apply_parser.set_defaults(func=apply_command)

    rollback_parser = subparsers.add_parser("rollback")
    rollback_parser.add_argument("--receipt", required=True)
    rollback_parser.set_defaults(func=rollback_command)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return int(args.func(args))
    except (OSError, ValueError, KeyError, TypeError, json.JSONDecodeError, UnicodeDecodeError) as exc:
        print(json.dumps({"ok": False, "error": "transaction_error", "class": exc.__class__.__name__}, sort_keys=True))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
