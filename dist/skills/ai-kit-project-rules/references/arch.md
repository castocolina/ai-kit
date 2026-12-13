# Architecture-test assessment

After the root trust gate, use `python3 <skill>/ai-kit-project-rules.py check arch <repo>` and `python3 <skill>/ai-kit-project-rules.py remediate arch <repo>`. These report whether an architecture-shaped Make target exists, is reachable from `test`, and, when its backing file is discoverable, has statically inspectable Python AST behavior. A direct or transitive prerequisite or a recipe invocation can establish wiring. Apply only approved changes, then rerun the check and the trusted project test target.

The Python-only static inspection reads one backing file, follows one local name-resolution level, and cannot prove dynamic imports or cross-module dataflow. Advisory `reason` values are `not_discoverable`, `not_python`, `unparseable`, and `no_parse_call`; each means the relevant inspection is unverified, not clean. An advisory is not automatically applicable.

This checks wiring and selected form, not actual dependency direction, layers or architectural correctness. Review the project's architecture tests and their non-vacuity separately. The bundled historical tool suggestions include import-linter for Python, dependency-cruiser for Node/TypeScript and ArchUnit for Java; they are not live recommendations or dependency approvals. No canonical Go or Rust tool was established. Verify a tool and its suitability before recommending installation.

For approved CI/architecture scaffolding, review the actual [area workflow](area-workflow.md) and bundled [architecture checker asset](../assets/area-ci/check-arch.py); generated checks must be reviewed and exercised against real project requirements, not treated as proof by their existence.
