# Replay fixes

- D8-1: Preserve the approved outer launch context, sandbox and settings across hard-tier replays; recheck gates and capture new evidence.
- D8-2: Select and verify an explicit scratch parent for every launch example.
- Logical commit subject: `Preserve replay boundaries and explicit review choices`
- Git lookup: `git log -1 --format='%H %s' -- .planning/judge/verdicts/54.2/ai-kit-cross-ai/r1/fixes.md`
- The judge digest is stale by design until the next judge loop.
