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
  ├─ Crons                      quiet checks and change-driven wake gates
  └─ Kanban boards              durable exception/remediation queue
```

## Why split the surfaces?

Agents use context as instructions. If every note, log, one-off result, and workflow lands in the same memory pool, old context eventually becomes bad guidance.

| Surface | Job | Should not contain |
|---|---|---|
| Active memory | Small stable facts and preferences | long procedures, run logs, temporary task status |
| Wiki/docs | Source-backed durable knowledge | secrets, raw noisy logs, one-off TODOs |
| Skills | Reusable action procedures | stale project status, user private facts |
| Reports | Temporary audit/run evidence | behavior-shaping instructions |
| Crons | Scheduled checks and wake gates | duplicate ownership or broad mutation authority |
| Kanban | Durable exception/remediation trail | automatic low-value card churn |

## Two governance shapes

Memory and broad configuration drift can use a conventional evidence loop:

```text
read-only audit -> fail-closed wake gate -> evidence review -> optional remediation
```

Skill governance benefits from a content-driven owner because usage and generated state change frequently while source procedures change rarely:

```text
content manifest
  -> stable-change debounce
  -> deterministic validation
  -> one evidence-bound review
  -> exact-digest acknowledgment
  -> quiet no-op checks
```

Do not run both a recurring skill auditor and a recurring skill maintenance agent over the same surface. One steward owns detection and acknowledgment; advisory ecology analysis does not mutate or acknowledge.

## Skill mutation boundary

```text
load exact revision
  -> propose content
  -> validate scope/content/provenance
  -> backup
  -> atomic apply
  -> verify result digest
  -> content-free receipt
  -> optional hash-guarded rollback
```

Bundled, upstream, external, generated, and unknown-provenance sources are protected from local mutation. Fix the owned source or create a clearly owned overlay.

## Acceptance and backlog

Deterministic acceptance proves the declared contract. Advisory ecology findings may identify optional future improvements, but they must not silently convert a passing run into failure or create a second governance loop.

A clean steward outcome is valid:

```text
no source mutation + no generated refresh + no new card + exact digest acknowledged
```

## Recommended safety posture

- Keep audits deterministic and read-only by default.
- Keep success and generated churn quiet.
- Wake only on stable content changes or fail-closed errors.
- Bind review and acknowledgment to an exact digest.
- Keep mutations scoped, exact-revision, atomic, reversible, and receipt-backed.
- Protect provenance and symlink boundaries.
- Route only durable exceptions or human decisions to Kanban.
- Disable recursive post-turn memory/skill review inside governance jobs.
- Never store credentials in memory, wiki, reports, receipts, or cards.
- Never treat retrieved memory as permission for external side effects.
