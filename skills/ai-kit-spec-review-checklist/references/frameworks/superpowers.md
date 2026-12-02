---
id: superpowers
display_name: Superpowers (obra/superpowers)
source_url: https://github.com/obra/superpowers
last_updated: 2026-12-01
version_pinned: null
detection_signals:
  - "docs/superpowers/specs/*.md"
  - "docs/superpowers/plans/*.md"
root_globs: ["docs/superpowers/"]
unit_of_work: feature-folder
doc_types:
  - { glob: "docs/superpowers/specs/*-design.md", archetype: design, fused: [intent, requirements, design], required: true }
  - { glob: "docs/superpowers/plans/*.md",        archetype: plan,   required: true }
lifecycle_order: [design, plan]
requirement_syntax: freeform
acceptance_criteria_format: none
task_checkbox_format: "- [ ] **Step N: ...**"
parallel_task_marker: null
ambiguity_markers: []
delta_model: false
filename_date_prefix: true
revise_protocol:
  mode: native_command
  routes:
    - archetype: design
      invoke: "skill:superpowers:brainstorming"
      command: "Re-run the brainstorming skill on this design doc, addressing the review findings"
      validate: null
      notes: "The design doc (intent+requirements+design fusion) is authored by brainstorming;
        revise it there so its structure and house style stay intact rather than hand-editing
        with the generic fixer."
    - archetype: plan
      invoke: "skill:superpowers:writing-plans"
      command: "Re-run the writing-plans skill on this plan, addressing the review findings"
      validate: null
      notes: "Plans are authored by writing-plans; regenerate the plan addressing findings so the
        bite-sized TDD step structure and exact-paths discipline are preserved."
---
# Superpowers — reviewer profile

Two-doc model from the `brainstorming` (→ design) and `writing-plans` (→ plan) skills.
Despite the folder name, `specs/` holds **design** docs (intent + architecture; `*-design.md`),
and `plans/` holds **implementation plans**. Filenames are `YYYY-MM-DD-`-prefixed.

Review notes:
- The design doc fuses intent+requirements+design — apply all three checklists, but do NOT
  demand exact file paths/code there (that's plan-level).
- Plans are written for an engineer who has not seen this codebase or this spec: exact file
  paths, bite-sized steps (`- [ ] **Step N**`), frequent commits. Per step type (upstream
  `skills/writing-plans/SKILL.md` on `main`, checked 2026-12-01): a code step gives the exact
  signature (name, parameters, return type), the file it lives in and the values the spec pins,
  and the implementer writes the body; a body appears only for an algorithm the signature and
  tests do not determine, or for exact copy the spec fixes. A test step gives the test's name
  and assertions as code with the spec's exact values. A verification step gives the command and
  the output that means it passed. A step the implementer cannot turn into exactly one
  reasonable thing ("handle errors appropriately") is HIGH; a code step with no body is not a
  defect when the signature and tests settle it.
- This is the framework the bundled checklists were originally written for.
