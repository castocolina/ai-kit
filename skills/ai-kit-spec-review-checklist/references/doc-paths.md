# Document paths per profile (fallback detection)

Read this table in the fallback branch only (no `FRAMEWORK_PROFILE_PATH` from the caller). Each
row lists one profile's `doc_types` globs, in its frontmatter's order, with the archetype each
glob assigns. Match the document's path relative to the codebase root the caller gave you (with
none, the current working directory), and count a row only when one of that profile's markers
(SKILL.md's marker table, its `detection_signals`) matches the path or exists under the root:
the globs are broader than the markers (`specs/*/spec.md`, `docs/architecture.md`), so a generic
repository's `docs/architecture.md` stays generic. A counted match picks that profile and
assigns an archetype only to documents without an explicit archetype. An explicit `ARCHETYPE`
wins over the glob, per document. The match beats every other marker; inside a row the first
matching glob wins (a BMad
`story-*-plan.md` is a plan, not a story); when globs of two counted profiles match, the earlier
row wins (the same order as the marker table). `constitution` and `state` documents are
context, never review targets.

The orchestrator's Step 0.5 detects by `detection_signals` too. `ai-kit-spec-execute`'s own
detector (`detect_framework.py`) checks GSD before superpowers, so in a repository holding both
markers the two skills can name different frameworks; this table's order is the reviewer's.

| Profile | Document paths |
|---|---|
| `superpowers` | `docs/superpowers/specs/*-design.md` design (fused: intent, requirements, design); `docs/superpowers/plans/*.md` plan |
| `openspec` | `openspec/changes/*/proposal.md` intent; `openspec/changes/*/design.md` design; `openspec/changes/*/specs/**/spec.md` requirements; `openspec/changes/*/tasks.md` plan; `openspec/specs/**/spec.md` requirements |
| `spec-kit` | `.specify/memory/constitution.md` constitution; `specs/*/spec.md` requirements (fused: intent, requirements); `specs/*/plan.md` design; `specs/*/research.md` design; `specs/*/data-model.md` design; `specs/*/contracts/**` design; `specs/*/tasks.md` plan |
| `kiro` | `.kiro/specs/*/requirements.md` requirements; `.kiro/specs/*/design.md` design; `.kiro/specs/*/tasks.md` plan; `.kiro/steering/*.md` constitution |
| `bmad` | `_bmad-output/**/tickets/story-*-plan.md` plan; `_bmad-output/**/tickets/story-*.md` requirements; `_bmad-output/**/prd-*/*.md` requirements (fused: intent, requirements); `_bmad-output/**/arch-*/*.md` design; `docs/brief.md` intent; `docs/project-brief.md` intent; `docs/prd.md` requirements (fused: intent, requirements); `docs/architecture.md` design; `docs/epics/**/*.md` plan; `docs/stories/**/*.md` plan |
| `gsd` | `.planning/PROJECT.md` intent; `.planning/REQUIREMENTS.md` requirements; `.planning/ROADMAP.md` design; `.planning/research/*.md` design; `.planning/phases/**/*-CONTEXT.md` intent; `.planning/phases/**/*-RESEARCH.md` design; `.planning/phases/**/*-PATTERNS.md` design; `.planning/phases/**/*-UI-SPEC.md` design; `.planning/phases/**/*-DISCUSSION-LOG.md` state; `.planning/phases/**/*-VERIFICATION.md` state; `.planning/**/*PLAN.md` plan; `.planning/**/*SUMMARY.md` state; `.planning/STATE.md` state |

`*` matches within one path segment and `**` across segments. GSD globs are case-exact
(`*PLAN.md` does not match `plan.md`). After a match, read only that profile's file, as SKILL.md
says.
