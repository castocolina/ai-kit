# Unusual inputs and failed writes

Read this when the report or the prompt has a shape that SKILL.md's steps do not name, or when a write cannot be
undone. Each case keeps SKILL.md's rules: the Status rule, the all-or-nothing rule and the Fix Summary template.

| Case | What to do |
|---|---|
| A finding bullet with no severity heading above it (the orchestrator copies one route's findings into its own report file) | Treat it as HIGH: address or escalate it, never skip or defer it. |
| `### Non-blocking notes` (plain `- <text>` bullets, not the finding shape) | They are not findings: make no edit for them and do not list them in the Fix Summary. |
| An `### Status: Approved` or `Approved (partial)` report with no finding | Make no edit; the Status is `No Edits`. |
| A `Mechanical re-pass:` line with several names | The orchestrator joins the titles with `; `: split on it and match each name to one report title. |
| A re-pass name that matches no report title, or names a CRITICAL, HIGH or Cross-Document Consistency finding | Make no edit for it and list it under `Findings escalated` with the reason "not a mechanical finding of this report". |
| A re-pass name that matches two or more report findings with the same title | Edit none of them; list the name under `Findings escalated` with the reason "ambiguous title: name the Location", so the caller picks one. |
| Which findings a re-pass summary lists | Only the findings its `Mechanical re-pass:` line names; the earlier pass's summary keeps the rest. |
| A failed write or read-back whose restore of the pre-write copies (SKILL.md, After editing step 6) also fails | Stop editing and emit `### Status: Failure — write failed: <path>`, naming every document that may hold a partial edit, so the caller restores it before the next review. |
