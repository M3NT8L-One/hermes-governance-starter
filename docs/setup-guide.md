# Setup Guide

This guide is written for another agent or operator who wants to reproduce the governance pattern in a Hermes Agent environment.

## 1. Start with the separation of concerns

Do not begin by dumping everything into memory.

Use these lanes:

```text
memory       small durable facts and preferences
wiki/docs    long source-backed explanations
skills       reusable procedures
reports      temporary evidence and audit outputs
crons        scheduled checks and wake gates
kanban       durable remediation and review trail
```

## 2. Install starter skills

Copy the starter skill directories into your Hermes skill library, or use them as examples for local skills:

```text
skills/devops/memory-governance-starter/
skills/devops/skill-governance-starter/
skills/devops/kanban-governance-starter/
```

Keep skills generic. Do not embed private memories, credentials, local session logs, or one-off task status.

## 3. Adapt policy examples

Start with these files:

```text
policies/memory-governance/placement-rules.yaml
policies/memory-governance/stale-patterns.yaml
policies/skill-governance/skill-policy.yaml
policies/profile-governance/profile-map.example.yaml
```

Replace profile names, allowed topics, and forbidden topics with your own environment. Keep high-risk authority out of memory and docs; use explicit operator approval gates for real external side effects.

## 4. Run the read-only audit locally

First run against the sample fixture:

```bash
python3 scripts/run_governance_checks.py --root examples/sample-hermes-home --out reports/demo
```

Then run against a small copy of your own docs/skills before pointing at a full Hermes home.

## 5. Wire quiet cron jobs

Use the examples in `cron/` as templates:

- deterministic audit: script-only, local report output, quiet on success
- wake-gated triage: model-assisted, runs only when findings deserve attention

Keep routine success out of the main chat path.

## 6. Route findings through Kanban

Use Kanban for findings that need durable tracking, multi-step remediation, or review.

A useful governance card has:

```yaml
risk: low|medium|high
target_surface: memory|skill|wiki|profile|cron|kanban
source_report: path/to/audit.json
requires_reviewer: true|false
verification_command: python3 scripts/run_governance_checks.py ...
```

## 7. Verify before adopting changes

After any governance mutation:

1. Rerun the targeted audit.
2. Attach the report path or command output to the card.
3. Use an independent reviewer for medium/high-risk changes.
4. Review generated reports/card drafts before sharing them externally.
5. Keep temporary findings in reports, not durable memory.
