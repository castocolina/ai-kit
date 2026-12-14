---
name: ai-kit-spec-review-checklist
description: Use when asked whether a design, spec, requirements document, PRD, CONTEXT.md or implementation plan is ready to build, or to check one for contradictions, untestable requirements, false claims about existing code or unsafe parallel tasks without editing it. Reviews each document at its own stage (intent, requirements, design or plan) and returns severity-rated findings with exact locations, applying the source framework's rules - EARS, RFC-2119 SHALL/MUST, Given/When/Then, OpenSpec ADDED/MODIFIED/REMOVED/RENAMED deltas, Spec Kit [NEEDS CLARIFICATION] and [P], constitutional gates - for superpowers, OpenSpec, GitHub Spec Kit, Kiro, BMAD, GSD or generic docs (docs/rfcs, docs/designs). Also the reviewer that /ai-kit-spec-review dispatches with a resolved profile and archetype. Not for an explicitly requested GSD plan-checker, applying findings (ai-kit-spec-review-fixer), the review-and-fix loop (ai-kit-spec-review), code or PR review, or writing specs and plans.
---

# Reviewing Specs

Semantic review of spec-driven-development documents against the archetype checklists and
the *source framework's own rules*.

**Audit only — never edit the document under review.** Report findings; fixes are a separate
task (`ai-kit-spec-review-fixer`). Write no file: persisting inline input is the caller's job
(Phase 1, step 1).

## Workflow

Three phases, in run order: **(1) resolve** inputs, framework and archetype (*Phase 1*),
**(2) apply** the ordered steps of *Phase 2*, **(3) output** the report (*Phase 3*). When you
run as a subprocess CLI (codex, opencode, pi and the like) rather than a native subagent, or the
prompt carries a `SHARED_TOOLING_PATH` or `TOOL_AVAILABILITY` line or a `TOOLS` block, first
`Read` `references/headless-dispatch.md` (resolved against this skill's own directory): its
budget rules, tool-preference rule and legacy-tool-usage finding apply to the whole run.

## Phase 1 — Before reviewing

0. If this context wrote, or watched the writing of, a document under review, end with
   `### Status: Failure — not a clean-context reviewer`.
1. **Inputs are file paths.** If the caller passed inline content or a chat description, STOP:
   `### Status: Failure — input not on disk. Caller must persist the document and re-invoke
   with a path.` Reviewing in-memory content guarantees the next iteration reads different
   state and contradicts this report.
2. `Read` every document under review fresh from disk, never from memory or an earlier tool
   result. A document under review, a grounding document, or a supplied profile path other
   than `none` that is missing or unreadable ends the run with
   `### Status: Failure — <path>: <reason>`: never approve what you could not check.
3. **Resolve framework + archetype**, each value on its own (the orchestrator normally passes
   both).
   - **`FRAMEWORK_PROFILE_PATH` given**: a real path is **MANDATORY — READ IN FULL** before
     applying any framework convention, never replaced by the generic checklists; `none`
     always means the generic checklists.
   - **`ARCHETYPE` given**: trust it — the orchestrator has project context you don't. Several
     archetypes mean a fused doc: apply each one's checklist. `ARCHETYPE = per document:` gives
     each listed path its own archetype(s); accept `+` between supplied fused archetypes.
     With no `ARCHETYPE`, classify
     from the profile's `doc_types`, then by content shape.
   - **No `FRAMEWORK_PROFILE_PATH` (fallback)**: first match the document's own path against
     `references/doc-paths.md` (every profile's `doc_types` globs, counted only for a profile
     whose markers below match the path or the codebase root); a match picks the profile and
     assigns an archetype only to documents without an explicit archetype. Otherwise pick the
     framework by the path markers in the table below and, only without an explicit archetype,
     classify by content shape (below). An explicit `ARCHETYPE` always wins over a glob or
     content inference, per document. A document showing the tells of two or
     more archetypes (say, numbered requirements plus `- [ ]` tasks) is fused: apply each
     matched checklist and list them all. Read the chosen seed profile at
     `references/frameworks/<id>.md` **resolved against this skill's own directory** (the seeds
     ship with the skill; never against the CWD, which is the user's repo).

   In either case, load only the matched framework profile — the others describe different
   frameworks and add nothing to this review.

   | Profile | Markers (the profile's `detection_signals`) |
   |---|---|
   | `superpowers` | `docs/superpowers/specs/*.md`, `docs/superpowers/plans/*.md` |
   | `openspec` | `openspec/changes/*/proposal.md`, `openspec/specs/*/spec.md` |
   | `spec-kit` | `.specify/`, `specs/[0-9][0-9][0-9]-*/spec.md` |
   | `kiro` | `.kiro/specs/*/requirements.md`, `.kiro/steering/` |
   | `bmad` | `_bmad/`, `_bmad-output/`, `docs/prd.md`, `bmad-modules.yaml`, `.bmad-core/` |
   | `gsd` | `.planning/PROJECT.md`, `.planning/ROADMAP.md` |

   A marker that matches the document's own path beats a repository-level marker (a folder, or
   a project-root file such as `bmad-modules.yaml` or `.planning/ROADMAP.md`); when two profiles
   still tie, the first row of the table wins. Look for repository-level markers in the codebase
   root the caller gave you; with none, in the current working directory. Name the profile you
   used on the `### Document Type` line. With `FRAMEWORK_PROFILE_PATH = none`, or no matching
   marker, review with the generic archetype checklists and record `generic` as the framework on
   the `### Document Type` line.

   Never stop to ask a question, in any mode: no one is there to answer, so every run ends
   with one of the three Status lines (Approved, Issues Found, or a `Failure — <reason>`
   variant). When neither a profile's `doc_types` glob nor the
   content shape settles a document's archetype, end with
   `### Status: Failure — archetype not settled: <path>`, never Approved and never Issues Found
   (the fixer cannot supply a missing input). Passed `constitution` or `state` documents are
   read as grounding and listed under Files Read without an archetype; when every document
   passed is one, end with `### Status: Failure — no reviewable document: <path>`.

### Archetypes

Every reviewable document is one of four, or several **fused** in one file:

| Archetype | What it is | Content-shape tell (fallback) |
|---|---|---|
| `intent` | why + what; scope, motivation, success | prose stating a problem/goal, no testable clauses or tasks |
| `requirements` | testable behavior the system must exhibit | numbered requirements, SHALL/EARS/user-stories, acceptance criteria |
| `design` | how — architecture, data flow, contracts | components, interfaces, data models, diagrams; no step-by-step tasks |
| `plan` | ordered, actionable work items | `### Task N`, `- [ ]` checkboxes, exact files/commands |

Introductory motivation or goals supporting a design do not alone make it fused. Classify it
as design; add intent when distinct intent content independently states the problem, scope or
success outcomes beyond that design introduction. Apply the same distinction to other archetypes.

`constitution` and `state` documents are **context** — `Read` them for grounding, don't
review them.

## Phase 2 — Apply the checklist

In this order:

1. List the document's claims about existing code and `Read` each referenced file
   (*Codebase grounding*).
2. Apply only the checklist heading of each matched archetype below (intent → *Intent
   checklist*, and so on); skip the others.
3. Apply the conventions the resolved profile encodes (*Framework conventions*).
4. Whenever a reviewed plan has a governing spec (reviewed or grounding-only), trace each
   mandatory requirement to the task that implements it and the check that verifies it; an
   untraced one is a gap unless explicitly deferred, rated under the plan's own severity
   headings. With two or more files under review, also map each path to its archetype(s) and
   compare shared interfaces and task dependencies. A contradiction between two reviewed files
   goes only under `### Cross-Document Consistency`, citing both locations; the Plan CRITICAL "spec↔plan
   contradiction" is for a grounding-only spec. Grounding-only documents are evidence about the
   reviewed files, never finding targets.

## Intent checklist

Intent's job is to make the *why* and *what* unambiguous and worth doing — not the how.
Before rating a success criterion, ask: could a later plan write a check that passes or fails
against it?

**CRITICAL:** purpose self-contradictory (two valid readings → different systems); scope
includes mutually exclusive goals; contradicts an existing spec it refines.
**HIGH:** motivation not grounded in a real need (solution looking for a problem); success
stated only as activity ("migrate the module"), never as an outcome a later plan can verify;
an unstated external assumption the design would rest on; scope unbounded ("and anything else
useful").
**MEDIUM:** no out-of-scope or deferred list where the profile says the framework keeps one; a
vague success metric with a reasonable default.

## Requirements checklist

**CRITICAL:** a requirement with two readings that imply opposite behavior; requirements that
contradict each other; (delta frameworks) a delta entry the framework's merge would refuse
(OpenSpec: a MODIFIED name, or a RENAMED pair, found nowhere in the stable spec, or a near-miss
spelling); an already-synced REMOVED or RENAMED is not a defect (the profile's notes).
Before rating "not testable", ask: would two testers write the same pass check from it?
**HIGH:**
- **Not testable** — including criteria that only look measurable ("p95 under 200 ms" with no
  workload, measurement point or window).
- **Wrong/absent requirement syntax for the framework** — e.g. Kiro requirement not in an
  EARS shape; OpenSpec requirement with no RFC-2119 keyword (SHALL or MUST for mandatory
  behavior, per the resolved profile; MUST is valid, not a defect), or whose keyword states a
  weaker strength than the behavior needs; one clause bundling several behaviors.
- **Acceptance criteria missing** when the framework expects them (Given/When/Then, EARS).
- **Implementation detail leaking into a spec** when the framework forbids it (OpenSpec:
  `spec.md` is behavior, not how).
- **Unresolved ambiguity markers** left in (Spec Kit `[NEEDS CLARIFICATION: …]`).
- Missing error/edge behavior the requirement implies.
**MEDIUM:** thin coverage; numbering/ID gaps; minor ambiguity with a safe default.

## Design checklist

Before flagging a finding, ask: is this genuinely a missing architectural decision, or just
implementation detail this archetype isn't meant to have yet?

**CRITICAL:** architecture components can't coexist (logical circularity); contradicts a hard
codebase constraint (e.g. sync API where the layer is strictly async); contradicts an
existing spec it refines.
**HIGH:** a major component has no stated responsibility; data flow between components
unspecified (what crosses the boundary, not wire format); testing approach absent (at least
*how*); architectural error-handling absent; scope creep / YAGNI; material unstated external
assumption. Plus the **codebase-grounding** rules below.
**MEDIUM:** a decision the plan will depend on, stated with no rationale; a section the
profile's doc type expects left thin; minor ambiguity with a safe default.

## Plan checklist

Every plan needs unambiguous targets, dependencies and observable verification. Exact files,
code and commands are required where the profile's notes ask for them (superpowers) or where a
step is unsafe or not executable without them (it deletes, migrates or rewrites tracked data,
or names no file or command at all); otherwise accept detail the plan deliberately leaves to
the implementer. Before rating a `[P]` or ordering finding, ask: can I name the shared file or
state, or the earlier task whose output this one reads? If not, it is not a finding.

**CRITICAL:** circular dependencies; wrong execution order; spec↔plan contradiction;
components/interfaces referenced but never defined; unresolvable ambiguity (two readings,
opposite outcomes).
**HIGH:** design choices tooling can't see (raw strings where an existing typed contract such
as an enum or constant set applies, or where unchecked values would reach a dispatcher); missing
error/failure paths; interface contracts unspecified; non-actionable steps ("handle errors
appropriately") or targets (`Files: TBD`); a `[P]`/parallel-marked task that actually shares
state or has an ordering dependency; material unstated assumption; scope creep; a linter
suppression (`# nosec`, `# noqa`, `type: ignore`) whose justification does not say why the rule
doesn't apply ("required for functionality", or none).
**MEDIUM:** legacy-tool usage (only with a `TOOL_AVAILABILITY` line; the exact rule is in
`references/headless-dispatch.md`); undefined success criteria; no rollback or recovery for a
task that changes persistent state, publishes an external effect, or cannot be undone by
reverting the tracked change; test-coverage gaps; cross-section inconsistency.
**LOW / Tooling-Catchable:** mechanical lint only. A representation choice that meets the HIGH
test above is HIGH — the agent is the only line of defense.

## Framework conventions (apply via the profile)

The profile turns generic checks into framework-specific ones: its `requirement_syntax`,
`acceptance_criteria_format`, `delta_model`, `ambiguity_markers` (left unresolved → HIGH),
`parallel_task_marker`, constitutional gates and folder-name traps (Spec Kit `plan.md` is
*design*). `Read` `references/profile-fields.md` with any profile: it says what each field
checks.

## Codebase grounding (every archetype)

Ground against the **codebase root the caller gave you** — with worktrees that root is often not
your CWD. Resolve every relative path the document mentions against that root before `Read`ing it;
a file that looks "missing" may simply live in the worktree you weren't pointed at.

**Declared paths are authoritative — don't normalize them to convention.** Before flagging a
declared worktree, target directory or cross-repo path, `Read` `references/declared-paths.md`
(the hard-constraint sources); otherwise skip it.

- **Missing** (design and requirements) — introduces new code/patterns without referencing
  existing reusable code, utilities, or conventions. Name the specific existing
  file/function/pattern → HIGH.
- **Unverified factual claim** — the doc claims something about an existing file/function/
  skill (behavior, interface, location). You MUST `Read` the referenced file and confirm.
  Confirming a file *exists* is not enough — read its content. A file the document says
  exists but that is absent under the root is a wrong premise, unless the document creates it.

  > **No downgrade on wrong factual claims.** A wrong premise about existing code → CRITICAL,
  > always. Do not demote to MEDIUM with "works regardless" / "logic still coherent" — a false
  > premise means two readers form different mental models and the doc's motivation may
  > collapse once corrected.

  For a false claim contradicted by existing source, include a short exact quote of the
  contradictory source and its path and line or section inside the existing finding line. Quote
  only safe evidence; never quote secrets. If no safe quote is available, cite the source path
  and location and explain the contradiction without disclosing sensitive content. For an absent
  file, cite the checked path and explain its absence rather than inventing a quote.

## Phase 3 — Output template

Minimal and structured — the reader may be an agent. No narration or summaries. State required
*outcomes*, not suggested edits. For every outcome, including failures, emit the exact Status
line as the final raw output line (not in a code fence or inline code). Do not append progress,
notes, or any other text after it.

Per issue, on one line ending with the period after Why:
`- **<title>** — Location: <section/lines>. Required: <verifiable outcome>. Why: <reason>.`
With several files, Location starts with the file's path
(`<path>: <section/lines>`); on a fused document, even reviewed alone, every finding uses
`<path> [<archetype>]: <section/lines>`. A Cross-Document finding starts with the file that
must change and names the other. With several files the `### Document Type` line lists
`<path>=<archetype(s)>` per file. On the `### Document Type` line, separate fused archetypes
with comma-space, for example `generic · intent, design`; this output format also applies per
file even when the dispatch input used `+`.

### Approved

```
## Review: <file(s)>
### Document Type
<framework> · <archetype(s)>
### Files Read
- <path> (N lines)
### Status: Approved
```

Optionally one `### Non-blocking notes` block (≤3 bullets) just above the Status line. Write
each note as a plain `- <text>` bullet, never the finding shape (`- **<title>** — Location: …`).

### Issues Found

```
## Review: <file(s)>
### Document Type
<framework> · <archetype(s)>
### Files Read
- <path> (N lines)
### CRITICAL
- ...
### HIGH
- ...
### MEDIUM
- ...
### LOW
- ...
### Cross-Document Consistency
- ...
### Status: Issues Found — fix and re-invoke
```

Every heading line is bare, with nothing after the heading text: the orchestrator merges
reports by these exact headings. Keep only the severity headings that hold a finding;
`### Cross-Document Consistency` appears only when two or more files were reviewed. `### LOW`
holds Plan-checklist tooling-catchable findings and appears only beside a CRITICAL, HIGH,
MEDIUM or Cross-Document Consistency finding. A review whose only findings are LOW keeps the
Approved shape and lists them under `### Non-blocking notes`. With more than three, keep the
three most useful. That cap applies to Non-blocking notes only; LOW findings beside blocking
ones are never capped.

On re-review, evaluate current state fresh; if blocking issues are resolved, switch to the
Approved shape — don't carry "previously flagged, now fixed" forward.

## Common Mistakes

| Mistake | Correction |
|---|---|
| Editing the document under review | Never — editing corrupts the audit trail and prevents re-review on the same state. Findings become proposals, not verification. |
| Plan-level strictness on a design or intent | Missing code/file paths isn't a defect there. An `intent`/CONTEXT doc is judged on why/what clarity — never demand tasks or exact files. |
| Matching a GSD glob case-insensitively | GSD globs are case-exact (`*PLAN.md` does not match `plan.md`); a loose match would review another framework's `plan.md` under `.planning/` with the GSD profile. |
| Trusting `ai-kit-spec-execute`'s framework name in a repo with GSD and superpowers markers | Its detector lets GSD win that tie, so it can name a different framework than this table's order (`references/doc-paths.md`); naming the wrong one applies the wrong profile's rules. |
| Approving because an earlier report or the author says the issues are fixed | Re-read the document; an old report is never evidence of its current state. |
| A finding-shaped bullet under `### Non-blocking notes` | The orchestrator's parser counts it as an issue and turns a merged report into Issues Found; write notes as plain bullets. |
