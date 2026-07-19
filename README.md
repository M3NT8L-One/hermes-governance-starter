# Hermes Governance Starter

A sanitized starter kit for building lean governance loops around a Hermes Agent environment.

This repository is intentionally generic. It demonstrates durable patterns without shipping private memories, profile state, sessions, credentials, local databases, routes, board IDs, model policy, or organization-specific authority.

## What this gives you

- **Memory governance**: keep durable knowledge small, scoped, current, and source-backed.
- **Skill governance**: one content-driven steward, exact-digest review, provenance-aware transactional edits, and quiet no-op checks.
- **Cron governance**: deterministic gates that wake reasoning only when evidence needs attention.
- **Kanban governance**: an exception queue for genuine multi-step remediation and human decisions—not automatic card spam.

Crystal living-context governance is intentionally maintained in the separate [Crystal Governance Starter](https://github.com/M3NT8L-One/crystal-governance-starter), so this repository stays focused on Hermes memory, skills, cron, and Kanban control-plane patterns.

## Mental model

```text
Memory       = durable knowledge and preferences
Skills       = reusable action procedures
Wiki/docs    = source-backed long-form knowledge
Reports      = temporary evidence from audits and runs
Crons        = quiet checks and change-driven wake gates
Kanban       = durable exception/remediation queue
Governance   = placement, hygiene, scope, review, cleanup
```

The goal is controlled context: small active memory, clean reusable skills, source-backed docs, quiet maintenance, and reviewed fixes.

## Repository layout

```text
docs/             Architecture, setup, and operating model
policies/         Generic placement, profile, and skill policies
scripts/          Audits, wake gates, skill steward, and transactional editor
cron/             Example Hermes cron job definitions/prompts
kanban/           Board patterns and card templates
skills/           Starter Hermes skills for governance workflows
examples/         Tiny safe example tree for testing
.github/          CI validation workflow
```

## Quick start

Requires Python 3.10 or newer. No third-party Python packages are required.

```bash
git clone https://github.com/M3NT8L-One/hermes-governance-starter.git
cd hermes-governance-starter
python3 scripts/run_governance_checks.py \
  --root examples/sample-hermes-home \
  --out reports/demo
python3 -m unittest discover -s tests -p 'test_*.py' -v
python3 tests/validate_repo.py
```

You should see JSON and Markdown reports under `reports/demo/`. Card drafting is opt-in with `--seed-cards`. Review generated reports or drafts before sharing them; finding text can reflect local files. Absolute roots and report paths are redacted by default unless `--include-absolute-paths` is explicitly passed.

## Skill stewardship quick start

Bootstrap a content baseline:

```bash
python3 scripts/skill_steward.py --root . bootstrap
```

Check for a stable content change:

```bash
python3 scripts/skill_steward.py --root . check
```

After reviewing and validating the emitted exact digest:

```bash
python3 scripts/skill_steward.py --root . acknowledge \
  --digest 'sha256:EVENT_DIGEST' \
  --status clean \
  --evidence 'validator:pass'
```

Use `scripts/skill_edit.py` for exact-revision, validated, backup-first changes. See `docs/skill-governance.md`.

## Reproduce the pattern in your Hermes setup

1. Read `docs/setup-guide.md`.
2. Adapt the starter skills under `skills/devops/`.
3. Adapt the examples under `policies/`.
4. Run read-only checks against a small fixture first.
5. Bootstrap the skill steward only after reviewing its watched and ignored paths.
6. Configure exactly one recurring owner for the skill surface using `cron/skill-governance.example.yaml`.
7. Keep broad ecology analysis advisory and route only durable exceptions to Kanban.

## Safety defaults

This starter intentionally excludes:

- credentials, tokens, OAuth files, `.env`, and API keys
- sessions, logs, local databases, caches, and runtime state
- private memories and user profile content
- private paths, remotes, routes, board/profile/session/cron identifiers, and model configuration
- project-specific business rules or live authority
- permission to perform irreversible or external side effects

Governance should make agent systems safer and more maintainable. It should not become a back door for high-risk actions.

## Core patterns

### Memory and general governance

```text
read-only audit -> fail-closed wake gate -> evidence review -> optional remediation
```

### Skill governance

```text
content digest -> stable-change debounce -> deterministic validation
  -> one review -> exact-digest acknowledgment -> quiet no-op ticks
```

A skill wake may end cleanly without source mutation, generated refresh, or a new card. Mutations are exact-revision, provenance-aware, reversible, and receipt-backed.

## Validation

```bash
python3 -m unittest discover -s tests -p 'test_*.py' -v
python3 tests/validate_repo.py
```

The test suite exercises no-op suppression, content-change wake behavior, exact acknowledgment, generated-signal exclusion, fail-closed malformed state, transactional apply/rollback, provenance protection, and output redaction. The repository validator runs sample checks and scans for obvious private or secret-like material.
