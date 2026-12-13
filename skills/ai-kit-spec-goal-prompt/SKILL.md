---
name: ai-kit-spec-goal-prompt
description: "Builds a ready-to-paste /goal, /loop or /gsd-autonomous prompt file (one-shot goal, autonomous run) for GSD phases or superpowers plans, with rails, quota directives and e2e-based done. Use when asked for a goal prompt, a loop prompt, an autonomous run prompt or to finish phases N-M or these plans. Detects host primitives (labelled verified or unverified), picks one to three strategies, writes a committable file. Never runs the prompt."
---

# ai-kit-spec-goal-prompt

Writes one prompt file for a GSD phase range or a set of superpowers plans. The user pastes the
file's block into a **separate** session at the repository root. This skill gathers facts and
their labels, asks four questions, runs two CLI calls, relays the result and stops. It never runs
the generated prompt.

**The mindset:** you gather facts and labels; the script decides the strategy and writes the
file. Never claim more certainty than the labels say. A primitive labelled `unverified` or
`not seen` is not available, and you say so.

## 0. Set up once per run

1. **Resolve this skill's scripts dir (`S`).** Use the printed literal path in every later call.
   ```bash
   for d in "$(dirname "<absolute path of THIS SKILL.md>")" "$HOME/.claude/skills" "$HOME/.agents/skills" \
            "${XDG_CONFIG_HOME:-$HOME/.config}/opencode/skills" "$HOME/.cursor/skills" "$HOME/.pi/agent/skills"; do
     for c in "$d/scripts" "$d/ai-kit-spec-goal-prompt/scripts"; do
       [ -f "$c/goal_prompt.py" ] && { printf '%s\n' "$c"; break 2; }; done; done
   ```
   If it prints nothing, **stop the run**.
2. **Resolve the GSD command** only when the repository has `.planning/PROJECT.md`. Use the
   repository's own copy: `node .claude/gsd-core/bin/gsd-tools.cjs`, run from the repository
   root. If that file does not exist, there are no GSD captures: ask for captured JSON (§2) or use
   a plans or free-text work set. Never install or update GSD.
3. **Build the `--tools` list** from the tool names you can see in your own tool list, plus one
   `ToolSearch` keyword query (`cron schedule wakeup loop`) when your host has a `ToolSearch`
   tool. Pass only names you saw. A name you did not see is reported as `not seen`, never `absent`.

## 1. Ask four questions in one batch

Ask all four in one message, with the host's question tool or plain text:

1. **Work set:** a phase range (`16-17`), a phase list (`16,16.1,17`) for GSD, or superpowers plan
   files. If both `.planning/` and plans exist, ask which is meant; never merge them. Ask about
   free-text dependencies between plans here too.
2. **Target host:** default is the current host (`host.current` in the detect output).
3. **Native execution allowed?** Default no. It becomes the answers field `native_execution`; its
   effect on the rendered wording is coded for OpenGSD cross-AI and unverified in a live run.
4. **Mockups:** repository-relative paths, or none.

Never ask a fifth question. "Must outlive" and "provable" are derived (`derived` in detect) and
shown, never asked.

When a calling skill supplies the answers (for example `ai-kit-gsd-spec-discuss` at the end of its range), its answers replace the four questions: ask none of them, and relay where each answer came from.

## 2. Detect

Run from the repository root. Create the scratch folder first and do not commit its files:
```bash
mkdir -p tmp
python3 "$S/goal_prompt.py" detect --repo . --target-host <host> --tools "<names, comma-separated>" \
  --gsd-cmd "node .claude/gsd-core/bin/gsd-tools.cjs" --work-set "<KIND:VALUE>" > tmp/goal-detect.json
```
- `--work-set` takes `phases:16-17`, `phases:16,16.1,17`, `plans:<file>,<file>` or `free:<text>`.
- Omit `--target-host` for the current host. A live detect runs the checkout's GSD command and its
  cross-AI runner, so run it live only in a checkout you trust. Otherwise add `--no-runner-probe`
  (the runner is never run; its CLI listing reads unverified), omit `--gsd-cmd` and pass captured
  JSON: `--roadmap <file>`, `--identity <file>`, `--phase-op <dir>`; leave out `--work-set` when the
  work set is not settled, so detect can return `scope.ask` (exit 0, even in a mixed checkout; ask
  for the captures once the user picks GSD phases). With a `phases:` work set, a
  `.planning/PROJECT.md` and neither `--gsd-cmd` nor `--roadmap`, detect exits 2 with "a GSD work
  set needs --roadmap or --gsd-cmd" (observed).
- Exit 2 prints a JSON `error` on stderr. Relay the message, fix the input, rerun. Never guess.

**MANDATORY: read [references/host-primitives.md](references/host-primitives.md) before relaying any primitive label.**
**MANDATORY: read [references/strategy-matrix.md](references/strategy-matrix.md) before overriding or explaining a strategy.**
**MANDATORY: read [references/e2e-and-evidence.md](references/e2e-and-evidence.md) before reporting any e2e fact.**

Read the result back in four lines:
1. Scope: `scope.kind` and `scope.identity`.
2. E2E: the `e2e.commands` list, or "none" when `e2e.none` is true.
3. Primitives: each `primitives` row with its `availability` and `usage_source` labels.
4. Derived: `derived.must_outlive` and `derived.provable`.

If `needs` is non-empty, supply the capture and rerun: `--identity <file>` for `identity`,
`--phase-op <dir>` holding `<number>.json` files for `phase_op`. The GSD queries behind these
(`runtime-identity`, `init.phase-op`) are named in the CLI source. If `scope.ask` is set, ask that
question (it replaces question 1, it is not a fifth) and rerun detect with the answer; do not
render before detect returns strategies.

## 3. Render

Write `tmp/goal-answers.json`. Use repository-relative paths only:
```json
{
  "work_set": {"kind": "phases", "numbers": ["16", "16.1", "17"]},
  "target_host": "claude",
  "native_execution": false,
  "mockups": [],
  "strategy": null,
  "objective": "",
  "skills": [],
  "goal_style": "auto",
  "output_dir": null
}
```
- `work_set`: `{"kind": "phases", "numbers": [...]}`, `{"kind": "plans", "files": [...]}` or
  `{"kind": "free", "text": "..."}`.
- `strategy`: `"goal"`, `"loop"` or `"autonomous"` only when the user explicitly asked for that
  one; otherwise `null`.
- `output_dir`: `null` (default: `.planning/goals` for OpenGSD, `docs/superpowers/goals` for
  superpowers plans, and `tmp/` for a free-text work set), or a repository-relative directory
  with no `..`. Render creates the folder; for `tmp/` it does so only when git ignores `tmp/`,
  otherwise it exits 2 with `tmp/ is not git-ignored: add it to .gitignore or pass output_dir`.
- `objective`: the user's own words for the OBJECTIVE lines, or `""`; one longer than a rule line
  is cut there and kept whole in a `## Full objective` section. `skills`: extra skill names.
- `goal_style`: `auto` (default), `inline` or `pointer`; it only changes a `/goal` block. `auto`
  keeps the condition on the `/goal` line up to 1,000 characters; a longer one becomes a pointer
  line and the condition moves to a `## Full goal` section at the bottom of the file. Set
  `inline` or `pointer` only when the user asks for that form.
- Optional owner run rules: six more fields, absent by default; an absent field (or `null`, except `turn_cap`) leaves the default wording.
  - `push_after_fold`: `true` makes the cleanup rail fold the commits, push the working branch, then merge it into the main checkout and push that; no "never push" text remains. In both variants the next rail line says that where the project's rules reserve main for their own merge flow, the run leaves main alone (no merge into it, no push of it) and reports the branch to merge. Name both lines when you relay the flag.
  - `turn_cap`: a whole number from 1, used exactly in STOP IF and in every `/goal` condition; `null` means no turn cap anywhere; absent means 40 turns per work item, never below 60.
  - `models`: `{"planner": {"model": "...", "effort": "..."}, "executor": {"model": "...", "effort": "..."}}`, one RULES line naming both.
  - `review_lens`: `{"name": "...", "skill": "...", "questions": "..."}` (`questions` optional; `skill` may be `plugin:skill`), one RULES line that gives the lens to the planner and each reviewer and names the review skill.
  - `phase_end`: a list of short steps; ORDER gets "Each phase ends with, in order:" (each plan for superpowers plans, the work for free text) and one numbered line per step.
  - `report_language`: for example `"Spanish"`; REPORT says to write the report in it, while files stay in the project's language.
- A wrong type or an empty value exits 2 naming the field, never its value.
- Fill an owner field only when a source states it: the user's request, the project's agent-rules file (`AGENTS.md`) or a rails file the user names; never ask a fifth question for one. Condense each phase-end step to one short line, and say in the relay which source set each field.
- Long lists (phases, plans, skills, gates, mockups, dependents) and long commands wrap onto three-space continuation lines; render refuses only past 60 rule lines or 7,000 block characters, or for one item longer than a line, and its message names the cap or the section.
- When a cross-AI (not native) GSD render has every owner field set, it can pass 60 rule lines; render then refuses with `more than 60 rule lines`: drop a field or shorten its text.

Then run:
```bash
python3 "$S/goal_prompt.py" render --repo . --detect tmp/goal-detect.json --answers tmp/goal-answers.json
```
Relay, from the render stdout and the detect output:
- `path`: the file written.
- Each `strategies` entry of the render output with its `reason` and `label`. Explain the choice
  from this list, not from detect's: render re-selects when `strategy` is set in the answers.
- `goal_form`: `inline`, `pointer` or `null` (no `/goal` block). Each `conditions` entry: the
  characters on the `/goal` line (`chars`) and, for the pointer form, the length of the full
  condition (`full_chars`). An inline condition over 1,800 characters, or over the 4,000
  code-point cap, is refused (exit 2): drop `goal_style` back to `auto` or shorten `objective`.
  The pointer form has no such refusal.
- `full_objective`: `true` when the objective was cut and the file carries `## Full objective`.
- Every `warnings` entry (readiness problems; stdout only, never written into the file).
- Every `dropped` entry: a requested strategy the host cannot run.

Never edit the rendered file by hand. Fix the answers and render again.

For the shape of one whole run, from answers to hand-off, see [references/worked-example.md](references/worked-example.md).

## 4. Hand off

- Give the path.
- At most three sentences on why this strategy, taken from its reason.
- Tell the user to paste the block between the markers into a **new** session at the repository
  root. When the file holds several blocks, name the recommended one from render's `strategies`,
  call the others alternatives, and say to paste only the chosen block. Name any strategy whose label is `unverified`. For the pointer form (`goal_form` is
  `pointer`) say that the file must stay at its printed path and that the host following the
  pointer is `unverified`. The first line of a `/gsd-autonomous` block keeps its ASCII `--`, never
  a typographic dash.
- Offer to commit the file; the goals folder is committable.
- Stop. Never run the prompt and never start the phases yourself.

## NEVER

- Never run the generated prompt — this skill ends at the file; the run belongs to a session the user starts.
- Never ask a fifth question — the four-question batch is the agreed interface, and more questions stall the run; a calling skill's answers replace the batch, and owner fields come only from a stated source.
- Never put an absolute path or a secret into `answers.json` — render refuses machine paths in `output_dir` and `work_set.files`, and the file may be committed.
- Never edit the rendered file by hand — render never overwrites: the next render writes a new `-2` file beside it, so a hand edit is orphaned and skips the render checks (line caps, secrets).
- Never present a primitive as available when its label is `unverified` or `not seen` — a false "available" sends the user into a run that depends on a primitive the host may not have.
- Never treat jev as a gate or as a UI or mockup judge — its answers are advisory and it has no say over the file; ask the jev-fast-decision skill and follow its SKILL.md: jev not installed, switched off or no answer → you decide; `needs_fallback` or an item error → the jev-fast-decision SKILL.md says who decides.
- Never put anything but `--from`, `--to`, `--only` or `--converge` on the `/gsd-autonomous` line — the workflow greps all of its arguments, so any other token changes the run.
- Never write the rationale for missing tooling into the file — the paste block must hold the run's instructions only.
- Never import another skill's Python into this skill's scripts — sibling skills are reached only through their CLIs, as the detect step does.
- Never write a DONE WHEN that accepts unit tests alone — the generated prompt's done rule is e2e-based, with the count printed.
- Never advise skipping a pre-commit hook — a failing hook is fixed at its root.

## Do NOT load

- `assets/prompt-template.md` — the script renders it; reading it wastes context and invites
  hand edits. The renderer's output is the only source.
- The `tests/` files — they test the scripts, not a run.

## Unverified

Each item stays `unverified` until observed; the linked reference says why.

- Every non-current host's primitives ([host primitives](references/host-primitives.md)).
- Community goal, loop or schedule wrappers for opencode, pi and cursor ([host primitives](references/host-primitives.md)).
- Original GSD's `/gsd-autonomous`, `runtime-identity` and `verification.status` ([strategy matrix](references/strategy-matrix.md)).
- Zero-test markers for pytest, jest, vitest, Playwright, Cypress and cargo ([e2e and evidence](references/e2e-and-evidence.md)).
- Whether the host follows `/goal read document ... at section ...`; render warns each time ([strategy matrix](references/strategy-matrix.md)).
- The flag parse of a pasted multi-line `/gsd-autonomous` block (simulated only).
- Whether the rendered wording changes with `native_execution` in a live run.

## Evidence and limits

- A 4,000-character `/goal` is accepted; the 1,800 budget is a margin, and an emoji counts as two characters.
- A pasted multi-line block arrives whole.
- Only Claude has `ToolSearch`. For opencode, pi and cursor the recorded `--help` probes of the binaries checked found no goal, loop or schedule keyword; detect's matrix has no such row for them, which says nothing about features those probes did not show (a scheduling tool the host lists is current evidence).

Load [references/evidence.md](references/evidence.md) when a rule looks arbitrary or you must re-verify a claim.

## When something is missing

| Missing | What happens | What you tell the user |
|---|---|---|
| The wake CLI (`ai-kit-session-wake`) | `matrix_source` reads `missing`; every primitive is `unverified` | Name the missing CLI and that the primitives are unverified |
| The spec CLI (`ai-kit-spec-review`) | `host.current` is `null`, so every primitive is `unverified` | Name the missing CLI; the current host is unknown |
| jev-fast-decision (an installed skill, found through its installed-skill lookup) | `jev.usable` is `false` with reason `jev-fast-decision not installed` or `jev-fast-decision too old: re-run the ai-kit installer` | Nothing to decide; the file never depends on jev |
| GSD command (no `.claude/gsd-core/bin/gsd-tools.cjs`) | No phase captures; a GSD work set exits 2 | Ask for captured JSON: `--roadmap`, `--identity`, `--phase-op` |
| E2E command (`e2e.none` is true: no e2e command was detected) | The file's first task looks for an existing suite that launches the real app and reuses it; only if none exists it creates one | No e2e command was detected; the run reuses or creates a suite, and nothing is verified yet |
| No usable jev backend | The file says the advisory check was omitted | Nothing to decide; the file never depends on jev |
| A mockup path that is a machine path | Render refuses it (GuardError, exit 2); mockup existence is not checked | Ask for a repository-relative path |

## Evidence

- Low-answer outcome amended 2026-11-23: a low jev answer after jev ran follows the jev-fast-decision SKILL.md rule.
