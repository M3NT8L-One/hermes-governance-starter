#!/usr/bin/env python3
from __future__ import annotations

import ast
import importlib.util
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PATH_LEAK_PATTERNS = [
    re.compile(r"/Users/[A-Za-z0-9_.-]+"),
    re.compile(r"/home/[A-Za-z0-9_.-]+"),
    re.compile(r"[A-Za-z]:\\\\Users\\\\[A-Za-z0-9_.-]+"),
    re.compile(r"\.hermes/(profiles|sessions|state|logs)/"),
]
FORBIDDEN = [
    re.compile(r"gh[pousr]_[A-Za-z0-9_]{20,}"),
    re.compile(r"AKIA[0-9A-Z]{16}"),
    re.compile(r"-----BEGIN (RSA |OPENSSH |EC |DSA )?" + "PRIVATE" + r" KEY-----"),
    *PATH_LEAK_PATTERNS,
]
SKIP_DIRS = {".git", "reports", "state", "logs", "sessions", "profiles", "cache", "__pycache__", ".ruff_cache"}
REPORT_FORBIDDEN = PATH_LEAK_PATTERNS
BROAD_CLI_BOUNDARIES = {("scripts/skill_steward.py", "main")}


def enclosing_function_name(node: ast.AST, parents: dict[ast.AST, ast.AST]) -> str | None:
    current = parents.get(node)
    while current is not None:
        if isinstance(current, (ast.FunctionDef, ast.AsyncFunctionDef)):
            return current.name
        current = parents.get(current)
    return None


def repo_files() -> list[Path]:
    """Return tracked plus untracked non-ignored files.

    The validator is meant as a pre-share gate, so it checks files that would be
    published and local new files that might be accidentally added next. Ignored
    runtime directories such as reports/ stay excluded.
    """
    try:
        output = subprocess.check_output(
            ["git", "ls-files", "--cached", "--others", "--exclude-standard"],
            cwd=ROOT,
            text=True,
        )
        return [ROOT / line for line in output.splitlines() if line.strip()]
    except (OSError, subprocess.CalledProcessError):
        return [
            path
            for path in ROOT.rglob("*")
            if path.is_file() and not any(part in SKIP_DIRS for part in path.relative_to(ROOT).parts)
        ]


def checked_files():
    for path in repo_files():
        if path.is_file() and not any(part in SKIP_DIRS for part in path.relative_to(ROOT).parts):
            yield path


def scan_static_files() -> list[str]:
    errors: list[str] = []
    for path in checked_files():
        text = path.read_text(encoding="utf-8", errors="ignore")
        rel = path.relative_to(ROOT)
        for pattern in FORBIDDEN:
            if pattern.search(text):
                errors.append(f"sensitive pattern in {rel}: {pattern.pattern}")
    return errors


def exception_names(node: ast.AST | None) -> set[str]:
    if node is None:
        return {"<bare>"}
    if isinstance(node, ast.Name):
        return {node.id}
    if isinstance(node, ast.Attribute):
        return {node.attr}
    if isinstance(node, ast.Tuple):
        names: set[str] = set()
        for item in node.elts:
            names.update(exception_names(item))
        return names
    return {node.__class__.__name__}


def scan_python_code_flags() -> list[str]:
    errors: list[str] = []
    for path in checked_files():
        if path.suffix != ".py":
            continue
        rel = path.relative_to(ROOT)
        try:
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(rel))
        except SyntaxError as exc:
            errors.append(f"syntax error in {rel}:{exc.lineno}: {exc.msg}")
            continue
        parents = {
            child: parent
            for parent in ast.walk(tree)
            for child in ast.iter_child_nodes(parent)
        }
        for node in ast.walk(tree):
            if isinstance(node, ast.Assert):
                errors.append(f"assert statement in runtime code at {rel}:{node.lineno}")
            if isinstance(node, ast.ExceptHandler):
                names = exception_names(node.type)
                boundary = (rel.as_posix(), enclosing_function_name(node, parents))
                if (
                    names & {"<bare>", "Exception", "BaseException"}
                    and boundary not in BROAD_CLI_BOUNDARIES
                ):
                    errors.append(f"broad exception handler at {rel}:{node.lineno}")
    return errors


def load_module(path: Path):
    spec = importlib.util.spec_from_file_location(path.stem, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Could not load {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def scan_read_error_redaction() -> list[str]:
    errors: list[str] = []
    private_path = Path("/" + "Users" + "/example/private/SKILL.md")
    for rel in ["scripts/memory_governance_audit.py", "scripts/skill_governance_audit.py"]:
        module = load_module(ROOT / rel)
        text, read_error = module.read_text(private_path)
        message = f"Could not read file: {read_error}"
        if text is not None or not read_error:
            errors.append(f"read_text did not return sanitized error for {rel}")
        for pattern in REPORT_FORBIDDEN:
            if pattern.search(message):
                errors.append(f"read error leaks path in {rel}: {pattern.pattern}")
    return errors


def scan_generated_reports(report_dir: Path) -> list[str]:
    errors: list[str] = []
    for path in report_dir.rglob("*"):
        if not path.is_file():
            continue
        text = path.read_text(encoding="utf-8", errors="ignore")
        rel = path.relative_to(ROOT)
        for pattern in REPORT_FORBIDDEN:
            if pattern.search(text):
                errors.append(f"unredacted generated report path in {rel}: {pattern.pattern}")
    return errors


def main() -> int:
    errors = scan_static_files() + scan_python_code_flags() + scan_read_error_redaction()
    report_dir = ROOT / "reports/test"
    subprocess.check_call([
        sys.executable,
        "scripts/run_governance_checks.py",
        "--root",
        "examples/sample-hermes-home",
        "--out",
        "reports/test",
    ], cwd=ROOT)
    errors.extend(scan_generated_reports(report_dir))
    if errors:
        print("\n".join(errors))
        return 1
    print("validation ok")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
