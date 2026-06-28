# Cron and Kanban Governance

Crons and Kanban boards are the maintenance layer.

## Crons

Crons are quiet background auditors. They run on a schedule and check for drift:

- stale facts
- duplicate memory lines
- missing docs or indexes
- broken wiki links
- bloated or invalid skills
- profile or bundle coverage gaps
- repeated audit failures

Most runs should stay silent. Quiet success protects the live chat path.

A useful pattern is two cron jobs:

1. **Deterministic audit**: script-only, read-only, local report output.
2. **Wake-gated triage**: model-assisted review only when audit findings exceed a threshold.

## Kanban boards

Kanban is the durable remediation queue. It turns an audit finding into trackable work:

```text
finding -> inspect -> classify risk -> fix/propose fix -> review -> verify -> close
```

Use cards when:

- work has multiple steps
- a reviewer should approve it
- the fix may affect future agent behavior
- the work should survive session restarts
- evidence should be attached to the final state

## Cron vs Kanban

| Layer | Best at |
|---|---|
| Cron | noticing drift on a schedule |
| Triage gate | deciding whether a human/agent should wake up |
| Kanban | tracking remediation and review |
| Reviewer | preventing bad fixes from becoming new drift |
| Reports | proving what changed and why |

## Quiet-success policy

A governance system should not become notification spam. The default posture should be:

```text
clean run -> write local report, send nothing
advisory-only run -> write local report, usually send nothing
medium/high finding -> wake triage or create a card
repeated failure -> escalate with the report path and exact blocker
```
