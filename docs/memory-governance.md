# Memory Governance

Memory governance decides what deserves durable recall and where it belongs.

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
| Secrets/API keys/passwords | nowhere in memory or reports |

## Audit checks

The starter memory audit checks for:

- oversized memory files
- duplicate memory lines
- stale-language patterns such as "currently", "today", "temporary", or dated run notes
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
