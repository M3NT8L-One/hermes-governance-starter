# Skill Governance

Skill governance keeps reusable agent procedures maintainable without turning maintenance into a second agent system.

A skill should be a durable workflow, not a dump of session history.

## Durable architecture

Use one change-driven steward as the recurring owner:

```text
content manifest
  -> stable-change debounce
  -> deterministic validation summary
  -> one evidence-bound review
  -> exact-digest acknowledgment
  -> quiet no-op checks until content changes again
```

Do not run a recurring audit job plus a separate recurring maintenance job over the same skill surface. That creates duplicate ownership, duplicate notifications, and recursive governance. Periodic memory governance can remain separate; skill governance should be event-driven.

## What belongs in a skill

- When to use and not use the workflow
- Exact commands or tool sequences
- Inputs, outputs, and acceptance criteria
- Pitfalls learned from real failures
- Verification checklist
- Links to longer references when detail is needed

## What does not belong in a skill

- Credentials or secret-like values
- One-off task status or session history
- Private memories or operator state
- Long raw logs and generated receipts
- Stale implementation history
- Project-specific authority that belongs in project docs

## Content-only change detection

The included `scripts/skill_steward.py` hashes durable skill-governance content, including skills, skill policy, and the governance scripts themselves. It deliberately excludes:

- usage counters and prompt snapshots
- reports, receipts, logs, and runtime state
- archives, backups, caches, sessions, and bytecode
- bundle metadata such as `.bundled_manifest`

This prevents normal reads and generated evidence from waking governance.

Bootstrap the baseline once:

```bash
python3 scripts/skill_steward.py --root . bootstrap
```

Run the quiet check from the sole scheduled job:

```bash
python3 scripts/skill_steward.py --root . check \
  --debounce-seconds 600 \
  --retry-seconds 21600
```

The last stdout object always contains `wakeAgent`. A clean check, an unstable change, or a recently emitted unacknowledged digest returns `wakeAgent: false`. A stable content change or steward failure returns `wakeAgent: true`.

After reviewing and validating the exact event digest, acknowledge it:

```bash
python3 scripts/skill_steward.py --root . acknowledge \
  --digest 'sha256:EVENT_DIGEST' \
  --status clean \
  --evidence 'validator:pass'
```

Acknowledgment fails if the governed content changed during review. Review the replacement digest instead of silently accepting it.

## Audit checks

The deterministic starter audit checks for:

- invalid or missing `SKILL.md` frontmatter
- duplicate skill names
- missing `When to Use`, `Common Pitfalls`, or `Verification Checklist`
- oversized skill routers that should move details to references
- secret-looking strings and private absolute paths

Treat audit findings as evidence, not automatic edit instructions. A clean validator run proves policy compliance; it does not prove that every optional enhancement has been implemented.

## Transactional mutation

Use `scripts/skill_edit.py` for behavior-changing source edits:

```text
load exact revision -> propose -> validate -> apply -> receipt -> optional rollback
```

Example:

```bash
python3 scripts/skill_edit.py --root . load \
  --path skills/devops/example/SKILL.md

python3 scripts/skill_edit.py --root . propose \
  --path skills/devops/example/SKILL.md \
  --revision 'sha256:LOADED_REVISION' \
  --content-file /tmp/revised-SKILL.md

python3 scripts/skill_edit.py --root . apply \
  --proposal-id PROPOSAL_ID
```

The editor:

- requires an exact base revision
- rejects path escapes and symlinked mutation targets
- validates proposed content before writing
- protects bundled/upstream provenance from local mutation
- writes a private backup before apply
- verifies the post-write digest
- rolls back automatically if apply receipt creation fails
- emits content-free receipts with relative paths by default
- restores only when the current revision still matches the apply receipt

Runtime proposals, backups, state, and receipts belong under ignored `state/` and `reports/` paths. Do not commit them.

## Provenance-aware ownership

Not every discovered skill is locally editable.

- **Local source**: patch transactionally and verify.
- **Bundled/upstream source**: fix upstream or create a clearly owned local overlay.
- **Generated copy**: change the generator, not the generated file.
- **Unknown provenance**: stop mutation until ownership is known.

The starter editor treats `.bundled_manifest`, generated markers, and explicit bundled/external/upstream/generated/unknown frontmatter as protected provenance. Unmarked skills under the configured root's canonical `skills/` tree (or `profiles/*/skills/`) are local; unmarked skills elsewhere are unknown and protected.

## Review and ecology

A steward review should inspect the changed digest for:

1. frontmatter, links, references, and validator compliance
2. duplication, overlap, stale commands, and placement
3. prompt/context cost and router-versus-reference balance
4. provenance and allowed mutation scope
5. whether a code/policy fix is better than more prose

Broad ecology analysis is advisory. It may recommend consolidation, retirement, or placement changes, but it should not become a second recurring mutation owner. Route only genuine multi-step or human-decision work to Kanban.

## Clean-by-default outcome

A wake does not require a mutation. `clean` is a valid acknowledgment when evidence shows no source change is needed. Prefer:

```text
no source mutation
no generated refresh
no new card
exact digest acknowledged with evidence
```

over creating cleanup work for its own sake.

## Retiring overlapping entrypoints

When replacing old governance jobs:

1. Disable duplicate schedules first.
2. Keep one owner for the governed surface.
3. Replace callable legacy scripts with an explicit tombstone during migration. Copy and rename `scripts/retired_entrypoint.py` rather than leaving a failing stub.
4. A scheduler-compatible tombstone should exit `0` and print one stdout JSON object with schema `hermes.retired_entrypoint.v1`, `retired: true`, and `wakeAgent: false`.
5. Remove the tombstone only after all callers are gone.

A nonzero exit or stderr-only notice is not a quiet retirement contract; many schedulers treat it as failure.

## Publication hygiene

Before publishing governance changes, inspect the exact staged diff and scan for:

- usernames and absolute home paths
- credentials, tokens, endpoints, account identifiers, and private remotes
- session, profile, board, route, model, or cron identifiers
- generated reports, receipts, archives, state, and databases
- organization-specific authority or operator decisions

Freeze and fingerprint the staged diff before independent review. Any edit or restage invalidates that review.
