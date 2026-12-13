---
id: bmad
display_name: BMAD-METHOD
source_url: https://github.com/bmad-code-org/BMAD-METHOD
last_updated: 2026-12-01
version_pinned: null
detection_signals:
  - "_bmad/"
  - "_bmad-output/"
  - "docs/prd.md"
  - "bmad-modules.yaml"
  - ".bmad-core/"
root_globs: ["_bmad-output/", "docs/"]
unit_of_work: story
doc_types:
  - { glob: "_bmad-output/**/tickets/story-*-plan.md", archetype: plan,     required: false }
  - { glob: "_bmad-output/**/tickets/story-*.md",      archetype: requirements, required: false }
  - { glob: "_bmad-output/**/prd-*/*.md",              archetype: requirements, fused: [intent, requirements], required: false }
  - { glob: "_bmad-output/**/arch-*/*.md",             archetype: design,   required: false }
  - { glob: "docs/brief.md",          archetype: intent,       required: false }
  - { glob: "docs/project-brief.md",  archetype: intent,       required: false }
  - { glob: "docs/prd.md",            archetype: requirements, fused: [intent, requirements], required: true }
  - { glob: "docs/architecture.md",   archetype: design,       required: true }
  - { glob: "docs/epics/**/*.md",     archetype: plan,         required: false }
  - { glob: "docs/stories/**/*.md",   archetype: plan,         required: false }
lifecycle_order: [intent, requirements, design, plan]
requirement_syntax: user-story
acceptance_criteria_format: gwt
task_checkbox_format: "- [ ] <desc>"
parallel_task_marker: null
ambiguity_markers: []
delta_model: false
filename_date_prefix: false
---
# BMAD-METHOD — reviewer profile

PRD-centric (not a `spec.md` model). Planning docs (`prd.md`, `architecture.md`) are
**sharded** into per-epic and per-story files; story files are self-contained context
bundles (rationale, constraints, tests, links back to PRD/architecture).

Review notes:
- The `prd.md` fuses intent+requirements (FRs, NFRs, epics, draft stories) — apply both
  checklists.
- **Pre-v7 story files** (`docs/stories/`) are the executable unit — review them as `plan` archetype: they must embed
  enough context (acceptance criteria, constraints, test notes, source links) to be built
  without re-reading the whole PRD. A story that just restates a title is a finding.
- **BMad v7** (README "BMad Method v7", docs.bmad-method.org install, ticket-tree and
  configuration pages, checked 2026-12-01): setup writes `_bmad/`; planning documents and
  tickets live under the output folder, `_bmad-output/` by default (`core.output_folder` can move
  it: when it is set, match the globs against that folder instead). The ticket tree is
  `{output_folder}/{active_initiative}` with `program-`, `initiative-` and `epic-<slug>/`
  levels, each with a `tickets/` folder of `story-<slug>.md` leaves and a per-story build plan
  `story-<slug>-plan.md`; a refined story carries Given/When/Then acceptance criteria and
  `refined: true`. The PRD run folder is `prd-<slug>/` and architecture lives in `arch-*`
  folders; their file names are not stated, so the globs match any `.md` inside. Review a story
  leaf as requirements and its build plan as plan.
- **Version drift**: the `docs/` globs and the `bmad-modules.yaml`/`.bmad-core/` markers are
  the pre-v7 layout (v4 to v6). Verify the installed version's paths before hard-relying on
  these globs; bump `version_pinned` if you detect a specific version.
