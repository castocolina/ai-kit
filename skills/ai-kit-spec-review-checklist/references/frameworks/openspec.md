---
id: openspec
display_name: OpenSpec (Fission-AI/OpenSpec)
source_url: https://github.com/Fission-AI/OpenSpec
last_updated: 2026-12-01
version_pinned: null
detection_signals:
  - "openspec/changes/*/proposal.md"
  - "openspec/specs/*/spec.md"
root_globs: ["openspec/"]
unit_of_work: change-folder
doc_types:
  - { glob: "openspec/changes/*/proposal.md",       archetype: intent,       required: true }
  - { glob: "openspec/changes/*/design.md",         archetype: design,       required: false }
  - { glob: "openspec/changes/*/specs/**/spec.md",  archetype: requirements, required: true }
  - { glob: "openspec/changes/*/tasks.md",          archetype: plan,         required: true }
  - { glob: "openspec/specs/**/spec.md",            archetype: requirements, required: true }
lifecycle_order: [intent, design, requirements, plan]
requirement_syntax: rfc2119-shall
acceptance_criteria_format: gwt
task_checkbox_format: "- [ ] N.N <desc>"
parallel_task_marker: null
ambiguity_markers: []
delta_model: true
filename_date_prefix: false
---
# OpenSpec — reviewer profile

Two-tier model: **stable specs** (`openspec/specs/<domain>/spec.md`, source of truth) vs
**change deltas** (`openspec/changes/<id>/…`). `design.md` is optional for trivial changes.

Review notes:
- Requirements use RFC-2119: `### Requirement: <Name>` + "The system SHALL/MUST/SHOULD…",
  scenarios as `#### Scenario:` with GIVEN/WHEN/THEN. Non-testable "should be fast" → HIGH.
- **Delta specs** use section headers `## ADDED Requirements`, `## MODIFIED Requirements`,
  `## REMOVED Requirements` and `## RENAMED Requirements`. A RENAMED entry is a `FROM:` line
  followed by its `TO:` line, each carrying `### Requirement: <name>`. Archive applies RENAMED
  before MODIFIED, so a MODIFIED entry names the new (TO) header; one naming the old FROM header
  is an error. Before calling a MODIFIED or REMOVED target missing, resolve a TO name back
  through its rename to the stable requirement. A RENAMED FROM must exist in the stable spec and
  its TO must not collide with an ADDED name. A delta that edits a requirement without the right
  header, or whose MODIFIED or REMOVED target (after that resolution) matches no requirement in
  the stable spec, is a defect: archive refuses a delta that conflicts with the main specs.
- Sources, checked 2026-12-01 on the repository's `main` branch:
  `src/core/validation/validator.ts` and `src/core/parsers/requirement-blocks.ts` (the four
  section titles, the FROM/TO format, "MODIFIED references old name from RENAMED. Use new
  header"), and `docs/concepts.md` ("The system SHALL ..." and "The system MUST ...", SHALL/MUST
  as RFC 2119 strength). The repository's `docs/` README calls those pages legacy, so check the
  validator when the two disagree.
- Implementation detail belongs in `design.md`/`tasks.md`, **never** in `spec.md` — leaking
  impl detail into a spec is a real finding here.
- Tasks are hierarchical `- [ ] 1.1`.
