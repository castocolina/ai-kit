# Phase 9: Y — Specification

## Requirements

1. **Parse rows**.
   - Target: an empty list yields no rows.

2. **Write cache**.
   - Target: two concurrent writers leave one intact file.

## Edge Coverage

| Category | Requirement | Status | Resolution / Reason |
|----------|-------------|--------|---------------------|
| empty | R1 | ✅ covered | Empty input yields [] |
| boundary | R1 | TBD |  |
| concurrency | R2 | 🧪 backstop |  |
| ordering | R2 | ⛔ dismissed | One writer per process by design |
| encoding | R2 | 🧪 backstop | A fixture test pins UTF-8 round trips |
| adjacency | R2 | not covered | still open |
| unclassified | R2 | ⚠ UNRESOLVED | Is a partial write retried? |

## Prohibitions (must-NOT)
