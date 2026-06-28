# Memory Governance

Memory governance decides what deserves durable recall and where it belongs.

The guiding rule is simple: memory should shape future behavior only when the fact is stable, scoped, and useful.

## Placement rules

| Content type | Destination |
|---|---|
| Stable user preference | active/user memory |
| Stable environment fact | active memory or structured fact store |
| Long explanation | wiki/docs |
| Source-backed entity record | wiki/docs or fact store |
| Procedure/workflow | skill |
| Conversation history | session search/transcripts |
| Temporary run output | report/artifact |
| Credentials/API keys/passwords | nowhere in memory or reports |

## Audit checks

The starter memory audit checks for:

- oversized memory files
- duplicate memory lines
- stale-language patterns such as `currently`, `today`, `temporary`, or dated run notes
- secret-looking strings
- missing wiki index files
- unresolved wiki links in Markdown docs

## Output contract

A memory audit writes:

```text
memory-governance-audit.json
memory-governance-summary.md
```

The JSON is machine-readable. The Markdown is for quick review or Kanban card context.

## Mutation rule

Treat the included audit scripts as evidence collectors. If a fix is needed, make the smallest scoped change and rerun the audit. Medium/high-risk changes should go through a reviewer gate before they become durable behavior.
