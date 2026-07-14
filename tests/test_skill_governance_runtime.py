from __future__ import annotations

import argparse
import contextlib
import importlib.util
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
STEWARD = ROOT / "scripts" / "skill_steward.py"
EDITOR = ROOT / "scripts" / "skill_edit.py"
GATE = ROOT / "scripts" / "governance_triage_gate.py"
RETIRED = ROOT / "scripts" / "retired_entrypoint.py"

SKILL_TEXT = """---
name: demo-skill
description: Demonstrate a valid governed skill.
---

## When to Use

Use this fixture in tests.

## Procedure

1. Perform the action.

## Common Pitfalls

- Do not skip verification.

## Verification Checklist

- [ ] Confirm the result.
"""


def load_module(path: Path):
    scripts_path = str(path.parent)
    if scripts_path not in sys.path:
        sys.path.insert(0, scripts_path)
    spec = importlib.util.spec_from_file_location(f"runtime_test_{path.stem}", path)
    if spec is None or spec.loader is None:
        raise RuntimeError("could not load test module")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class CliFixture(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)
        self.skill = self.root / "skills" / "demo-skill" / "SKILL.md"
        self.skill.parent.mkdir(parents=True)
        self.skill.write_text(SKILL_TEXT, encoding="utf-8")

    def tearDown(self) -> None:
        self.temporary.cleanup()

    def run_cli(self, script: Path, *args: str, expected: int = 0) -> tuple[subprocess.CompletedProcess[str], dict[str, Any]]:
        process = subprocess.run(
            [sys.executable, str(script), "--root", str(self.root), *args],
            text=True,
            capture_output=True,
            check=False,
        )
        self.assertEqual(process.returncode, expected, process.stderr or process.stdout)
        self.assertTrue(process.stdout.strip(), process.stderr)
        return process, json.loads(process.stdout)


class SkillStewardTests(CliFixture):
    def test_change_wake_exact_ack_and_quiet_noop(self) -> None:
        _process, baseline = self.run_cli(STEWARD, "bootstrap")
        self.assertFalse(baseline["wakeAgent"])
        baseline_digest = baseline["digest"]

        _process, quiet = self.run_cli(STEWARD, "check", "--force")
        self.assertFalse(quiet["wakeAgent"])
        self.assertEqual(quiet["reason"], "no_content_change")

        self.skill.write_text(SKILL_TEXT + "\nA durable content change.\n", encoding="utf-8")
        _process, debouncing = self.run_cli(STEWARD, "check", "--debounce-seconds", "60")
        self.assertFalse(debouncing["wakeAgent"])
        self.assertEqual(debouncing["reason"], "change_debouncing")

        process, event = self.run_cli(STEWARD, "check", "--force")
        self.assertTrue(event["wakeAgent"])
        self.assertNotEqual(event["digest"], baseline_digest)
        self.assertEqual(event["reason"], "stable_content_change")
        self.assertIn("skills/demo-skill/SKILL.md", event["diff"]["modified"])
        self.assertNotIn(str(self.root), process.stdout)

        _process, retry_suppressed = self.run_cli(
            STEWARD,
            "check",
            "--debounce-seconds",
            "0",
            "--retry-seconds",
            "21600",
        )
        self.assertFalse(retry_suppressed["wakeAgent"])
        self.assertEqual(retry_suppressed["reason"], "event_already_emitted_waiting_for_ack")

        receipt = self.root / str(event["receipt"])
        self.assertTrue(receipt.is_file())
        receipt_text = receipt.read_text(encoding="utf-8")
        self.assertNotIn(str(self.root), receipt_text)
        self.assertNotIn("A durable content change", receipt_text)

        _process, conflict = self.run_cli(
            STEWARD,
            "acknowledge",
            "--digest",
            "sha256:" + "0" * 64,
            "--status",
            "clean",
            expected=2,
        )
        self.assertEqual(conflict["error"], "digest_conflict")

        _process, bad_evidence = self.run_cli(
            STEWARD,
            "acknowledge",
            "--digest",
            str(event["digest"]),
            "--status",
            "clean",
            "--evidence",
            "free form source content",
            expected=2,
        )
        self.assertEqual(bad_evidence["error"], "invalid_evidence_token")

        _process, acknowledged = self.run_cli(
            STEWARD,
            "acknowledge",
            "--digest",
            str(event["digest"]),
            "--status",
            "applied",
            "--evidence",
            "validator:pass",
        )
        self.assertTrue(acknowledged["ok"])

        _process, quiet_after_ack = self.run_cli(STEWARD, "check", "--force")
        self.assertFalse(quiet_after_ack["wakeAgent"])
        self.assertEqual(quiet_after_ack["reason"], "no_content_change")

    def test_usage_reports_and_runtime_state_do_not_trigger(self) -> None:
        _process, baseline = self.run_cli(STEWARD, "bootstrap")
        (self.skill.parent / ".usage.json").write_text('{"count": 99}\n', encoding="utf-8")
        report = self.root / "reports" / "skill-governance" / "latest.json"
        report.parent.mkdir(parents=True)
        report.write_text('{"generated": true}\n', encoding="utf-8")
        cache = self.root / "cache" / "skill-index.json"
        cache.parent.mkdir(parents=True)
        cache.write_text('{"generated": true}\n', encoding="utf-8")

        _process, result = self.run_cli(STEWARD, "check", "--force")
        self.assertFalse(result["wakeAgent"])
        self.assertEqual(result["digest"], baseline["digest"])

    def test_corrupt_state_fails_closed_without_path_leak(self) -> None:
        state = self.root / "state" / "skill-steward.json"
        state.parent.mkdir(parents=True)
        state.write_text("not-json\n", encoding="utf-8")
        process, result = self.run_cli(STEWARD, "check", expected=1)
        self.assertTrue(result["wakeAgent"])
        self.assertEqual(result["reason"], "steward_error")
        self.assertEqual(result["error"], "JSONDecodeError")
        self.assertNotIn(str(self.root), process.stdout + process.stderr)

    def test_symlink_watch_failure_is_class_only_without_traceback(self) -> None:
        external = self.root.parent / f"private-sentinel-{os.getpid()}.md"
        external.write_text("private sentinel\n", encoding="utf-8")
        self.addCleanup(external.unlink, missing_ok=True)
        link = self.skill.parent / "escape.md"
        link.symlink_to(external)
        process, result = self.run_cli(STEWARD, "check", expected=1)
        combined = process.stdout + process.stderr
        self.assertTrue(result["wakeAgent"])
        self.assertEqual(result["reason"], "steward_error")
        self.assertEqual(result["error"], "ValueError")
        self.assertNotIn(str(self.root), combined)
        self.assertNotIn(str(external), combined)
        self.assertNotIn("Traceback", combined)

    def test_unexpected_validation_failure_is_class_only(self) -> None:
        self.run_cli(STEWARD, "bootstrap")
        self.skill.write_text(SKILL_TEXT + "\nChanged.\n", encoding="utf-8")
        module = load_module(STEWARD)
        output = io.StringIO()
        with mock.patch.object(module, "validation_summary", side_effect=RuntimeError(str(self.root))):
            with contextlib.redirect_stdout(output):
                return_code = module.main(["--root", str(self.root), "check", "--force"])
        payload = json.loads(output.getvalue())
        self.assertEqual(return_code, 1)
        self.assertTrue(payload["wakeAgent"])
        self.assertEqual(payload["reason"], "steward_error")
        self.assertEqual(payload["error"], "RuntimeError")
        self.assertNotIn(str(self.root), output.getvalue())
        self.assertNotIn("Traceback", output.getvalue())

    def test_status_redacts_root_by_default(self) -> None:
        self.run_cli(STEWARD, "bootstrap")
        process, status = self.run_cli(STEWARD, "status")
        self.assertEqual(status["root"], "<governance-root>")
        self.assertNotIn(str(self.root), process.stdout)


class SkillEditTests(CliFixture):
    def test_transaction_apply_receipt_and_hash_guarded_rollback(self) -> None:
        _process, loaded = self.run_cli(EDITOR, "load", "--path", "skills/demo-skill/SKILL.md")
        self.assertNotIn("content", loaded)
        revised_text = SKILL_TEXT.replace("Perform the action.", "Perform the reviewed action.")
        content_file = self.root.parent / f"proposal-{os.getpid()}.md"
        content_file.write_text(revised_text, encoding="utf-8")
        self.addCleanup(content_file.unlink, missing_ok=True)

        _process, proposal = self.run_cli(
            EDITOR,
            "propose",
            "--path",
            "skills/demo-skill/SKILL.md",
            "--revision",
            str(loaded["revision"]),
            "--content-file",
            str(content_file),
        )
        self.assertTrue(proposal["ok"])

        _process, applied = self.run_cli(
            EDITOR,
            "apply",
            "--proposal-id",
            str(proposal["proposal_id"]),
        )
        self.assertTrue(applied["ok"])
        self.assertEqual(self.skill.read_text(encoding="utf-8"), revised_text)
        receipt = self.root / str(applied["receipt"])
        receipt_text = receipt.read_text(encoding="utf-8")
        self.assertNotIn("Perform the reviewed action", receipt_text)
        self.assertNotIn(str(self.root), receipt_text)

        _process, rolled_back = self.run_cli(
            EDITOR,
            "rollback",
            "--receipt",
            str(applied["receipt"]),
        )
        self.assertTrue(rolled_back["ok"])
        self.assertEqual(self.skill.read_text(encoding="utf-8"), SKILL_TEXT)

    def test_receipt_failure_rolls_back_source(self) -> None:
        _process, loaded = self.run_cli(EDITOR, "load", "--path", "skills/demo-skill/SKILL.md")
        revised_text = SKILL_TEXT.replace("Perform the action.", "Perform the atomic action.")
        content_file = self.root.parent / f"atomic-{os.getpid()}.md"
        content_file.write_text(revised_text, encoding="utf-8")
        self.addCleanup(content_file.unlink, missing_ok=True)
        _process, proposal = self.run_cli(
            EDITOR,
            "propose",
            "--path",
            "skills/demo-skill/SKILL.md",
            "--revision",
            str(loaded["revision"]),
            "--content-file",
            str(content_file),
        )

        module = load_module(EDITOR)
        original_atomic_json = module.atomic_json

        def fail_receipt(path: Path, payload: dict[str, Any]) -> None:
            if "receipts" in path.parts:
                raise OSError("injected receipt failure")
            original_atomic_json(path, payload)

        arguments = argparse.Namespace(root=str(self.root), proposal_id=str(proposal["proposal_id"]))
        with mock.patch.object(module, "atomic_json", side_effect=fail_receipt):
            with self.assertRaises(OSError):
                module.apply_command(arguments)
        self.assertEqual(self.skill.read_text(encoding="utf-8"), SKILL_TEXT)
        backup = self.root / "state" / "skill-edit" / "backups" / f"{proposal['proposal_id']}.bak"
        self.assertFalse(backup.exists())

    def test_stale_revision_is_rejected(self) -> None:
        _process, loaded = self.run_cli(EDITOR, "load", "--path", "skills/demo-skill/SKILL.md")
        content_file = self.root.parent / f"stale-{os.getpid()}.md"
        content_file.write_text(SKILL_TEXT + "\nProposed.\n", encoding="utf-8")
        self.addCleanup(content_file.unlink, missing_ok=True)
        self.skill.write_text(SKILL_TEXT + "\nConcurrent edit.\n", encoding="utf-8")
        _process, result = self.run_cli(
            EDITOR,
            "propose",
            "--path",
            "skills/demo-skill/SKILL.md",
            "--revision",
            str(loaded["revision"]),
            "--content-file",
            str(content_file),
            expected=2,
        )
        self.assertEqual(result["error"], "revision_conflict")

    def test_apply_rejects_revision_changed_after_proposal(self) -> None:
        _process, loaded = self.run_cli(EDITOR, "load", "--path", "skills/demo-skill/SKILL.md")
        content_file = self.root.parent / f"apply-conflict-{os.getpid()}.md"
        content_file.write_text(SKILL_TEXT + "\nProposed.\n", encoding="utf-8")
        self.addCleanup(content_file.unlink, missing_ok=True)
        _process, proposal = self.run_cli(
            EDITOR,
            "propose",
            "--path",
            "skills/demo-skill/SKILL.md",
            "--revision",
            str(loaded["revision"]),
            "--content-file",
            str(content_file),
        )
        concurrent = SKILL_TEXT + "\nConcurrent edit.\n"
        self.skill.write_text(concurrent, encoding="utf-8")
        _process, result = self.run_cli(
            EDITOR,
            "apply",
            "--proposal-id",
            str(proposal["proposal_id"]),
            expected=2,
        )
        self.assertEqual(result["error"], "revision_conflict")
        self.assertEqual(self.skill.read_text(encoding="utf-8"), concurrent)

    def test_rollback_rejects_later_target_edit(self) -> None:
        _process, loaded = self.run_cli(EDITOR, "load", "--path", "skills/demo-skill/SKILL.md")
        revised = SKILL_TEXT + "\nApplied.\n"
        content_file = self.root.parent / f"rollback-conflict-{os.getpid()}.md"
        content_file.write_text(revised, encoding="utf-8")
        self.addCleanup(content_file.unlink, missing_ok=True)
        _process, proposal = self.run_cli(
            EDITOR,
            "propose",
            "--path",
            "skills/demo-skill/SKILL.md",
            "--revision",
            str(loaded["revision"]),
            "--content-file",
            str(content_file),
        )
        _process, applied = self.run_cli(
            EDITOR,
            "apply",
            "--proposal-id",
            str(proposal["proposal_id"]),
        )
        later = revised + "\nLater edit.\n"
        self.skill.write_text(later, encoding="utf-8")
        _process, result = self.run_cli(
            EDITOR,
            "rollback",
            "--receipt",
            str(applied["receipt"]),
            expected=2,
        )
        self.assertEqual(result["error"], "revision_conflict")
        self.assertEqual(self.skill.read_text(encoding="utf-8"), later)

    def test_bundled_provenance_is_protected(self) -> None:
        (self.root / "skills" / ".bundled_manifest").write_text("managed\n", encoding="utf-8")
        _process, loaded = self.run_cli(EDITOR, "load", "--path", "skills/demo-skill/SKILL.md")
        self.assertEqual(loaded["protected_provenance"], "bundled_manifest")
        content_file = self.root.parent / f"bundled-{os.getpid()}.md"
        content_file.write_text(SKILL_TEXT + "\nChange.\n", encoding="utf-8")
        self.addCleanup(content_file.unlink, missing_ok=True)
        _process, result = self.run_cli(
            EDITOR,
            "propose",
            "--path",
            "skills/demo-skill/SKILL.md",
            "--revision",
            str(loaded["revision"]),
            "--content-file",
            str(content_file),
            expected=2,
        )
        self.assertEqual(result["error"], "protected_provenance")

    def test_generated_and_unknown_provenance_are_protected(self) -> None:
        generated_text = SKILL_TEXT.replace(
            "description: Demonstrate a valid governed skill.\n",
            "description: Demonstrate a valid governed skill.\nprovenance: generated\n",
        )
        self.skill.write_text(generated_text, encoding="utf-8")
        _process, generated = self.run_cli(EDITOR, "load", "--path", "skills/demo-skill/SKILL.md")
        self.assertEqual(generated["protected_provenance"], "generated")
        generated_content = self.root.parent / f"generated-{os.getpid()}.md"
        generated_content.write_text(generated_text + "\nChange.\n", encoding="utf-8")
        self.addCleanup(generated_content.unlink, missing_ok=True)
        _process, generated_result = self.run_cli(
            EDITOR,
            "propose",
            "--path",
            "skills/demo-skill/SKILL.md",
            "--revision",
            str(generated["revision"]),
            "--content-file",
            str(generated_content),
            expected=2,
        )
        self.assertEqual(generated_result["error"], "protected_provenance")
        self.assertEqual(generated_result["class"], "generated")

        unknown_skill = self.root / "misc" / "unknown-skill" / "SKILL.md"
        unknown_skill.parent.mkdir(parents=True)
        unknown_skill.write_text(SKILL_TEXT.replace("demo-skill", "unknown-skill"), encoding="utf-8")
        _process, unknown = self.run_cli(EDITOR, "load", "--path", "misc/unknown-skill/SKILL.md")
        self.assertEqual(unknown["protected_provenance"], "unknown")
        unknown_content = self.root.parent / f"unknown-{os.getpid()}.md"
        unknown_content.write_text(unknown_skill.read_text(encoding="utf-8") + "\nChange.\n", encoding="utf-8")
        self.addCleanup(unknown_content.unlink, missing_ok=True)
        _process, unknown_result = self.run_cli(
            EDITOR,
            "propose",
            "--path",
            "misc/unknown-skill/SKILL.md",
            "--revision",
            str(unknown["revision"]),
            "--content-file",
            str(unknown_content),
            expected=2,
        )
        self.assertEqual(unknown_result["error"], "protected_provenance")
        self.assertEqual(unknown_result["class"], "unknown")

    def test_private_path_content_and_symlink_targets_are_rejected(self) -> None:
        _process, loaded = self.run_cli(EDITOR, "load", "--path", "skills/demo-skill/SKILL.md")
        content_file = self.root.parent / f"private-{os.getpid()}.md"
        private_marker = "/" + "Users" + "/example/private/file"
        content_file.write_text(SKILL_TEXT + f"\nSee {private_marker}.\n", encoding="utf-8")
        self.addCleanup(content_file.unlink, missing_ok=True)
        _process, result = self.run_cli(
            EDITOR,
            "propose",
            "--path",
            "skills/demo-skill/SKILL.md",
            "--revision",
            str(loaded["revision"]),
            "--content-file",
            str(content_file),
            expected=2,
        )
        self.assertIn("private_absolute_path", result["validation"]["errors"])

        link = self.root / "linked-skill.md"
        link.symlink_to(self.skill)
        _process, symlink_result = self.run_cli(
            EDITOR,
            "load",
            "--path",
            "linked-skill.md",
            expected=1,
        )
        self.assertEqual(symlink_result["error"], "transaction_error")

        directory_link = self.root / "linked-skill-dir"
        directory_link.symlink_to(self.skill.parent, target_is_directory=True)
        _process, parent_symlink_result = self.run_cli(
            EDITOR,
            "load",
            "--path",
            "linked-skill-dir/SKILL.md",
            expected=1,
        )
        self.assertEqual(parent_symlink_result["error"], "transaction_error")


class RetiredEntrypointTests(unittest.TestCase):
    def test_tombstone_is_quiet_scheduler_success(self) -> None:
        process = subprocess.run(
            [sys.executable, str(RETIRED)],
            text=True,
            capture_output=True,
            check=False,
        )
        self.assertEqual(process.returncode, 0)
        self.assertEqual(process.stderr, "")
        payload = json.loads(process.stdout)
        self.assertEqual(payload["schema_version"], "hermes.retired_entrypoint.v1")
        self.assertTrue(payload["retired"])
        self.assertFalse(payload["wakeAgent"])
        self.assertEqual(payload["reason"], "retired_entrypoint")


class TriageGateTests(unittest.TestCase):
    def test_corrupt_report_fails_closed_with_class_only_error(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            memory = root / "memory.json"
            skill = root / "skill.json"
            memory.write_text("not-json\n", encoding="utf-8")
            skill.write_text('{"findings": []}\n', encoding="utf-8")
            process = subprocess.run(
                [sys.executable, str(GATE), "--memory-report", str(memory), "--skill-report", str(skill)],
                text=True,
                capture_output=True,
                check=False,
            )
            self.assertEqual(process.returncode, 1)
            payload = json.loads(process.stdout.splitlines()[-1])
            self.assertTrue(payload["wakeAgent"])
            self.assertEqual(payload["reason"], "governance_gate_error")
            self.assertEqual(payload["error"], "JSONDecodeError")
            self.assertNotIn(raw, process.stdout + process.stderr)


if __name__ == "__main__":
    unittest.main()
