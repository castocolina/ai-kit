# Review fixes

- **D8-1:** Route standalone config questions to the relevant reference and stop before the wizard; retain the migrate-only report and setup/check routes. Added a flow-text regression.
- **D8-2:** Preserve an unreadable catalog, skip catalog-dependent work, and offer only a session-default roster without `--catalog-path`, or stop. Updated the roster guidance and added a catalog-text regression.
- **D8-3:** Quote project roots, catalog paths and owner-entered values in executable samples; require shell-escaping substituted values.

The round digest is stale by design until the next judge loop. No fresh judge loop was run under the policy for three or fewer high-severity findings. The 275 classifier tests and 101 config/cross-AI tests passed.

Logical commit subject: `Resolve consent routing and installation guidance after review`

Identify the fix commit by its tracked record:

```sh
git log -1 --format='%H %s' -- .planning/judge/verdicts/54.3/ai-kit-spec-config/r1/fixes.md
```
