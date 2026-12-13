# Makefile assessment

After the root trust gate, use `python3 <skill>/ai-kit-project-rules.py check makefile <repo>` and `python3 <skill>/ai-kit-project-rules.py remediate makefile <repo>`. Checks and remediation payloads report only. Review `blocked` entries as research needed and `auto_apply: false` as advisory; neither authorizes an edit.

The check covers required project targets and `validate` chaining, single-tool targets and category aliases, recipe shape, help/default behavior, Docker build-before-up and shellcheck wiring. Category aliases are required only when a matching concrete target exists: `validate-format`, `validate-security`, `validate-lint`, `validate-duplicate`, and `validate-dead`. A hook without a matching target can appear here and in [pre-commit](precommit.md) for different reasons.

The Docker up/build check matches target names and Make prerequisites or recipe calls. An inline Compose `--build` without a build-shaped target does not satisfy this particular heuristic. Five or more shell scripts trigger the shellcheck target and pre-commit checks; CI reuse is assessed separately by [CI](cicd.md). Recipe-length and default/help detection are static heuristics. Suggested fast-before-slow ordering uses fixed tiers, not measured failure rates or timings, and is advisory.

Tooling recommendations can depend on a cold or stale stack cache. The unified wrapper has no cache-update command: leave blocked results pending unless separately researched with current, attributable evidence. Never invent a tool, version or installation approval.

For delivery review the [setup Make asset](../assets/area-setup/setup.mk), [testing guidance](../assets/area-testing/README.md), and [CI Make asset](../assets/area-ci/ci.mk); use [area workflow](area-workflow.md) to preview and approve actual project proposals. After approval, preserve existing targets and lockfile choices, rerun the domain check and run the affected trusted Make targets. An unrun target remains unverified.
