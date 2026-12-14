# Profile fields: what each one checks

Read this with any framework profile (SKILL.md, *Framework conventions*). The profile's own
review notes add the framework's details and sources; `references/frameworks/SCHEMA.md` is the
author's format reference, not needed for a review.

- `requirement_syntax`: `ears` → check WHEN/WHILE/IF…THEN + SHALL shapes, one behavior each;
  `rfc2119-shall` → SHALL/MUST/SHOULD/MAY present and used correctly; `user-story` → "As a…,
  I want…, so that…" + acceptance criteria; `freeform` → judge testability, no fixed shape.
- `acceptance_criteria_format`: `gwt` (Given/When/Then) or `ears` expected on requirements.
- `delta_model: true` (OpenSpec): delta specs use `## ADDED/MODIFIED/REMOVED/RENAMED
  Requirements`; follow the resolved profile's rules for target existence and ordering. OpenSpec
  accepts a REMOVED requirement already absent after early sync.
- `ambiguity_markers` (e.g. `[NEEDS CLARIFICATION]`): any left unresolved → HIGH.
- `parallel_task_marker` (e.g. `[P]`): verify marked tasks are truly independent.
- `constitution` docs present: a design/plan violating a stated constitutional gate → finding.
- Folder-name traps the profile notes (Spec Kit `plan.md` is *design*; superpowers `specs/`
  holds *design* docs) — classify by the profile, not the folder name.
- `doc_types[].fused`: a file whose glob carries `fused: [...]` is reviewed against each listed
  archetype's checklist.
