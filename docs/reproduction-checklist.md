# Reproduction Checklist

Use this checklist when another operator or agent recreates the governance setup from this repository.

## Minimum viable setup

- [ ] Clone this repository.
- [ ] Run `python3 -m unittest discover -s tests -p 'test_*.py' -v`.
- [ ] Run `python3 tests/validate_repo.py`.
- [ ] Run read-only audits against `examples/sample-hermes-home`.
- [ ] Review generated reports before sharing them.
- [ ] Adapt memory, skill, and profile policies to the local environment.
- [ ] Keep credentials, sessions, databases, caches, reports, receipts, and runtime state out of source control.

## Skill stewardship

- [ ] Review the default watched and ignored paths.
- [ ] Bootstrap one content manifest baseline.
- [ ] Configure exactly one recurring owner for the skill surface.
- [ ] Confirm no-op checks return `wakeAgent: false`.
- [ ] Confirm usage/report/cache changes do not change the digest.
- [ ] Confirm a stable source change wakes once.
- [ ] Confirm acknowledgment rejects a stale or replacement digest.
- [ ] Disable recursive post-turn memory/skill review in the governance prompt.
- [ ] Keep broad ecology analysis advisory rather than a second mutation owner.

## Mutation safety

- [ ] Load and bind every proposal to an exact source revision.
- [ ] Reject path escapes and symlinked mutation targets.
- [ ] Protect bundled, upstream, generated, and unknown provenance.
- [ ] Validate before apply and verify the post-write digest.
- [ ] Create a private backup before mutation.
- [ ] Confirm receipt-write failure rolls back the source.
- [ ] Confirm manual rollback is hash-guarded.
- [ ] Confirm receipts are content-free and path-redacted by default.

## Cron and Kanban

- [ ] Disable overlapping skill audit/watchdog/maintenance schedules first.
- [ ] Make retired scheduler entrypoints exit `0` with schema `hermes.retired_entrypoint.v1`, `retired: true`, and `wakeAgent: false` on stdout.
- [ ] Use Kanban only for durable multi-step work or human decisions.
- [ ] Keep card drafting opt-in.
- [ ] Treat malformed reports or state as fail-closed wake conditions.

## Publication

- [ ] Exclude private paths, credentials, endpoints, account identifiers, remotes, routes, models, and board/profile/session/cron IDs.
- [ ] Exclude generated reports, receipts, archives, state, databases, and operator data.
- [ ] Inspect only the exact staged diff intended for publication.
- [ ] Record its SHA-256 fingerprint before independent review.
- [ ] Invalidate the review after any edit or restage.
- [ ] Publish only after the repository's own tests and validation pass.
