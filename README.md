<p align="center">
  <img src="assets/hermes-governance-hero.svg" alt="Hermes Governance Starter: less noise, better memory" width="100%">
</p>

<h1 align="center">Hermes Governance Starter</h1>

<p align="center">
  Give your Hermes setup a cleaner memory, reusable skills, quiet maintenance, and a review trail you can trust.
</p>

<p align="center">
  <a href="https://github.com/M3NT8L-One/hermes-governance-starter/actions/workflows/validate.yml"><img src="https://github.com/M3NT8L-One/hermes-governance-starter/actions/workflows/validate.yml/badge.svg" alt="Validation status"></a>
  <img src="https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white" alt="Python 3.10 or newer">
  <img src="https://img.shields.io/badge/dependencies-stdlib%20only-34d399" alt="Python standard library only">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-22d3ee" alt="MIT license"></a>
</p>

Most agent setups do not need another pile of automation. They need a better place for the useful stuff to live. This starter separates durable knowledge, reusable procedures, temporary evidence, and recurring checks so your Hermes environment stays useful as it grows.

It is a sanitized reference kit, not a copy of anyone's private setup. You bring your own policies and paths.

## What gets better

| | Gain |
|---|---|
| 🧠 | **Less memory clutter.** Durable facts stay small and current instead of competing with run logs and temporary notes. |
| 🧰 | **Procedures that improve over time.** Repeatable work becomes a reviewed skill instead of another instruction buried in chat history. |
| 💤 | **Quieter automation.** Deterministic checks stay silent when everything is healthy and wake reasoning only when evidence needs attention. |
| 🔎 | **Fixes you can audit.** Exact digests, review gates, backups, and receipts make maintenance easier to understand and reverse. |
| 📌 | **A cleaner issue lane.** Kanban holds real remediation work and human decisions, not a card for every passing warning. |

The result is a Hermes setup that carries less baggage between sessions and gives important maintenance work a clear owner.

## The model in one minute

```text
Memory       = durable knowledge and preferences
Skills       = reusable action procedures
Wiki/docs    = source-backed long-form knowledge
Reports      = temporary evidence from audits and runs
Crons        = quiet checks and change-driven wake gates
Kanban       = durable exception and remediation queue
Governance   = placement, hygiene, scope, review, cleanup
```

The loop stays simple:

```text
read-only check → evidence crosses a threshold → reviewed fix → receipt
       └──────────────── healthy? stay quiet ────────────────┘
```

## What is included

- Memory placement and hygiene rules
- Skill validation, content-digest stewardship, and transactional editing
- Quiet cron and wake-gate examples
- Kanban patterns for durable exceptions
- Safe fixtures for trying the workflow before touching a real Hermes home
- CI, tests, privacy scanning, and report redaction

Crystal's living-context layer has its own home: [Crystal Governance Starter](https://github.com/M3NT8L-One/crystal-governance-starter). Keeping the projects separate makes both easier to understand.

## Try it in five minutes

You need Python 3.10 or newer. The starter uses only the Python standard library.

```bash
git clone https://github.com/M3NT8L-One/hermes-governance-starter.git
cd hermes-governance-starter
python3 scripts/run_governance_checks.py \
  --root examples/sample-hermes-home \
  --out reports/demo
python3 -m unittest discover -s tests -p 'test_*.py' -v
python3 tests/validate_repo.py
```

The demo writes JSON and Markdown reports to `reports/demo/`. It does not draft Kanban cards unless you add `--seed-cards`.

Generated findings can reflect local file content, so review reports before sharing them. Absolute roots and report paths are redacted unless you explicitly pass `--include-absolute-paths`.

<details>
<summary><strong>Try the skill steward</strong></summary>

Bootstrap a content baseline:

```bash
python3 scripts/skill_steward.py --root . bootstrap
```

Check whether meaningful content changed:

```bash
python3 scripts/skill_steward.py --root . check
```

After reviewing the exact digest and validation evidence:

```bash
python3 scripts/skill_steward.py --root . acknowledge \
  --digest 'sha256:EVENT_DIGEST' \
  --status clean \
  --evidence 'validator:pass'
```

For backup-first, exact-revision edits, use `scripts/skill_edit.py`. The full contract lives in [`docs/skill-governance.md`](docs/skill-governance.md).

</details>

## Bring the pattern into your setup

1. Start with [`docs/setup-guide.md`](docs/setup-guide.md).
2. Adapt the starter skills under `skills/devops/`.
3. Adjust the generic policies under `policies/`.
4. Run read-only checks against the sample fixture.
5. Review watched and ignored paths before bootstrapping the skill steward.
6. Give each recurring surface one clear owner.
7. Keep broad analysis advisory and send only durable exceptions to Kanban.

## Safety is part of the design

This repository does not ship credentials, private memories, sessions, local databases, runtime state, board IDs, model routes, or organization-specific authority. It also grants no permission to perform external or irreversible actions.

That boundary is deliberate. Governance should help you understand and maintain an agent system, not become a hidden path around its safety controls.

## Find your way around

| Path | What is there |
|---|---|
| [`docs/architecture.md`](docs/architecture.md) | The control-plane design and data flow |
| [`docs/memory-governance.md`](docs/memory-governance.md) | Memory placement, hygiene, and review |
| [`docs/skill-governance.md`](docs/skill-governance.md) | Skill stewardship and safe editing |
| [`docs/cron-and-kanban-governance.md`](docs/cron-and-kanban-governance.md) | Quiet maintenance and exception routing |
| [`docs/reproduction-checklist.md`](docs/reproduction-checklist.md) | A practical adoption checklist |
| `scripts/` | Audits, wake gates, steward, and transactional editor |
| `examples/` | A small safe Hermes home for tests and demos |

## Validate before you adapt

```bash
python3 -m unittest discover -s tests -p 'test_*.py' -v
python3 tests/validate_repo.py
```

The tests cover quiet no-op behavior, content-change wakes, exact acknowledgments, malformed-state failure, transactional rollback, provenance protection, and output redaction. The repository validator also scans files for obvious private or secret-like material.

---

Built for people who want their [Hermes Agent](https://hermes-agent.nousresearch.com/docs) setup to stay understandable after the first exciting week.
