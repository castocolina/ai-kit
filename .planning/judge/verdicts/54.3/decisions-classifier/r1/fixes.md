# Review fixes — decisions-classifier, round 1

- D3-1: Point the consent step to the reference's Red Flags.
- D6-1: Define the skill directory before use and quote probe and consent script paths; update the path assertion.
- D8-1: Route both consent-required forms before generic unavailable fallback; add a regression assertion for the ordering.
- D8-2: Replace obsolete Codex gap guidance with locally verified dist host selection and destinations, distinguish historical legacy links, and retain the unverified host-discovery caveat; update the host assertions.

The judge digest is stale by design until the next judge loop, per AGENTS.md. No fresh judge loop was run under the policy for three or fewer high-severity findings. The 275 classifier tests and 101 config/cross-AI tests passed.

Logical commit subject: `Resolve consent routing and installation guidance after review`

Identify the fix commit by its tracked record:

```bash
git log -1 --format='%H %s' -- .planning/judge/verdicts/54.3/decisions-classifier/r1/fixes.md
```
