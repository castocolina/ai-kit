# CI command-reuse assessment

After the root trust gate, use `python3 <skill>/ai-kit-project-rules.py check cicd <repo>` and `python3 <skill>/ai-kit-project-rules.py remediate cicd <repo>`. The check detects CI commands duplicating an existing single-tool Make target, hook, root package script or Gradle task. It does not assess the quality of those sources or create them. Findings propose reuse; review equivalent arguments, environment and behavior before applying an approved change.

The legacy command-reuse check reads root GitHub Actions workflows and root GitLab CI configs only; other platforms and nested workflows can yield an empty report without being checked. Separately, area previews enumerate bounded repository-local GitLab includes and report unsupported remote includes as unresolved; they do not fetch them or extend this check. For a match, the first available reuse surface wins: Make, pre-commit, package script, then Gradle. Package-runner selection follows root lockfile precedence pnpm, yarn, bun, then npm; Gradle uses the wrapper when present. Missing or unreadable source files contribute no candidates. Plugin-derived Gradle tasks use a fixed, potentially stale table; even a plugin name in a comment can count as evidence.

## Limits to review manually

- The indentation-aware text reader does not resolve YAML anchors, aliases, merge keys or GitLab `!reference`. GitLab includes are not followed, including local includes. GitHub `uses` actions and reusable workflows are not inspected.
- Expressions, matrix expansion, conditions, working directories and defaults are not evaluated. A command may be read even if it never runs, or missed if it is an expression.
- Only simple single-tool sources qualify. Aggregate or multi-segment commands, unrecognized identities, workspace package scripts and subproject Gradle files may be invisible. Pipelines after the first pipe, subshells and heredoc lines are not analyzed. An empty report is not a clean pipeline verdict.

For authorized delivery, inspect the [CI assets](../assets/area-ci/ci.md), [Make fragment](../assets/area-ci/ci.mk) and [CI checker](../assets/area-ci/check-ci.py); use [area workflow](area-workflow.md) to preview and approve proposals. Rerun the check and validate the actual pipeline or equivalent trusted project command; label unavailable CI execution unverified.
