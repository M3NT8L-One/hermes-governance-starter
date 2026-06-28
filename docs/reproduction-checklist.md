# Reproduction Checklist

Use this checklist when another agent is asked to recreate the governance setup from this repo.

## Minimum viable setup

- [ ] Clone this repository.
- [ ] Run `python3 tests/validate_repo.py`.
- [ ] Read `docs/architecture.md` and `docs/setup-guide.md`.
- [ ] Install or adapt the three starter skills.
- [ ] Copy/adapt policy examples.
- [ ] Run audits against `examples/sample-hermes-home`.
- [ ] Run audits against a small non-sensitive local fixture.
- [ ] Wire a local-only deterministic audit cron.
- [ ] Wire a wake-gated triage cron.
- [ ] Create a governance Kanban board or equivalent durable queue.
- [ ] Add reviewer gates for medium/high-risk fixes.

## Acceptance criteria

- [ ] Clean cron runs stay quiet.
- [ ] High-risk findings wake triage.
- [ ] Medium/high findings become cards or reviewed proposals.
- [ ] Reports are written to a report directory, not durable memory.
- [ ] Skills remain procedures, not project-status dumps.
- [ ] Active memory remains compact and scoped.
- [ ] Credentials are excluded from memory, wiki, reports, and cards.
