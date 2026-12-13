---
id: kiro
display_name: Kiro (AWS)
source_url: https://kiro.dev/
last_updated: 2026-12-02
version_pinned: null
detection_signals:
  - ".kiro/specs/*/requirements.md"
  - ".kiro/steering/"
root_globs: [".kiro/"]
unit_of_work: feature-folder
doc_types:
  - { glob: ".kiro/specs/*/requirements.md", archetype: requirements, required: true }
  - { glob: ".kiro/specs/*/design.md",       archetype: design,       required: true }
  - { glob: ".kiro/specs/*/tasks.md",        archetype: plan,         required: true }
  - { glob: ".kiro/steering/*.md",           archetype: constitution, required: false }
lifecycle_order: [requirements, design, plan]
requirement_syntax: ears
acceptance_criteria_format: ears
task_checkbox_format: "- [ ] <desc>"
parallel_task_marker: null
ambiguity_markers: []
delta_model: false
filename_date_prefix: false
---
# Kiro — reviewer profile

Three-file triad per feature: `requirements.md`, `design.md`, `tasks.md`. Kiro documents two
feature-spec workflows (https://kiro.dev/docs/specs/feature-specs/, checked 2026-12-02):
Requirements-First ("Flow: Requirements → Design → Tasks") and Design-First ("Flow: Design →
Requirements → Tasks"); the default is a Kiro setting, and the page names no file or front
matter that records it. `lifecycle_order` above is the Requirements-First order. Use it for
prerequisite checks only when the caller says the spec is Requirements-First; otherwise review
each document at its own archetype and never report an absent upstream document as a gap (a
design with no `requirements.md` yet is a normal Design-First state).
`steering/` holds always-on project guidance (read as context).

Review notes:
- Requirements use **EARS** (Easy Approach to Requirements Syntax). Valid shapes:
  "WHEN <trigger>, the system SHALL <response>"; "WHILE <state>, the system SHALL <response>";
  "IF <condition>, THEN the system SHALL <response>"; ubiquitous "The system SHALL <response>".
  A requirement that isn't in an EARS shape, or that bundles multiple behaviors into one
  SHALL, is a requirements-checklist finding. Each should be individually testable.
- `design.md` is expected to carry data-flow diagrams, interfaces (e.g. TypeScript), DB
  schemas, and API endpoints — a design missing the data flow / interface contracts is one
  HIGH finding by default. A missing TypeScript interface, schema or endpoint of a component
  that finding already covers stays inside it, not a second finding; a missing one for a
  different component is its own finding.
- Kiro is closed-source; treat paths as best-available and verify against the project.
