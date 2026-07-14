# Setup Guide

This guide is for an operator or agent reproducing the generic governance pattern in a Hermes Agent environment.

## 1. Separate the surfaces

```text
memory       small durable facts and preferences
wiki/docs    long source-backed explanations
skills       reusable procedures
reports      temporary evidence and audit outputs
crons        quiet checks and wake gates
kanban       durable exception/remediation trail
```

Do not begin by dumping everything into memory or by creating multiple agents that own the same maintenance surface.

## 2. Install starter skills

Adapt these examples for the local skill library:

```text
skills/devops/memory-governance-starter/
skills/devops/skill-governance-starter/
skills/devops/kanban-governance-starter/
```

Keep skills generic. Do not embed private memories, credentials, local sessions, generated receipts, or one-off status.

## 3. Adapt policy examples

Start with:

```text
policies/memory-governance/placement-rules.yaml
policies/memory-governance/stale-patterns.yaml
policies/skill-governance/skill-policy.yaml
policies/profile-governance/profile-map.example.yaml
```

Replace example profile topics with local policy. Keep high-risk authority out of memory and docs; real side effects still need the operator's own approval gates.

## 4. Run read-only checks locally

First use the sample fixture:

```bash
python3 scripts/run_governance_checks.py \
  --root examples/sample-hermes-home \
  --out reports/demo
```

Card drafting is off by default. Add `--seed-cards` only when qualifying findings should become durable work.

## 5. Bootstrap the skill steward

Review the default watched and ignored paths in `scripts/skill_steward.py`, then establish a baseline:

```bash
python3 scripts/skill_steward.py --root /path/to/hermes-home bootstrap
python3 scripts/skill_steward.py --root /path/to/hermes-home status
```

State and receipts default to ignored `state/` and `reports/` directories under the configured root. They contain no source content, and displayed paths are relative/redacted by default, but they are still local runtime artifacts.

## 6. Wire exactly one skill-governance job

Adapt `cron/skill-governance.example.yaml`.

- schedule the steward `check`
- consume its final `wakeAgent` JSON
- review only the emitted exact digest
- run deterministic validation before acknowledgment
- disable recursive post-turn memory/skill review
- acknowledge only the current reviewed digest
- do not add a second recurring audit/maintenance owner

Disable overlapping old jobs first. Copy and rename `scripts/retired_entrypoint.py` for migration compatibility. A tombstone must exit `0` and print schema `hermes.retired_entrypoint.v1` with `retired: true` and `wakeAgent: false` to stdout.

## 7. Use transactional skill edits

For locally owned source:

```bash
python3 scripts/skill_edit.py --root /path/to/hermes-home load --path skills/example/SKILL.md
python3 scripts/skill_edit.py --root /path/to/hermes-home propose \
  --path skills/example/SKILL.md \
  --revision 'sha256:LOADED_REVISION' \
  --content-file /tmp/revised-SKILL.md
python3 scripts/skill_edit.py --root /path/to/hermes-home apply --proposal-id PROPOSAL_ID
```

Do not locally mutate bundled, upstream, generated, unknown-provenance, symlinked, or out-of-root targets.

## 8. Route only durable exceptions through Kanban

A useful card has:

```yaml
risk: low|medium|high
target_surface: memory|skill|wiki|profile|cron|kanban
source_evidence: relative/path/to/report-or-receipt.json
requires_reviewer: true|false
verification_command: python3 tests/validate_repo.py
```

A clean skill review needs no card.

## 9. Verify before adoption or publication

1. Rerun targeted tests and deterministic validation.
2. Inspect source and runtime diffs separately.
3. Confirm receipts contain no source content or absolute paths.
4. Use independent review for material behavior changes.
5. Freeze and fingerprint the exact staged diff before publication review.
6. Any edit or restage invalidates the prior review.
7. Scan for private paths, credentials, IDs, routes, remotes, generated state, and organization-specific authority.
