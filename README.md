# Hermes Governance Starter

A sanitized starter kit for building governance loops around a Hermes Agent environment.

This repo is intentionally generic. It shows the pattern without shipping private memories, profile state, sessions, credentials, or organization-specific rules.

## What this gives you

- **Memory governance**: keep durable knowledge small, scoped, current, and source-backed.
- **Skill governance**: keep reusable procedures clean, validated, deduplicated, and maintained.
- **Cron governance**: run quiet scheduled audits and wake a review loop only when something needs work.
- **Kanban governance**: turn audit findings into durable cards with risk classification, reviewer gates, and evidence.

## Mental model

```text
Memory       = durable knowledge and preferences
Skills       = reusable action procedures
Wiki/docs    = source-backed long-form knowledge
Reports      = temporary evidence from audits and runs
Crons        = quiet scheduled audits and watchdogs
Kanban       = durable remediation queue and review trail
Governance   = placement, hygiene, scope, review, cleanup
```

The goal is not one giant agent brain that remembers everything.

The goal is controlled context: small active memory, clean reusable skills, source-backed docs, quiet maintenance loops, and reviewed fixes.

## Repository layout

```text
docs/             Architecture and operating model
policies/         Example placement, stale-pattern, and skill policy files
scripts/          Generic governance audit and triage scripts
cron/             Example Hermes cron job definitions/prompts
kanban/           Board patterns and card templates
skills/           Starter Hermes skills for memory/skill governance
examples/         Tiny safe example wiki/memory/skill tree for testing
.github/          CI validation workflow
```

## Quick start

```bash
git clone https://github.com/M3NT8L-One/hermes-governance-starter.git
cd hermes-governance-starter
python3 scripts/run_governance_checks.py --root examples/sample-hermes-home --out reports/demo
```

You should see JSON and Markdown reports under `reports/demo/`.

## Using with a real Hermes home

Do **not** point this at a real Hermes home until you understand what it reads and writes. The included audit scripts are read-only except for their output directory.

```bash
python3 scripts/run_governance_checks.py \
  --root ~/.hermes \
  --out ~/.hermes/reports/governance-demo
```

Then wire the scripts into Hermes cron using the examples in `cron/`.

## Safety defaults

This starter intentionally excludes:

- credentials, tokens, OAuth files, `.env`, API keys
- sessions, logs, local databases, caches, and runtime state
- private memories or user profile content
- project-specific business rules
- any authority to perform irreversible or external side effects

Governance should make agent systems safer and more maintainable. It should not become a back door for high-risk actions.

## Core pattern

1. A cron runs a deterministic read-only audit.
2. If clean, it stays silent.
3. If findings exceed a threshold, a wake-gated triage job summarizes them.
4. Triage creates or routes Kanban cards.
5. Cards are inspected, fixed, reviewed, verified, and closed with evidence.
6. Durable memory and skills stay small because reports, logs, and temporary findings do not get promoted by accident.

See `docs/architecture.md` for the full setup.
