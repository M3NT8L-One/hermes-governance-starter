# Architecture

This starter implements governance as a small control plane around Hermes Agent.

## Components

```text
Hermes Agent
  ├─ Active memory              small, behavior-shaping facts
  ├─ Structured facts           durable facts/entities if enabled
  ├─ Wiki/docs                  source-backed long-form knowledge
  ├─ Skills                     reusable workflows and procedures
  ├─ Reports                    temporary evidence and run outputs
  ├─ Crons                      quiet scheduled audits/watchdogs
  └─ Kanban boards              durable remediation and review queue
```

## Why split the surfaces?

Agents use context as instructions. If every note, log, one-off result, and workflow lands in the same memory pool, old context eventually becomes bad guidance.

The governance split keeps each surface honest:

| Surface | Job | Should not contain |
|---|---|---|
| Active memory | Small stable facts and preferences | long procedures, run logs, temporary task status |
| Wiki/docs | Source-backed durable knowledge | secrets, raw noisy logs, one-off TODOs |
| Skills | Reusable action procedures | stale project status, user private facts |
| Reports | Temporary audit/run evidence | behavior-shaping instructions |
| Crons | Scheduled checks and wake gates | broad mutation authority by default |
| Kanban | Durable remediation/review trail | hidden unreviewed changes |

## Governance loop

```text
read-only audit -> summary report -> wake gate -> Kanban card -> fix -> review -> verification -> close
```

The audit can be deterministic and cheap. The triage/review can be model-assisted, but it should consume evidence and write down its decisions.

## Recommended safety posture

- Make audits read-only by default.
- Make cron success quiet.
- Escalate only on meaningful drift or repeated failures.
- Keep mutation jobs scoped and reversible.
- Route medium/high-risk findings through reviewer cards.
- Do not store credentials in memory, wiki, reports, or cards.
- Do not treat retrieved memory as permission for external side effects.
