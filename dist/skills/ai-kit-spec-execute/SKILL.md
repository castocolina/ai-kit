---
name: ai-kit-spec-execute
description: "Executes or resumes checked-in Superpowers plans under superpowers:subagent-driven-development task by task with fresh workers and quota-aware lanes, including paused quota wakes and legacy 'Quota wake for this one task' prompts; routes GSD phases to native /gsd-execute-phase. Use for executing or resuming plans and phases, including completing an active Superpowers run after final review through its fold, push and ready steps; standalone folding an already implemented plan belongs to ai-kit-project-rules. Not for writing or reviewing plans, explicit native /gsd-execute-phase, or inline superpowers:executing-plans."
---

# ai-kit-spec-execute

Explicit native `/gsd-execute-phase` selection stays native; `superpowers:executing-plans` inline is excluded. Do not load the shim or Superpowers references before the GSD handoff.

An already-armed one-shot quota wake that names `ai-kit-spec-execute-superpowers` or contains old `SHIM`, `SKILL_DIR`, or `TOOLS_PY` literals is a direct resume, not a new routing request: go to [Superpowers execution](#superpowers-execution), Step 0 recovery below.

## Routing Procedure

For a new routing request, **MANDATORY: read [`references/routing.md`](references/routing.md)** in full before
resolving or invoking the detector. Do NOT load it for a resumed wake or an already invoked native executor.

1. Set `CONVERSATION_SIGNAL` to `"superpowers"` or `"gsd"` for the user's current explicit
   framework or execution mode (including `superpowers:subagent-driven-development`), or a planning
   skill invoked in this conversation: superpowers `writing-plans`/`brainstorming` or GSD's
   `/gsd-plan-phase`. Otherwise leave it unset.
2. Extract any explicit plan/phase path, including a bare filename; otherwise `document_path` is None.
3. Resolve and run the detector as the reference directs. Always pass `CONVERSATION_SIGNAL`;
   it outranks document and repo markers.
4. Based on result:
   - `"gsd"` → hand the plan to GSD's own `/gsd-execute-phase <phase>` (GSD runs its own executors; ai-kit adds no adapter).
   - `"superpowers"` → continue at [Superpowers execution](#superpowers-execution), Step 0.
   - `"unknown"` → proceed to "Error Scenarios" below.

## Error Scenarios

- Missing detector: stop and report the installation failure, rather than guessing a path.
- Exception, unexpected result or signal mismatch: log cwd, path and signal; fix and retry.
  See the reference for input errors and silent fallthrough. Ask if needed; this is not `"unknown"`.
- `"unknown"`: for a bare filename, ask for its full path; otherwise ask "Which framework generated this plan — GSD or superpowers?" Route the answer; never guess.

## Superpowers execution

**Never dispatch without a resolved pair.** Inject it at `superpowers:subagent-driven-development`'s
"1. Dispatch the implementer": native uses the host mechanism; `external_cli` uses the supervised runner
(Step 3). That skill owns TDD, fresh agents, identity, resume, reviews and fix loops.
`superpowers:executing-plans` is out of scope. Read `references/design-notes.md` when a rule looks
arbitrary; Do NOT load it otherwise.

## NEVER

**MANDATORY: read [`references/state-management.md`](references/state-management.md) before execution**,
including its NEVER rules for dispatch, state, push consent, and fold safety.

**Cross-AI caller contract:** [`../ai-kit-cross-ai/SKILL.md`](../ai-kit-cross-ai/SKILL.md). MANDATORY: read it
before the first `dispatch-task` and again before acting on any non-zero runner `returncode` in
`$DISPATCH_RESULT_JSON` (sections 4, 6, 8). Do NOT load it at any other point. The only key changes are
pre-dispatch selection, the Rounds 4–5 bump (Step 3), the flagged-lane switch and a pair the owner names after a
stop (`references/state-management.md`, "Owner-named replacement pair").

## Step 0: Resolve the shim path

Take the FIRST candidate that holds the shim file, in one `Bash` call:

```bash
SKILL_DIR=""
git_root="$(git rev-parse --show-toplevel 2>/dev/null)" || git_root=""
for d in "$(dirname "<absolute path to THIS SKILL.md>")" \
         "${CLAUDE_PLUGIN_ROOT:+$CLAUDE_PLUGIN_ROOT/skills/ai-kit-spec-execute}" \
         "$HOME/.claude/skills/ai-kit-spec-execute" \
         "${git_root:+$git_root/skills/ai-kit-spec-execute}" \
         "$(pwd)/skills/ai-kit-spec-execute"; do
  case "$d" in ""|.|*"<"*) continue ;; esac  # an unfilled placeholder (dirname gives ".") is never a path
  [ "${d##*/}" = ai-kit-spec-execute ] || continue
  [ -f "$d/SKILL.md" ] && [ -f "$d/ai-kit-spec-superpowers.py" ] && { SKILL_DIR="$d"; break; }
done
if [ -z "$SKILL_DIR" ]; then
  printf 'ERROR: could not resolve skills/ai-kit-spec-execute under any known installation shape (this SKILL.md, CLAUDE_PLUGIN_ROOT, ~/.claude/skills, git toplevel, or cwd) -- STOP and tell the user rather than guessing a path.\n'
  exit 1
fi
SHIM="$SKILL_DIR/ai-kit-spec-superpowers.py"
REVIEW_SKILL_DIR="$(dirname "$SKILL_DIR")/ai-kit-spec-review"
TOOLS_PY="$REVIEW_SKILL_DIR/ai-kit-spec.py"
if [ ! -f "$TOOLS_PY" ]; then
  printf 'ERROR: ai-kit-spec-review is not installed beside %s with ai-kit-spec.py, where the shim imports it from -- STOP and tell the user rather than guessing a path.\n' "$SKILL_DIR"
  exit 1
fi
printf 'SKILL_DIR=%s\nSHIM=%s\nTOOLS_PY=%s\n' "$SKILL_DIR" "$SHIM" "$TOOLS_PY"
```

Replace `<absolute path to THIS SKILL.md>` with the absolute path of the SKILL.md you just loaded;
when the host does not show that path, leave the placeholder: the guard skips it. This skill's own directory is tried first, so the shims match the `SKILL.md` you follow. **Record all three printed
lines**: the task-paths block below feeds them into the scalar file. Every later call uses
`python3 "$SHIM" <subcommand>`; `$TOOLS_PY` is `ai-kit-spec-review`'s shim (`cache-path`, `trust-local`).

**Armed quota wake recovery:** For an old wake prompt, **MANDATORY: read
[`references/quota-wake.md`](references/quota-wake.md)** and follow its legacy recovery sequence. Never use stale
installation paths. For an owner re-invoke, run current Step 0 and task paths with fresh paths before loading
persisted scalars. A resumed plan otherwise reads fresh install paths.

**Scalars live in a file, not in your memory.** Every `Bash` call starts a fresh shell, so each scalar `$VAR` is
appended to the plan's scalar file as `NAME=value` by `| tee -a "$SCALARS"` on the block that prints it; the last
line for a name wins. **From the task-paths block on, every `Bash` call in this skill and its references opens with
this loader (the listings omit it)**; `SCALARS` is the one literal you re-type:

```bash
SCALARS="<the path the task-paths block printed>"
while IFS= read -r l; do k=${l%%=*}; [[ $k =~ ^[A-Z][A-Z0-9_]*$ ]] || continue; printf -v "$k" '%s' "${l#*=}"; done < "$SCALARS"
```

The loader only assigns, never `source`s or `eval`s, so quotes, `$` and backticks stay inert; scalar values are single-line. **Quoting rule: never paste JSON text into a command.** Passing `"$NAME"` or
`"$(cat file)"` as an argv is safe: a double-quoted expansion is never re-parsed, so quotes, `$`, backticks and newlines stay inert.
`INJECTION_JSON`, `PRIOR_*`, `WAVE_*`, `EXCLUDED_KEYS_JSON` and `ESCALATION_EXCLUDE_JSON` live in
`$RUN_DIR/<NAME>.json`, `DISPATCH_RESULT_JSON` is `$DISPATCH_BASE.json`; a call loads one with
`NAME="$(cat "$RUN_DIR/NAME.json")"` and saves a change with `printf '%s' "$NAME" > "$RUN_DIR/NAME.json"`.

## Step 1: Load the plan under subagent-driven-development, unmodified

First probe that `superpowers:subagent-driven-development` loads through the host's skill mechanism; if not, STOP and tell the user (nothing to delegate to). Follow its own Setup exactly (workspace, ledger, plan read, pre-flight scan). `$CWD`, `$PLAN_FILE`, `$TASK_N`, and `$BRIEF_FILE` are values it already holds at each task's implementer dispatch — read them, never invent them.

**No-config check, before the start step: MANDATORY: read [`references/config-check.md`](references/config-check.md) in full and run its block 1 once per plan.** It runs `config-status`, asks the owner at most once when no lanes exist (run ai-kit-spec-config now, run once on the session model, or stop) before any commit moves, and records `CONFIG_CHECK=` in the plan's scalar file so a resumed run never asks again (a fresh start checks again). Load it at three points only: here, for block 3 in session-model mode (Step 2), and for its notice line at Step 5.

Before the first task, start the plan's unit: **MANDATORY: read [`references/start-step.md`](references/start-step.md) in full and run its block once** (`fold.py start --plan`; it handles every refusal). superpowers' planning skills commit the spec and plan before this step; `start` carries those local-only commits onto the unit branch (each that touches the plan file or the spec on the plan's `**Spec:**` line). The plan already exists when this skill runs, so this skill never briefs a plan writer and never runs `fold.py boundary --next` (NEVER). A project that briefs its superpowers plan writer does that before the plan exists, from its own instruction file, and hands over the lite block of [`references/lite-block.md`](references/lite-block.md) too when its executor pick is lite.

After the Task paths block prints `SCALARS`, record the start commit once (later tasks keep it, and Step 5 clears it once the unit is folded, so a later run of the same plan records its own):
`[ -n "$FOLD_BASE" ] || printf 'FOLD_BASE=%s\n' "$(git -C "$CWD" rev-parse HEAD)" | tee -a "$SCALARS"`;
after a yes to running without the unit flow, also `printf 'UNIT_FLOW=0\n' | tee -a "$SCALARS"`.
If the plan's last `### Task` has no fold step in a real heading or checkbox outside fences, add a final todo `Fold the plan's commits (ai-kit-project-rules)` to subagent-driven-development's task list. Never edit the plan file.

Recognize the legacy `ai-kit-commit-fold` marker and the phrase `Fold the plan's commits` as fold steps. A generic `ai-kit-project-rules` mention alone is not a fold step.

## Task paths (the first action for every task)

Run once per task, before the wake block: it computes the task's paths, checks for a resume state file and appends
everything to the plan's scalar file. Fill the first two lines from Step 0 and Step 1 (a fresh shell holds
nothing); the guard stops on an empty or placeholder value. **Record the printed `SCALARS` as the loader's
literal.**

```bash
SKILL_DIR="<Step 0 SKILL_DIR>"; SHIM="<Step 0 SHIM>"; TOOLS_PY="<Step 0 TOOLS_PY>"
CWD="<Step 1 CWD>"; PLAN_FILE="<Step 1 PLAN_FILE>"; TASK_N="<Step 1 TASK_N>"
for n in SKILL_DIR SHIM TOOLS_PY CWD PLAN_FILE TASK_N; do case "${!n}" in ""|"<"*)
  printf 'ERROR: %s is empty or a placeholder -- fill it from Step 0/Step 1\n' "$n"; exit 1 ;; esac; done
QUOTA_PATH="$(python3 "$TOOLS_PY" cache-path --kind quota)"
PROJECT_KEY="$(python3 -c 'import hashlib,sys; print(hashlib.sha256("\n".join(sys.argv[1:3]).encode()).hexdigest()[:12])' "$CWD" "$PLAN_FILE")"
RESUME_STATE_PATH="$(dirname "$QUOTA_PATH")/superpowers-resume-${PROJECT_KEY}-task-${TASK_N}.json"
RUN_DIR="$(dirname "$QUOTA_PATH")/superpowers-run-${PROJECT_KEY}-task-${TASK_N}"
SCALARS="$(dirname "$QUOTA_PATH")/superpowers-run-${PROJECT_KEY}-scalars.env"
mkdir -p "$RUN_DIR"
if [ -f "$RESUME_STATE_PATH" ]; then RESUME_FOUND=1; else RESUME_FOUND=0; fi
for n in SCALARS SKILL_DIR SHIM TOOLS_PY CWD PLAN_FILE TASK_N QUOTA_PATH PROJECT_KEY RESUME_STATE_PATH \
  RUN_DIR RESUME_FOUND; do printf '%s=%s\n' "$n" "${!n}"; done | tee -a "$SCALARS"
```

## Arm the session wake (plans with two or more tasks)

**MANDATORY: read [`references/session-wake.md`](references/session-wake.md) in full, once per plan, before the
first task's implementer dispatch**, and run its arm block only when `$PLAN_FILE` holds two or more `### Task <n>`
headings. Do NOT load it for a single-task plan. It sets `WAKE_OWNED`, `WAKE_HOST` and `WAKE_ID` for every later
task; a failed or refused arm never fails the run.

## Step 2: Before each task's implementer dispatch — resolve the injection

**Before touching any exclusion-set variable, ask:** is this exclusion permanent (auth, config, real error) or
same-wave only (quota)? Mislabeling it either retries a broken candidate forever or locks out a recovered one.

The state is three sets (permanent exclusions, this wave's tried keys, the derived unions passed to
`resolve-injection`) plus the scalars `$FIX_ROUND`, `$LAST_DISPATCHED_KEY` and `$ESCALATION_ANCHOR_KEY`.
**MANDATORY: before writing or reading any exclusion-set variable or the resumable-state file, read
`references/state-management.md` in full** — it names every variable, its initial and resume values, and the exact
resumable-state bash.

Step 2 runs once per task, before its first dispatch, and again only for a resume without a pinned `injection_json`, a trust-local yes, or the Rounds 4–5 re-resolution (Step 3). A restored `injection_json` is pinned ([`references/state-management.md#pinned-resume`](references/state-management.md#pinned-resume)). Fix rounds 1–3 reuse the task's `$INJECTION_JSON` unchanged. **Session-model mode:** when the scalar `CONFIG_CHECK` is `once` or `notice`, run block 3 of `references/config-check.md` in place of the `resolve-injection` block for every task (it writes `$RUN_DIR/INJECTION_JSON.json` with mode `native` and an empty key, runtime and model, and records `INJECTION_MODE=native`); the rest of Step 2 and Step 3 run unchanged, so the task dispatches natively with `model` omitted (the session model).

**Resume check — before any resolution** (a re-invoke starts here with no memory; the task-paths block printed `RESUME_FOUND`): run [`references/state-management.md#pinned-resume`](references/state-management.md#pinned-resume) — Seed on `RESUME_FOUND=0` (never from the quota-wake prompt), Restore on `RESUME_FOUND=1`. A pinned injection goes straight to Step 3, reusing the existing `$PROMPT_FILE` (switch only its WRITE sentence to APPEND; never recompose the objective). Seed's `REUSE_FIX_INJECTION` marker instead goes straight to Step 3's Rounds 1–3 path, using the task ledger for the fix-round brief and findings as described there, without resolving or replacing even a session-model injection. Otherwise run the rest of this step on the restored values, then apply Step 3's first-matching round table for a restored `$FIX_ROUND >= 4`.

Right after that skill's `scripts/task-brief PLAN_FILE N` writes `$BRIEF_FILE`:

```bash
BRIEF_FILE="<the path task-brief wrote>"
PRIOR_REASONS_JSON="$(cat "$RUN_DIR/PRIOR_REASONS_JSON.json")"
WAVE_REASONS_JSON="$(cat "$RUN_DIR/WAVE_REASONS_JSON.json")"
EXCLUDED_KEYS_JSON="$(cat "$RUN_DIR/EXCLUDED_KEYS_JSON.json")"
EXCLUDED_REASONS_JSON="$(python3 -c 'import json,sys; a=json.loads(sys.argv[1]); a.update(json.loads(sys.argv[2])); print(json.dumps(a))' \
  "$PRIOR_REASONS_JSON" "$WAVE_REASONS_JSON")"
INJECTION_JSON="$(python3 "$SHIM" resolve-injection --cwd "$CWD" --task-file "$BRIEF_FILE" \
  --quota-path "$QUOTA_PATH" --exclude-keys-json "$EXCLUDED_KEYS_JSON" \
  --excluded-reasons-json "$EXCLUDED_REASONS_JSON" --fix-round "${FIX_ROUND:-0}")"
INJECTION_RC=$?
[ "$INJECTION_RC" -eq 0 ] || { echo "resolve-injection exit $INJECTION_RC"; exit "$INJECTION_RC"; }
printf '%s' "$INJECTION_JSON" > "$RUN_DIR/INJECTION_JSON.json"
INJECTION_MODE="$(python3 -c 'import json,sys; print(json.loads(sys.argv[1])["mode"])' "$INJECTION_JSON")"
for n in BRIEF_FILE INJECTION_MODE; do printf '%s=%s\n' "$n" "${!n}"; done | tee -a "$SCALARS"
```

**Non-zero exit or an untrusted-project-config line** (`resolve-injection exit 2`; stderr `ai-kit-spec: ignoring untrusted project-local config <path>; ...`): **MANDATORY: read [`references/resolution-stops.md#owner-stop`](references/resolution-stops.md#owner-stop)** for the stop, the one-per-run `trust-local` ask and the re-run. (NEVER index).

**Restored `$FIX_ROUND >= 4` with no pinned `injection_json`:** after a zero exit and the trust handling above, apply Step 3's first-matching round table. Session-model mode and session fallback keep their native injection; native on Claude Code uses Superpowers' own bump. For all other modes, this result supplies only `ladder_keys`: skip the mode branch below and run `references/escalation.md`'s resolve block before dispatch.

**Branch on `$INJECTION_MODE` before reading any other field.** Only `native` and `external_cli` carry
`key`/`runtime` (`$INJECTION_KEY` is the ladder key such as `codex/terra`, `$INJECTION_RUNTIME` the runtime id,
empty for the session default); both come from one routing decision, never a stored field. A route of `unverified`
still dispatches as `external_cli`: the model list was unavailable, so nothing checks the model first, and stderr
prints `ai-kit-spec: dispatching <key> unverified: ...`.

```bash
INJECTION_JSON="$(cat "$RUN_DIR/INJECTION_JSON.json")"
if [ "$INJECTION_MODE" != "quota_exhausted" ] && [ "$INJECTION_MODE" != "no_candidate" ]; then
  INJECTION_KEY="$(python3 -c 'import json,sys; print(json.loads(sys.argv[1])["key"])' "$INJECTION_JSON")"
  INJECTION_RUNTIME="$(python3 -c 'import json,sys; print(json.loads(sys.argv[1]).get("runtime") or "")' \
    "$INJECTION_JSON")"
  printf 'INJECTION_KEY=%s\nINJECTION_RUNTIME=%s\n' "$INJECTION_KEY" "$INJECTION_RUNTIME" | tee -a "$SCALARS"
fi
```

- **`no_candidate`, `quota_exhausted`** — **MANDATORY: read [`references/resolution-stops.md#owner-stop`](references/resolution-stops.md#owner-stop)** (reason-to-fix list, the `any_quota_recoverable` gate, the resumable-state write). Do NOT load it for any other mode at this mode check.
- **Otherwise** `$INJECTION_JSON` carries `mode`, `key`, `runtime`, `model`, `ladder_keys`, `effort` (absent, so empty, for the session fallback and session-model mode), and for
  `external_cli` also `service_tier` and `pool`. Go to Step 3 and apply its first-matching round table.

## Step 3: Dispatch the implementer — apply the injection

The (runtime, model) pair contract and the native-versus-subprocess routing are defined in `ai-kit-spec-config` and `ai-kit-spec-review`; `$INJECTION_MODE` is that routing's result, never re-decided here.

**At the start of every fix round, in either mode, increment `$FIX_ROUND` and set
`ESCALATION_ANCHOR_KEY="$LAST_DISPATCHED_KEY"` first** (block below; new rounds only, never on a resume,
a re-invoke that kept its scalars or a Step-2 re-entry, which keep the round and anchor; at 4 or more apply the table below). Rounds 1–3 keep `$INJECTION_JSON` and skip Step 2. A failed dispatch gets no same-round re-dispatch, except the flagged-lane switch ([references/resolution-stops.md#owner-stop](references/resolution-stops.md#owner-stop)). What a round dispatches, new or restored, first matching row wins:

| Case | Dispatch |
|---|---|
| Pinned `injection_json`, any round | the saved injection, unchanged |
| Rounds 1–3 | the task's `$INJECTION_JSON` |
| Rounds 4–5, session-model mode or session fallback | the same native injection, no escalation or bump |
| Rounds 4–5, `native` on Claude Code | subagent-driven-development's own model bump |
| Rounds 4–5, any other mode | only the result of `references/escalation.md`'s resolve block |

**Session fallback (`"fallback": "session"` in `$INJECTION_JSON`), checked before the escalation and native rules below:** an exception inside the native branch below, never a second launch path. It then dispatches through the native branch below unchanged, with its `model` as the `Agent` tool's `model` on Claude Code (omitted when empty: the session model); relay the stderr notice of its first selection to the owner; a pinned resume keeps the saved injection ([`references/resolution-stops.md#owner-stop`](references/resolution-stops.md#owner-stop), [`references/state-management.md#pinned-resume`](references/state-management.md#pinned-resume)).

**Rounds 4–5 capability escalation (`external_cli`, and `native` on every host but Claude Code).**
At `$FIX_ROUND >= 4` after the increment, or restored at 4 or more by a resume with no pinned
`injection_json` (a pin always re-dispatches unchanged), subagent-driven-development requires "a fresh implementer on a more capable model". **MANDATORY: read `references/escalation.md` in full before composing or dispatching
the round and before computing `$ESCALATION_EXCLUDE_JSON`**: the floor is relative to
`$ESCALATION_ANCHOR_KEY` (the dispatch that got stuck), never to the key Step 2 just picked, and is
applied before the round's dispatch, never after a failed one. An empty or unknown anchor is an owner
stop ([`references/resolution-stops.md#owner-stop`](references/resolution-stops.md#owner-stop)).
Do NOT load it at rounds 1–3. In session-model mode, or when the task's injection carries the session fallback, rounds 4–5 run on the session model with no ladder escalation and no model bump; the escalation rule above applies to the other modes named in its heading, not native on Claude Code. The session fallback keeps its injection's `model` (a picked one, or empty for the session model). The stuck lane's `escalate_runtime` and `escalate_model` flags decide whether, and along which kind, the round moves (`references/escalation.md`).

```bash
FIX_ROUND=$((FIX_ROUND + 1)); ESCALATION_ANCHOR_KEY="$LAST_DISPATCHED_KEY"  # new round only, never on a resume
printf 'FIX_ROUND=%s\nESCALATION_ANCHOR_KEY=%s\n' "$FIX_ROUND" "$ESCALATION_ANCHOR_KEY" | tee -a "$SCALARS"
```

**Record BASE.** Before each implementer dispatch, `printf 'TASK_BASE=%s\n' "$(git -C "$CWD" rev-parse HEAD)" | tee -a "$SCALARS"` (a pinned re-dispatch keeps it); subagent-driven-development's review package uses it as BASE.

**Clear the resume state when a dispatch succeeds** (a native subagent returned a report, or an `external_cli` dispatch classified `"ok"`; never before), so a re-invoke never restores a stale round or pin. It removes only
this task's own file, never the runner's lane file:

```bash
if [ -n "$RESUME_STATE_PATH" ]; then rm -f -- "$RESUME_STATE_PATH"; fi
```

Every implementer brief, native or `external_cli`, starts with this unit-brief line before the task text: `Unit brief: read .aikit/brief/SKILL.md in $CWD after the plan and spec; it lists the previous unit's changed files and the documents that mention them. If it is missing, says no brief, or names another unit, say so and continue.`

**Mandatory Ponytail for every implementation and fix**, including native follow-up messages and external dispatches: make the smallest complete change; reuse existing helpers and working patterns, check callers and test the change, and avoid speculative abstractions. Preserve the full scope, safety, and validation; report remaining and unverified risks. Give these instructions to every implementer; do not assume Ponytail is installed. Native launches get them from `print-guidance`; include them explicitly in native follow-up messages too.

**Gates and commit guard (both branches; the one input recipe).** At a task's first actual dispatch, that is whenever the loaded scalar `GUIDANCE_READY` is not `$TASK_N`, write `$RUN_DIR/gates.txt` with the project's gate commands and `$RUN_DIR/guard.txt` with the caller's commit-guard text, then record `GUIDANCE_READY`; later dispatches of the task reuse both files, and a fresh start of the plan clears `GUIDANCE_READY` (sources, deletes and the scalar line: [`references/state-management.md#gates-and-guard-inputs`](references/state-management.md#gates-and-guard-inputs)). Each branch passes only the files that exist: the native branch, a session-fallback dispatch included, runs the block below, launches only when that block exits 0 (a non-zero exit is an input error: stop for the owner through [`references/resolution-stops.md#owner-stop`](references/resolution-stops.md#owner-stop), naming the error line it printed); the `external_cli` branch runs the Dispatch block of `references/dispatch-external-cli.md`.

**`mode == "native"`:** this host's own subagent mechanism, unchanged, in this order:
1. Before every native launch, MANDATORY: read only [host-config audit](references/dispatch-external-cli.md#host-config-audit). Every native launch (the session fallback and a failed native launch included) runs one audit: before it `rm -f "$RUN_DIR/host-config-before.json"` and `python3 "$SHIM" host-config-audit --snapshot "$RUN_DIR/host-config-before.json"`, after it `python3 "$SHIM" host-config-audit --compare "$RUN_DIR/host-config-before.json"`, then `rm -f "$RUN_DIR/host-config-before.json"`; relay every `ai-kit-spec: observation:` line as an observation, never a stop ([host-config audit](references/dispatch-external-cli.md#host-config-audit)).
2. Launch after the guidance block below. The native brief carries the same unit-brief line above, then `$RUN_DIR/guidance.txt`. On Claude Code, pass `model` and `effort` as the `Agent` tool's `model` and `effort` parameters (omit each when empty) and record the returned agent identity; a nonempty `effort` that the tool's own schema lacks stops before the launch ([`references/resolution-stops.md#owner-stop`](references/resolution-stops.md#owner-stop)), never dropped. Fix-loop rounds 1–3 resume that same agent, or a fresh one on the same pair when the host cannot message it (fix-loop.md's route); its round 4/5 model bump is that skill's own. On any other host omit `model` (the session default).
3. Only when the subagent returned a report: run `printf 'LAST_DISPATCHED_KEY=%s\n' "$INJECTION_KEY" | tee -a "$SCALARS"` and clear the resume state, then classify the reported status: MANDATORY: read only [Native status](references/dispatch-external-cli.md#native-status). A failed native dispatch (for example an `Agent` model error) sets neither; it is subagent-driven-development's own (NEVER index); stop for the owner when that skill has no route ([`references/resolution-stops.md#owner-stop`](references/resolution-stops.md#owner-stop)).

The runner's real-home guard is not applicable to a native dispatch: the subagent runs in this session's own process.

```bash
GUIDE_ARGS=(--owner-config .aikit/config.toml)
[ -f "$RUN_DIR/gates.txt" ] && GUIDE_ARGS+=(--gates-file "$RUN_DIR/gates.txt")
[ -f "$RUN_DIR/guard.txt" ] && GUIDE_ARGS+=(--guard-file "$RUN_DIR/guard.txt")
python3 "$SHIM" print-guidance "${GUIDE_ARGS[@]}" > "$RUN_DIR/guidance.txt"
```

**`mode == "external_cli"`:** a subprocess through the supervised runner, with no live agent to resume: every
dispatch is a fresh implementer carrying the brief path, report-file path and findings, the report file being its
memory.

**MANDATORY: read [`references/dispatch-external-cli.md`](references/dispatch-external-cli.md) in
full before the first `dispatch-task` of a task and again before acting on its result.** Do NOT
load it for `mode == "native"`, except the host-config audit and Native status sections at the native call sites above. Its **Classify** step sorts the result
into `ok`, `quota_cycle`, `quota` or `real_error`, with **Schedule-or-stop** inside the quota classes. `ok` continues in Classify; whether every other outcome waits once or stops (the one-shot `quota_cycle` wait, `quota` with the runner's `stopped=hard-waits` and `stopped=cap`, `real_error`) is decided once in [`references/resolution-stops.md#owner-stop`](references/resolution-stops.md#owner-stop): **MANDATORY: read it before acting on any outcome other than `ok`**. Load set per outcome: `quota_cycle`, `quota` (unless the flagged switch moved the lane) and `real_error` also run the "Pinned-injection state write" of [`references/state-management.md`](references/state-management.md); only the one-shot wait reads [`references/quota-wake.md`](references/quota-wake.md) in full before it schedules or prints the wake.

## Step 4: Task review, fix loop, final review — unaffected

subagent-driven-development runs them unmodified on `$REPORT_FILE`; this skill's scope ends at Step 3 until the code review step and Step 5 and never touches review, adjudication, or the ledger. Hold its Finish (rulings, workspace delete, finishing skill) until Step 5 ends; a stop before then keeps the workspace.

## Code review (after the final review, before Step 5)

**MANDATORY: read [`references/code-review.md`](references/code-review.md) in full and run its rounds once the final whole-branch review passes.** At most 3 rounds on spec review's lanes; it passes when no CRITICAL or HIGH finding is open, and at the cap the owner gets the last report.

## Step 5: Fold the finished plan (after the final review, before the finishing step)

**MANDATORY: read [`references/fold-step.md`](references/fold-step.md) in full and run its block once the code review step passes.** The block verifies the approved reviewed HEAD's tree and runs `fold.py checkpoint --plan "$PLAN_FILE" --base "$FOLD_BASE" --final` (the unit's last checkpoint, with the fold step's range kept), or the standalone fold when `UNIT_FLOW=0`. After the checkpoint, follow the canonical Unit flow PR check linked in the fold-step reference before calling `fold.py ready --plan "$PLAN_FILE"` as a separate command: an unexpected missing PR on GitHub stops for recovery and retains the start state; a verified MVP target success skips `ready` and completes; `skipped (no consent)` keeps the start state; a valid draft is readied only after verification. A refusal stops the run and shows the report; never move the branch by hand. Only on terminal success, with outcome `done` or `nothing to do` (with `UNIT_FLOW=0`, the plain fold's `folded` or `nothing to fold`), clear the run's start scalars, `printf 'FOLD_BASE=\nUNIT_FLOW=\nCODE_REVIEW_ROUND=\n' | tee -a "$SCALARS"`, then clear `SEEDED_TASK` and remove the code review's run folder (the commands: `references/fold-step.md`, "Running it"), so the next run of this plan records its own; any other outcome keeps them for the re-run. superpowers' finishing step does not merge, push or open a PR for this unit: ai-kit's unit flow pushes, only with push consent, and readies the PR. A plan run inline, without this skill, runs the same three commands from the fold skill's `references/adapter-guide.md`. When the scalar `CONFIG_CHECK` is `once` or `notice`, print its notice line from `references/config-check.md` again after the fold block.

## Close the session wake

When the job ends (the final whole-branch review finished, which the caller runs, and the code review and Step 5 ended, or a stop listed in [`references/resolution-stops.md#owner-stop`](references/resolution-stops.md#owner-stop) ended the run) and only when `WAKE_OWNED=1`, run the close block in `references/session-wake.md` (never on the one-shot wait branch of Schedule-or-stop). When `WAKE_OWNED=0`, call nothing.
