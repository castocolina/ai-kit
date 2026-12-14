# 54.10 round 1 fixes

Fix commit subject: `Consolidate plan execution and migrate owned Superpowers installs`. The judged digest is stale by design until the next judge loop.

One native GPT-6.2-Sol medium judge was available after a successful ping; the deterministic count was two. There is no dual rating.

- `D8-1` — Resolve a bare filename to its unique plan path; otherwise return `unknown` rather than silently routing it.
- `D8-2` — Validate the pinned mode and required external CLI fields before writing files or reporting success. Invalid pins cannot dispatch; the wake guard requires fresh Restore success.
- `D5-1` — Identify both `host-config audit` and `Native status` as selective native section reads at their call sites.
- `D7-2` — Add a legacy-wake fixture and eval for obsolete shim paths, the pinned injection and objective, and stopping before a runner call on missing or mismatched state.
- `D7-3` — Add noninteractive usage and `--help` for both helpers while preserving positional calls and machine-readable success output.
- `D7-1` — Reduce the combined trigger suite to 24 representative queries: 12 positive and 12 negative, including legacy wake and routing coverage.
