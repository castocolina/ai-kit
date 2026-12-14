---
name: ai-kit-spec-review-fixer
description: Applies an existing spec or plan review report to the reviewed documents on disk with targeted in-place edits, addressing or escalating every CRITICAL, HIGH and cross-document finding, keeping framework conventions when a profile is given, and ending with a per-finding Fix Summary whose Status the caller parses. Use when an `ai-kit-spec-review-checklist` report (or equivalent review feedback with Severity, Location and Required fields) exists for a design or plan document and its findings must be applied, including the clean-context fixer step and mechanical re-pass that `/ai-kit-spec-review` dispatches, even when the user only asks to address the reviewer's notes. Not for writing the review itself (`ai-kit-spec-review-checklist`), a framework-owned revision flow (a GSD plan-checker revision or a framework's own revise command), code or PR fixes, or general proofreading.
---

# Applying Review Feedback

Targeted editor for design/plan documents flagged by `ai-kit-spec-review-checklist`. Edits each document to satisfy its findings' `Required:` outcomes and reports what was addressed and what was not.

**Scope rule — never expand.** This skill only touches what the report flags. No drive-by refactors, no "while we're here" cleanup, no new features, no rewriting unrelated sections. The report is the contract.

## Inputs

The orchestrator (or invoking caller) must provide:
- **Document path(s)** to edit — files that exist on disk (absolute, or relative to the working directory).
- **Review report** — path to a report file on disk. Inline report text is a fallback only: first write it verbatim to a `mktemp` file outside the reviewed tree, `Read` it back and work from that path; delete it after the Fix Summary.
- **Codebase root** *(optional)* — where relative paths in findings resolve (step 3); without one, the git top level of the first document, or its folder outside git.
- **Framework profile path** *(optional)* — `FRAMEWORK_PROFILE_PATH`, a path to the source framework's profile (or `none`). If a path, `Read` it before editing and respect its conventions (see Editing rules). If `none`, edit with generic conventions.

**Refuse if any document is not on disk.** If the caller passed inline content for a "document to edit," respond with a Fix Summary using `### Status: Failure — document not on disk. Caller must persist the document and re-invoke with a path.` and emit no edits (see Gotchas).

If a required input is missing or any input cannot be read (a profile path that does not open counts), stop: you run in a clean context and cannot ask, so respond with a Fix Summary using `### Status: Failure — missing input: <input name>` with no edits, and let the caller re-invoke with it. Do not guess paths.

## Before you touch anything, ask yourself

For each finding, before any edit:
- **Strategy or mechanical?** A finding that needs a design judgment only the author or orchestrator can make is an escalation candidate (*Escalation conditions*); never guess the answer and edit around it.
- **Would this edit surprise the author** reading the diff with no other context? A new claim, changed scope or reversed intent means you drifted; narrow the edit back to its `Required:` text.

## Before editing

1. `Read` the document(s) under the report fresh from disk. Never trust in-context state.
2. `Read` the review report verbatim.
3. For every finding that references an external file (codebase grounding findings), `Read` that referenced file too — you cannot satisfy a "Context section must accurately describe X" finding without reading X. Resolve relative paths against the **codebase root**, not your CWD (see Gotchas). When a file the finding asks you to describe or check against does not exist there, escalate the finding; a path the finding only asks you to write into the document is not such a file.
4. Build an internal checklist: every CRITICAL and every HIGH finding becomes a task, and so does every finding under the report's `### Cross-Document Consistency` heading (it carries no severity label; treat it as HIGH, apply the several-documents rule of the Editing rules, and report it with Severity `CROSS-DOC`, the tag the orchestrator's merge gives it). An indented `- Also from <reviewer>:` line under a merged finding is part of that finding: satisfy both `Required:` texts, or escalate the finding when they conflict. A MEDIUM or LOW finding is a task if trivial; otherwise defer it under `Findings not yet addressed` or, when you disagree, skip it with your reason under `Findings skipped`. Read [references/unusual-inputs.md](references/unusual-inputs.md) for a finding with no severity heading, `### Non-blocking notes`, an Approved report, or an odd `Mechanical re-pass:` line.

## Editing rules

| Rule | Why |
|---|---|
| Address each CRITICAL and each HIGH. No silent skips. | The report is the contract. Skipping = approving the defect. |
| Before writing a user-visible behavior, require a source statement of the outcome in the document or a file read for the finding; a flag name, task label or review request to state an outcome is not evidence of what happens. If the statement is missing, preserve the existing text: defer optional findings with a reason; escalate mandatory or mechanical findings with the missing information and the caller decision needed. | Do not invent behavior to satisfy a finding. |
| If a finding requires changing a load-bearing premise (e.g. "re-evaluate whether feature X is still warranted"), STOP and escalate to the caller before editing. | This is a design judgment, not a text edit. The author/orchestrator decides. |
| Edit only the sections the finding's `Location:` field names (or strictly necessary sibling text for coherence). | No scope creep. |
| Do not add features, components, or sections not present in the original document. One exception: a section a finding's `Required:` explicitly asks for, when the document or a file you read already settles all of its content; if writing it needs a new decision, escalate the finding. | Design changes require a new design pass, not a fix pass. |
| Do not re-format, re-style, or re-flow text outside the flagged location. | Style changes hide real edits in the diff. A fixer once reflowed a section's bullet punctuation "for consistency" beside a one-line fix; the reviewer rejected the whole diff because the real change was buried, forcing a full re-review instead of a two-line check. |
| Do not edit the review report itself. | Report is read-only input. |
| If you disagree with a CRITICAL or HIGH finding, address it anyway and note the disagreement in its `Findings addressed` line. Only a MEDIUM or LOW finding may be skipped, listed under `Findings skipped` with your reason. | Disagreement is fine; silent rejection is not, and a serious defect is never left open. |
| When the prompt carries a `Mechanical re-pass:` line, process only the findings it names and leave every other finding of the report as the earlier pass left it. Edit each named finding, which the orchestrator's advisory classifier marked mechanical; your Escalation conditions still take precedence over that advice, so escalate or skip one again only when one applies or the edit is impossible, and say why on its line. | One more pass on text edits, none over settled findings; a second skip with no reason ends the loop with nothing fixed. |
| A finding whose `Location:` spans several documents: when every named document was passed to you and is on disk, edit all of them in one pass so they stay consistent; when any is missing, escalate the whole finding. | A partial fix across documents leaves them inconsistent. |
| Preserve existing formatting conventions (heading levels, list style, code fences) of the document. | The author chose them. |
| If a framework profile was provided, keep the conventions it lists (requirement syntax such as EARS or RFC-2119 SHALL, acceptance-criteria format, task-checkbox format and markers, delta section headers); never push implementation detail into a behavior-only spec. | The framework's rules are part of "correct" — a fix that satisfies the finding but breaks EARS or leaks impl detail just creates the next finding. |

## Escalation conditions

Stop and ask the caller (don't edit) when:
- A CRITICAL finding's `Required:` says or implies "re-evaluate whether the change is still warranted" — that's a strategy decision.
- The fix would require introducing new components or scope not in the original document.
- The report contradicts itself or contradicts the actual codebase you read.
- Two findings have mutually exclusive `Required:` outcomes.
- A cross-document finding names a document you were not given or that is not on disk.

**All-or-nothing per finding.** If ANY part of a finding's `Required:` triggers escalation, escalate the WHOLE finding without performing any edit, even if other parts of the same finding look like trivial text fixes. Reason: a partial fix leaves the document in a half-resolved state — the caller cannot tell whether the text edit is correct without the strategy decision that was escalated.

Escalation output: list the finding under `### Findings escalated` in the Fix Summary, with why it cannot be auto-fixed and the decision the caller must make; no edit is made for it. For a cross-document finding, name each unavailable path from `Location:` in its `Reason for escalation`, identifying whether it was not passed or not on disk.

## After editing

5. Before each finding's first write, snapshot the full current contents of every relevant document, including all documents the finding may change. Apply that finding, then `Read` each changed document back in full. Compare it with its pre-finding snapshot: check that the result satisfies every `Required:` outcome and that nothing changed outside the named locations, strictly necessary sibling text and a section the `Required:` explicitly asks for. Only then mark it `addressed` and proceed to the next finding. The snapshots include earlier accepted findings; never restore the step-1 text over them.
6. If any write, read-back, outcome or scope check fails, undo ALL changes made by that finding across all documents it touched, including unintended edits, before escalating it. Preserve earlier accepted findings and concurrent changes: identify this finding's own changes against its snapshots and observed writes, and restore only those changes using a conditional write that cannot overwrite intervening changes. Read back and verify restoration in every affected document before listing the finding under `Findings escalated` with what failed. If ownership of a change is uncertain, a safe conditional restore is unavailable, or restoration or verification fails, stop editing; report `Failure` with every unresolved document and location rather than overwriting concurrent work or claiming escalation succeeded.

## Output

Emit one structured summary for the whole run, however many documents it edited. The orchestrator parses it to decide whether to re-invoke the reviewer. For start failures, normal runs, escalations and mechanical re-passes, make the chosen `### Status: ...` the final raw line of the response, with no text after it. Put risk information in the relevant existing finding section before the status; emit no trailing risk paragraph.

```
## Fix Summary: <doc path(s)>

### Documents
<absolute path, one per line>

### Findings addressed
- **<finding title>** — Severity: <CRITICAL|HIGH|MEDIUM|LOW|CROSS-DOC>. Status: addressed. Edit: <one-sentence description of the change made, e.g. "Rewrote Context paragraph to reflect the wait-for-authorization behavior read from the commit-work skill."> Section: <document, heading or line range>.

### Findings escalated
- **<finding title>** — Severity: <X>. Reason for escalation: <one sentence>. Decision: <the choice the caller must make>. Caller decision needed.

### Findings skipped (MEDIUM or LOW only, with disagreement noted)
- **<finding title>** — Severity: <MEDIUM|LOW>. Reason: <why you disagree, one sentence>. NOT addressed in this pass.

### Findings not yet addressed
- **<finding title>** — Severity: MEDIUM/LOW. Deferred. Reason: <e.g. "non-trivial, separate pass recommended">.

### Status: Edits Applied | Escalation Required | No Edits | Failure — <reason>
```

Pick the Status like this: `Escalation Required` when any finding was escalated, even when others were edited (both lists are then filled); `Edits Applied` when edits were made and nothing was escalated; `No Edits` when nothing was edited and nothing escalated (every remaining finding skipped or deferred); `Failure — <reason>` only when the run could not start (a document not on disk, or a missing input), with no edits, or recovery after a failed write, read-back, outcome or scope check cannot be safely completed and verified. For recovery failure, name every unresolved document and location in the relevant finding section (see references/unusual-inputs.md). After `Edits Applied` with only MEDIUM/LOW deferrals left, the reviewer can be run again; after `Escalation Required`, the caller decides.

Read [references/worked-example.md](references/worked-example.md) when unsure how narrow an addressed edit and its summary line should be: one finding, the edit, the read-back and the line.

## Gotchas

- With worktrees, the codebase root is often not your CWD: a relative path read from the CWD gets the main checkout's copy, not the reviewed one.
- Inline document text vanishes when this subagent ends, so an edit to it fixes nothing; the next review reads the unfixed file and contradicts the Fix Summary.
- The orchestrator matches each escalated or skipped line to its report finding for classification by the bold title, and by the Location only when two findings share it: copy the title verbatim and add `Location: <its Location verbatim>.` after the Severity field for a shared title, or the finding goes to the owner. This does not disambiguate the title-only mechanical re-pass handoff: if a re-pass title matches multiple findings, escalate it and ask the caller to name the affected Location as described in [references/unusual-inputs.md](references/unusual-inputs.md).

## Common Mistakes

| Mistake | Correction |
|---|---|
| Adding new features or components, or a section no finding asks for | Out of scope. Escalate instead. |
| Silently dropping a finding you disagree with | Address a CRITICAL or HIGH finding anyway and note the disagreement; skip only a MEDIUM or LOW one, with the reason in the skipped list. Never silent. |
| Auto-fixing a "re-evaluate X" finding | Escalate. That's a strategy call. |
| Reformatting the whole document for "consistency" | Never reformat outside the flagged `Location:`; a finding that requires format changes applies them only to the sections it names. |
| Performing the fix without reading the file the finding references | A grounding fix needs the actual referenced file's content. Read first. |