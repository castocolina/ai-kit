---
name: ai-kit-gsd-spec-discuss
description: "Runs GSD /gsd-spec-phase then /gsd-discuss-phase for one phase, a range, a list or every undiscussed roadmap phase, writing NN-SPEC.md, NN-CONTEXT.md and NN-DISCUSSION-LOG.md. Use when asked to spec and discuss GSD phases in one run (\"spec/discuss phases 17-24\", \"run spec-phase and discuss-phase for every undiscussed phase\", \"--analyze --all --batch --assumptions\"), to settle what upcoming phases ship and how before planning them, to get phases ready for planning unattended with a decision ledger to review later, or to screen a phase's gray areas with advisory jev answers, even without naming the workflows. Two run modes, picked once: auto (after the owner's go-ahead) or interactive. Not for plan-phase or execute-phase, a single discuss question, listing assumptions without writing files, editing GSD config (ai-kit-gsd-curated-config) or a goal prompt on its own (ai-kit-spec-goal-prompt)."
---

# ai-kit-gsd-spec-discuss

Takes phases N..M through **spec** (the WHAT, `NN-SPEC.md`) then **discuss**
(the HOW, `NN-CONTEXT.md` + `NN-DISCUSSION-LOG.md`), one phase at a time, deciding gray areas
yourself with advisory help. It never plans or executes. Gray areas get an advisory answer from the
`decisions-advisor` skill when it is installed; your own reasoning decides (§3). Two run modes,
picked once in §0:
**auto** (spec `--auto`, discuss assumptions-mode) and **interactive** (spec without `--auto`,
discuss in standard mode with `--analyze --all --batch`, the user answering).

**The mindset:** you are the decider. jev's answers are cheap typed screens, not verdicts.
Your own reasoning against verified evidence is the final word and the most important input:
jev is often low-confidence, and sometimes confidently wrong. Stop the run only for a decision
that blocks other decisions *and* that nothing settles with high confidence; everything else is
decided provisionally and shown at the end.

## 0. Set up once per run

1. **Resolve this skill's scripts dir** (`S`), the fold skill's `FOLD_PY` and the project root
   `REPO` once, and use the printed literals:
   ```bash
   HERE="$(dirname "<absolute path of THIS SKILL.md>")"
   ROOTS=("$(dirname "$HERE")" "${CLAUDE_CONFIG_DIR:-$HOME/.claude}/skills" "$HOME/.agents/skills" \
          "${XDG_CONFIG_HOME:-$HOME/.config}/opencode/skills" "${CURSOR_CONFIG_DIR:-$HOME/.cursor}/skills" \
          "${PI_CODING_AGENT_DIR:-$HOME/.pi/agent}/skills")
   for d in "$HERE" "${ROOTS[@]}"; do
     for c in "$d/scripts" "$d/ai-kit-gsd-spec-discuss/scripts"; do
       [ -f "$c/phase_range.py" ] && { printf 'S=%s\n' "$c"; break 2; }; done; done
   FOLD_PY=""; for d in "${ROOTS[@]}"; do
     [ -f "$d/ai-kit-project-rules/scripts/fold.py" ] && { FOLD_PY="$d/ai-kit-project-rules/scripts/fold.py"; break; }; done
   GOAL_MD=""; for d in "${ROOTS[@]}"; do
     [ -f "$d/ai-kit-spec-goal-prompt/SKILL.md" ] && { GOAL_MD="$d/ai-kit-spec-goal-prompt/SKILL.md"; break; }; done
   printf 'FOLD_PY=%s\nGOAL_MD=%s\nREPO=%s\n' "$FOLD_PY" "$GOAL_MD" "$(git rev-parse --show-toplevel)"
   ```
   If it prints no `S=` line, **stop the run** (fail closed, like `edge_floor` exit 2). An empty
   `FOLD_PY` means the fold skill is not installed. An empty `GOAL_MD` means
   `ai-kit-spec-goal-prompt` is not installed. `<tmp>` below is a file prefix inside one run
   directory you create under the system temp dir; delete that directory after the end report.
2. **Resolve gsd-core** with its standard resolver (`references/gsd-run-resolver.md` inside
   the gsd-core install; it finds the repo's own `.claude/gsd-core/bin/gsd-tools.cjs` before any
   user-level install). The workflows dir is `<dir of gsd-tools.cjs>/../workflows/`. No
   gsd-core → stop with the resolver's own install hint. Print the resolved command
   (`node <path>/gsd-tools.cjs`, or the `gsd_run` executable itself on the resolver's PATH-shim
   branch) and use that literal in every later call, like `S`: shell variables never survive
   across calls, and the `gsd_run` executable stays on PATH only on hosts with `CLAUDE_ENV_FILE`
   (the resolver writes only a PATH export there). Later steps call
   it "the resolved GSD command". When the user passes `--ws <name>`, append `--ws=<name>` to
   every gsd-tools call (`query …` and `init …`), including the calls inside `spec-phase.md`
   (it does not parse `--ws` itself), and pass `--ws <name>` to the discuss workflows. A
   workstream can also be active without the flag (`GSD_WORKSTREAM` or the session pointer),
   so take the paths from gsd-core, never from a fixed `.planning/`: right after step 4's roadmap
   query and before any range selection, `init.phase-op` of the roadmap's first phase gives
   `state_path` and `phase_dir`; the parent of `phase_dir` is `<root>`, passed as
   `--phases-root <root>` to every `phase_range.py` call, and the `state_path` file is the one
   to commit. A roadmap phase with no directory yet gives `phase_dir: null` and an
   `expected_phase_dir`: use the parent of `expected_phase_dir` then. When neither is set, stop
   with the init output as the diagnostic. Output carrying `project_code` also stops the run:
   the scripts and the unit flow read only unprefixed `<P>-<slug>` directory names. After the
   range is picked, each selected phase's own `init.phase-op` must point under `<root>`;
   otherwise stop before any unit start.
3. **Decision help (optional):** ask the `decisions-advisor` skill and follow its SKILL.md for
   every gray area; it covers optional classifier use and approvals. A missing, disabled or failed
   classifier does not prevent independent advisor reasoning. For `needs_fallback`, follow the
   advisor's attempted-low policy; for no answer, reason independently from evidence (§3). If the
   advisor is unavailable, your own reasoning decides.
4. **Pick the range.** Before this first GSD command, save to `<tmp>-snapshot.txt` each path of
   `.planning/config.json` and `.planning/workstreams/*/config.json`, whether it exists, and
   `git -C <REPO> hash-object <path>` for each that does (tracked, untracked or ignored alike;
   step 9 compares, naming paths and change types, never values). Get
   the roadmap first, for every case: the resolved GSD command
   `query roadmap analyze > <tmp>.json`. Explicit `--from N --to M` or a list wins:
   `python3 "$S/phase_range.py" --roadmap <tmp>.json --phases-root <root> --from N --to M` (or
   `--list a,b`). Otherwise `python3 "$S/phase_range.py" --roadmap <tmp>.json --phases-root <root>`
   proposes phases with no phase dir, no
   CONTEXT or a SPEC newer than its CONTEXT (last commit time, the file's mtime when untracked;
   current checkout only), each with its reason. For a "SPEC newer" reason check
   `git log -1 -- <SPEC>` (Gotchas): if that commit only appended an amendment the CONTEXT already
   reflects, drop the phase from the proposal and say why; if it prints nothing (an uncommitted
   SPEC), keep the phase and say so (§1's tracked-and-clean check stops before discuss). Under an explicit request, first ask about every phase the script lists under
   `skipped` (executed or complete): one the user confirms joins the selection, its directory
   found under `<root>` like the others (none there, as for an archived phase: tell the owner
   and leave it out; never create one). A roadmap JSON holding `error` is GSD's failure payload
   (it still lists `phases: []`): the script exits 2 on it; stop the run with that message, as
   for any other exit 2 (its stderr JSON names the cause). Only after the skipped question, an
   empty selection from a good roadmap: report that no phase was selected and end before any
   per-phase query.
5. **Ask one question about the range**, only when needed (the run-mode ask in step 7 is
   separate): confirm or trim the proposed range.

**Branch checks, right after the range is known and before the first `fold.py start`** (both paths;
with an empty `FOLD_PY` skip them and say so). They run before step 6 because
`query phase.mvp-mode` and later GSD queries may write a normalized legacy config back (GSD's own
loader; steps 2 and 4 may already have done so).

   a. The read-only where-am-I step of `references/branches.md`: it saves
      `python3 <FOLD_PY> show --all --repo <REPO>` to the run file `<tmp>-units.txt` (the same
      `<tmp>` prefix as step 4's `<tmp>.json`) and prints the current branch, the stack and the
      branch holding each phase's documents. Automatic proposals only (never an explicit pick):
      step 4 read only the checkout, so for a phase whose `docs` line names its own unit's branch,
      apply step 4's rule on that ref (`git -C <REPO> log -1 --format=%ct <unit branch> -- <path>`
      for the SPEC and the CONTEXT); drop it when its CONTEXT is current there and say why. If
      nothing is left, end before the preflight.
   b. `python3 <S>/branch_preflight.py --repo <REPO> --gsd "<the resolved GSD command>" --fold-py <FOLD_PY> --phases <the range, comma-separated> --units <tmp>-units.txt`,
      adding ` --ws <name>` when the run is workstream-scoped (the §0 step 1 literals, never a
      shell variable; the resolved GSD command then also ends in `--ws=<name>`).
   c. Workstream-scoped also covers GSD selecting a workstream itself: no `--ws`, but step 2's
      `phase_dir` or `expected_phase_dir` lies outside `<REPO>/.planning/phases`. The unit flow
      reads only that root folder, so in a workstream-scoped run a phase directory outside it (the
      script refuses one under `--ws`) or any `deferred` line stops the run; never create a root
      stand-in.
   d. Exit 1: show every `refused` line and stop the run; move no branch, edit no stack record,
      write no config. Exit 2: say the check could not run and stop the run.
   e. A `deferred <N>` line (phase N has no directory yet): write and start nothing now; note N as
      deferred and go on with steps 6 to 9, so the auto path's go-ahead (step 9) comes before any
      write or branch change. When the run reaches phase N in §1, after that go-ahead (on the
      interactive path, once the range and run-mode answers are in), in this
      order: create only the directory, `mkdir <REPO>/.planning/phases/<P>-<slug>` (the slug rule
      and the `project_code` stop: `references/branches.md` § Create a missing phase directory),
      and write nothing in it; then the where-am-I step again, the script again for phase N,
      `start`, `guard` and the branch check of §1, then the first write. A second `deferred`,
      exit 1 or exit 2 stops the run.

6. **Read MVP mode once, per phase:** the resolved GSD command `query phase.mvp-mode <N>`
   (`active` true → MVP branch). This one query is the single source for both the quality
   rule (§5) and the run-mode recommendation in step 7 — do not read `workflow.mvp_mode` a
   second way. If the query does not run (non-zero exit or no JSON), fall back to the
   resolved GSD command `query config-get workflow.mvp_mode --default false --raw`
   (Gotchas).
7. **Pick the run mode** (§1–§2).
   - With the skill's `--auto` flag: auto path. A mode the request already states in plain words
     ("unattended", "in auto mode" → auto; "interactively", "I will answer" → interactive) is
     taken the same way, with no question; step 9's go-ahead still applies to every auto run.
   - Otherwise derive the recommendation first: read the project mode — the resolved GSD command `query config-get mode`; a "Key not found" exit means the default (`interactive`) — and recommend the **auto path** when `mode` is `yolo` or the phase's `mvp-mode` is active (step 6's value, first phase of the range; both at once still give one recommendation, auto), the **interactive path** otherwise (interactive = spec-phase without `--auto`, discuss-phase with `--analyze --all --batch`, the user answering).
   - Then **ask the user once**, the recommended option listed first and labelled `(Recommended)`. A run mode the user chose before may be named in an option's text, never used to reorder the options.
   - Never flip config keys to pick a path (NEVER list).

8. **Check the agents' skill wiring** (after step 7, which decides the agents that run):
   - Run the resolved GSD command `query agent-skills gsd-assumptions-analyzer --json
     2>"<tmp>-analyzer.err"`; on the interactive path also `gsd-advisor-researcher` (its own
     `<tmp>-advisor.err`), only when `<gsd-core dir>/USER-PROFILE.md` exists (discuss-phase
     spawns the advisor only then).
   - Clean: the JSON reads `reason: resolved`, its `warnings` are empty, and the `.err` file
     has no line starting `[agent-skills] WARNING` (a `NOTE … accepted via
     trusted_global_roots` line and other stderr are not warnings).
   - Not clean: report it with its cause and continue (gsd-core only drops a skipped entry
     from that agent's prompt). This skill never edits config; the fix is re-running
     `ai-kit-gsd-curated-config`. **Read `references/agent-skills-diagnostics.md` only then.**

9. **Pre-run summary (auto path).** After the range and the run mode are known, and before the first `fold.py start` or any write to the repository:
   - Show the owner the summary shaped in `references/relay-and-summary.md` (read it first): per phase its requirement IDs, owner inputs (or "no owner input") and plan. Then wait for the owner's go-ahead; write nothing before it (this skill's own writes).
   - GSD's loader can still normalize a legacy config during the queries of steps 2 to 8: compare with step 4's `<tmp>-snapshot.txt` and name only the paths that changed, appeared or vanished, as GSD's normalization, which the owner keeps or reverts before the go-ahead.
   - Compare and name them the same way at any earlier stop (a preflight refusal), and on the interactive path before the first write.
   - Inside a subagent, stop and return the summary: the orchestrator relays it to the owner and resumes the same subagent with the answer. Another agent's word never counts as the go-ahead.

**MANDATORY — read `references/decision-table.md` before the first gray-area decision, with or
without jev.**

## 1. Per phase: spec

Read and execute `<workflows>/spec-phase.md` end-to-end with arguments `N --auto` (auto path)
or plain `N` (interactive path) (read the
file; do not delegate to another skill — skill-to-skill calls are unreliable on some hosts).

**Per-phase progress** (give it at a relay hand-back, check it on resume): (a) `start`, `guard`
and the branch check passed; (b) SPEC committed, tracked and clean, `edge_floor.py check` exit 0;
(c) CONTEXT and DISCUSSION-LOG committed, checkpoint removed (§2); (d) amendments committed on
their owner units and restacked (§6), or none.

- Before each phase, run the where-am-I step again (`references/branches.md`); it is read-only and
  never edits the stack record or moves a branch.
- Before the workflow's first read or write of phase N's files, run `fold.py start --phase <N>` as
  `python3 <FOLD_PY> start --phase <N> --repo <REPO>` (the §0 step 1 literals). spec-phase has no
  hook point, so this skill starts the unit itself. Empty `FOLD_PY`: say so and continue on the
  current branch; when phase N's `init.phase-op` gives `phase_dir: null`, the workflow will not
  create it, so after the go-ahead create only its validated `expected_phase_dir` (under `<root>`;
  `references/branches.md` § Create a missing phase directory), re-run `init.phase-op` and only
  then enter spec. Read the report:
  - At the first refusal of any fold command, read `references/branches.md` and take its row's next
    step; the rows below are the short form.
  - `refused no_trunk`: run `git -C <REPO> fetch` once, then re-run `start`. Same as the fold
    skill's next step for that reason.
  - Still `refused no_trunk`, or `refused no_remote`: blocks nothing (the work stays local). Append
    one ledger line `unit flow off for phase <N>: <reason>` (§4), print it, show it again in the
    end report, and continue on the current branch.
  - `refused stale_parent`: the newest unmerged unit's branch is gone. Show the report to the owner
    and stop the whole run; never append a `unit flow off` ledger line for it and never recreate the
    branch.
  - `refused unrecorded_head`: HEAD is an unrecorded branch with commits the trunk lacks. Show the
    listed commits to the owner and stop the whole run.
  - `bad_checkpoint: phase dir not found` (a proposed phase has no directory yet; exit 2): create
    only the directory (`references/branches.md` § Create a missing phase directory), then run
    `start` again; this does not stop the run. If that run still refuses, handle it by the other
    rows.
  - Any other refusal whose `references/branches.md` row ends in a stop (`wrong_parent`,
    `unrecorded_branch`, ...), a refusal with no row there, or a non-zero exit with no report:
    show the report and stop before any write: stop the whole run, since a later phase stacks on
    this one.
- Unit flow off (an empty `FOLD_PY` or a `unit flow off` line): before the first write, the
  resolved GSD command `query config-get git.branching_strategy --default none --raw` must print
  `none`; otherwise GSD's own commit creates or switches a phase branch, so show the owner and
  stop the run, changing no config.
- After `start` passes: `python3 <FOLD_PY> guard --phase <N> --repo <REPO>`, then
  `git -C <REPO> branch --show-current` must print the branch of unit `phase-<padded N>` in a fresh
  `python3 <FOLD_PY> show --all --repo <REPO>`; otherwise show both and stop the whole run. Only
  then does the workflow read or write phase N's files. Before the workflow updates an existing
  SPEC, CONTEXT, DISCUSSION-LOG or shared planning file, `git -C <REPO> status --porcelain --
  <path>` must print nothing; otherwise show the owner the pre-existing change and stop.
- An existing SPEC can be reused (`references/spec-step.md` § A reused SPEC), and the workflow
  then skips its commit step. So before discuss, for a reused or a new SPEC,
  `git -C <REPO> ls-files --error-unmatch <SPEC>` must succeed and
  `git -C <REPO> status --porcelain -- <SPEC>` print nothing; otherwise show the owner the path and
  stop before discuss, never staging their edits.
- **Live-verify before you write a claim**: gsd-core config keys, workflow flags, the agents
  `init.phase-op` reports and installed versions go into a SPEC only from live output (CLI runs
  in a scratch dir); a SPEC sentence from memory is a defect.
- Where the workflow says "select the recommended default", run the open items through the
  jev (§3) and log them in the Interview Log (**MANDATORY — read
  `references/log-formats.md` before writing it**).
- **Edge Coverage is engine output, never hand-written.** At the workflow's Step 5.5, write the
  requirements into `<SPEC>`, run `python3 "$S/edge_floor.py" floor <SPEC>` in place of the
  workflow's own engine call, resolve its rows, and gate with
  `python3 "$S/edge_floor.py" check <SPEC>` (exit 1 = drift; re-run after every amendment). Exit 2
  fails closed (stop the run) unless it names a requirement-format error. **Read
  `references/spec-step.md` before Step 5.5**: the row states, `unclassified` rows,
  `response_language` and each exit 2.
- The workflow commits the SPEC itself. When `commit_docs` is false its commit returns
  `skipped`: stop and say so — the discuss step needs a committed SPEC — and never change
  `commit_docs` yourself.

## 2. Per phase: discuss

The **auto path** runs assumptions mode: read and execute `<workflows>/discuss-phase-assumptions.md`
with argument `N` — **never** pass `--assumptions` (routes to `list-phase-assumptions.md`, which
writes no files) and **never** pass `--auto` (it chains into plan-phase and auto-accepts Unclear
items). The **interactive path** runs `<workflows>/discuss-phase.md` instead, with arguments
`N --analyze --all --batch` (every gray area, 2–5 questions per turn) and with the user answering its prompts.
Its `discuss:pre` hooks can run the fold skill's `ai-kit-fold start` again; it reuses the open
unit, so run the branch check of §1 again after it, before the first write.

Where the workflow shows a trade-off table before a group, relay it as one header per option with pros and cons bullets, never a table. Start each interactive decision question with one line per named item saying what it is and who uses it (a subcommand, module, file or key the question names).

**Rules that hold in both paths:**
- Skip the workflow's `auto_advance` step regardless of config — the skill never plans or
  executes, and automatic mode can dispatch plan-phase there without changing the user's
  settings.
- One discuss commit per phase (spec-phase's own SPEC commit is the phase's spec-step commit, so a phase has two commits: the SPEC, then this one): write CONTEXT + DISCUSSION-LOG (**MANDATORY — read
  `references/log-formats.md` first**), then
  the resolved GSD command `query commit "docs(NN): ..." --files <CONTEXT> <LOG>` on the phase's own
  unit; an amended file of another phase, and a shared planning file, goes on its owning unit (§6).
  This commit **replaces** the commit command of the workflow's `git_commit` step, not its cleanup:
  the commit counts only when its result is `committed` and `git -C <REPO> show --name-only HEAD`
  on the phase's branch lists both CONTEXT and DISCUSSION-LOG. Only then remove that phase's
  `<padded N>-DISCUSS-CHECKPOINT.json` as the step does (interactive path; the assumptions
  workflow writes none) and count the phase as discussed. On
  `skipped`, a partial commit or a failure, keep the checkpoint, report the real state and stop
  before the next phase or the goal render. The single
  end-of-range `state.record-session` **replaces** its per-phase `update_state` step (skip per
  phase, like `auto_advance`) — never commit or update STATE.md twice per phase.
- jev and analyzer per path: in the interactive path the user answers the workflow's
  prompts, and jev only screens the items the user asks it to screen (§3); in the auto
  path jev is asked about every open item, per the rules below.

**Auto path only** — encode the user's `--analyze --all --batch` intent yourself:
every analyzer area in one pass; 2–3 alternatives per Likely/Unclear item with best and easy
marked; all the phase's questions in one jev request (its SKILL.md says how items are sent).
Pre-answer the workflow's prompts by rule (in the interactive path these are only the
recommended defaults you offer the user):
- existing CONTEXT → "Update it" (in place, additively — locked decisions stay verbatim);
- existing plans → "Continue and replan after";
- todos → fold those the workflow's own threshold selects (gsd-core's workflow constant for a
  todo worth folding; the value read: Evidence);
- assumptions → "Yes, proceed" only after every Unclear item got a jev answer or your own reasoning.

**Spawn the analyzer** (`gsd-assumptions-analyzer`) through the host's subagent mechanism when
the workflow's init output (`init.discuss-phase-assumptions`, like `init.phase-op`) reports it
installed. Resolve the analyzer model separately, the way
`discuss-phase-assumptions.md` does — `init.phase-op` does not carry it:
the resolved GSD command `query resolve-model gsd-assumptions-analyzer --raw`. Omit `model`
when that value is `inherit` or empty. No subagent support → run the brief inline and say so
in the DISCUSSION-LOG.

**MANDATORY — read `references/analyzer-brief.md` before spawning; fill every placeholder.**
The analyzer returns "Jev question" lines. `gsd-assumptions-analyzer` and
`gsd-advisor-researcher` never call jev, even when `decisions-advisor` is wired into them.
Asking jev and the log belong to the orchestrator (this skill).
In the interactive path, when discuss-phase spawns `gsd-advisor-researcher`, the orchestrator
adds this one sentence to the advisor's spawn prompt: "Do NOT call decisions-advisor yourself,
even when it is among your agent skills." In the interactive path the analyzer runs only when
the user asks for it; otherwise the user answers the workflow's prompts directly.

**Interactive relay (one subagent per phase).** On the interactive path a phase may run in its own subagent, which verifies facts, drafts, and spawns the analyzer only when its own tool list offers a subagent tool (Claude Code nests by default; opencode and pi do not), else runs it inline and says so. A subagent cannot ask the user: it stops and returns the owner's questions in batches of 2 to 5 for one phase. The orchestrator asks the owner and resumes the same subagent with the answers. Where the host cannot resume a subagent, run the phase inline in the orchestrator and say so; never start a second subagent that re-derives the first one's work. A phase with no owner question runs to its commit without a stop. Read `references/relay-and-summary.md` before the first relay (batch shape, host resume mechanisms and their sources).

## End of range (after the last phase, or at an early stop)

After the range: the resolved GSD command `query state.record-session --stopped-at "..." --resume-file <last CONTEXT>` and a `docs(state)` commit (step (4) below). An early stop (a blocking question, §4, or any other stop after the unit flow started) runs the same `state.record-session` with the stop reason in `--stopped-at` (`--resume-file` only when a CONTEXT was written), with its own `docs(state)` commit, even when no phase was committed. Both `docs(state)` commits, after the range and at an early stop, go on the lowest open unit (§6). A `start` refusal that stops the run (§1) stops before any write: no `state.record-session` and no commit; show the report and the stop reason instead. So does a stop from a `guard` or branch-check mismatch, a dirty file or an owner's uncommitted edit; an early stop whose record-session prints `error`, or whose commit returns `skipped`, commits nothing and reports the real state.

**End of range, in this one order:** (read `references/branches.md` § End of range before (1))
- (1) With a prompt to prepare (the hand-off below): `start`, `guard` and the branch check of §1
  for the top phase of the range, then render the goal file there without committing it (only
  the top unit holds every phase's documents, and goal-prompt reads them from the checkout).
- (2) `start`, `guard` and the branch check for the lowest open unit.
- (3) `state.record-session`, only after `git -C <REPO> status --porcelain -- <state_path file>`
  prints nothing on this branch (unit flow off included); a pre-existing change: stop and report
  it, writing and staging nothing. Output holding `error` (with no STATE.md `state_path` is null and GSD
  prints `{"error": "STATE.md not found"}`, exit 0): skip (4) and (5) and report the goal file
  as untracked.
- (4) one `docs(state)` commit of the `state_path` file and the goal file. Its path list is the
  `state_path` file plus every goal file render actually wrote (none on the interactive path or
  when no prompt was prepared; one per contiguous run for a gapped set). It counts only as
  `committed` with every listed path in `git -C <REPO> show --name-only HEAD`; skipped, partial or
  failed: stop before (5) and report which files stay uncommitted.
- (5) `restack`.
- (6) `start --phase <lowest>`, `guard` and the branch check (`<lowest>`: the range's lowest phase).
- (7) a fresh where-am-I and the end report.

With the unit flow off (a `unit flow off` ledger line, or an empty `FOLD_PY`) every `start`, `guard`, branch check and `restack` of this order is skipped and the report prints `checkout: <current branch> (unit flow off)`.

**Hand off to goal-prompt (auto path only).** At step (1) of the end-of-range order above, prepare the autonomous-run prompt for the discussed range. Read the SKILL.md at the §0 step 1 `GOAL_MD` literal and follow it (no skill-to-skill call, as in §1). Supply its answers instead of its four questions: the work set is the discussed phases in numeric order, the target host is the current host, `native_execution` comes from this run's decisions (default false), mockups are none, and its optional owner run-rule fields are set only where a source states them. Render takes only one contiguous roadmap run and never a workstream's roadmap: a gapped set or a workstream run follows `references/branches.md` § End of range; never widen the set. The rendered file is committed with STATE in step (4) of that order, on the lowest open unit (§6), then the run ends with the end report; stop earlier only on a blocker. Empty `GOAL_MD`: say goal-prompt is not installed and end the run with the end report. A range in which no phase was discussed prepares no prompt and says so.

**End report.** End the run with the branch block of `references/branches.md`, five fields in this
order: `checkout:` the branch the checkout is left on (the lowest phase's unit after step (6); with
the unit flow off, `checkout: <current branch> (unit flow off)`); `stack:` with the `show --all`
lines (order and tips); one `docs <N>:` line per phase naming the branch that holds its SPEC and
CONTEXT; `goal file: <path> on <branch>` (or `goal file: none`); and `unit flow off:` with every
such ledger line (or `unit flow off: none`). The values come from the fresh where-am-I after the
final switch, never from memory. With an empty `FOLD_PY` the report still prints all five fields:
`checkout:` the current branch, `stack: none (fold not installed)`, each `docs <N>:` the current
branch, and `unit flow off: fold not installed`. With an empty `GOAL_MD`, or a range that prepared
no prompt, `goal file: none` and the report is still printed.

## 3. Asking jev

Ask decisions-advisor for each gray area; it may use the optional classifier. If the classifier is
absent, disabled or gives no answer, the advisor still reasons independently. Ask jev with one item
per gray area when the advisor chooses classification, shaped as the classifier's SKILL.md documents (a `choice` with neutral
options, a `noul` or a `score`), summaries only. Each step that has open items (spec and discuss
separately, §1–§2) is one jev request; how to call it and its approval are §0 step 3.

- A confident answer is advisory evidence for the row that decides (`references/decision-table.md`),
  logged with its confidence. It is never the decision on its own.
- jev not installed, switched off or no answer → decisions-advisor reasons independently against
  the SPEC, earlier CONTEXT files and live facts (or **own reasoning** if the advisor is unavailable);
  `needs_fallback` or an item error → the decisions-advisor SKILL.md says who
  decides the step's low items (decision-table row 4 and the reconcile order above its list). Log
  the decider (`references/log-formats.md`), and ledger it when it blocks nothing.
- Describe options **neutrally**. Labelling one "best" or "easy" just echoes your framing back.
- A confident answer that contradicts verified evidence or a locked decision gets one second
  opinion (jev's SKILL.md says how; decision-table row 3; worked cases in
  `references/worked-examples.md`).
- jev is not deterministic (the same item can score differently on a re-ask). Never treat a
  single number as stable.

## 4. Ledger and stop rule

Keep the ledger in a run file under the system temp dir (`tempfile.gettempdir()`), appended as
you go, and mark each ledgered row in the committed DISCUSSION-LOG ("own reasoning … ledger" or
"advisor … ledger").
"Blocking" = another decision **in this run** depends on it; an item that only blocks later
planning is ledgered with `Blocks: <what>`. User-owned preconditions (land or shelve a branch)
go on the ledger. An item that would change or contradict a **user-locked** decision is
decided provisionally and flagged "needs confirmation" — never a silent override; an answer
that agrees with the locked decision without a preceding conflict is not flagged (decision-table row 1, same rule).
After a confident first answer conflicts with the lock and the second opinion is low, keep the lock verbatim;
flag the disputed advice `needs confirmation` in both the ledger and the DISCUSSION-LOG, not the lock itself,
and do not label jev overridden. A confident second opinion siding with the lock instead needs no flag and
logs the first answer as **jev overridden**. The ledger is a
temp file; after a context reset, resumption relies on the "own reasoning … ledger" and "advisor … ledger" marks in
the committed DISCUSSION-LOGs.

Stop only for blocking × unresolved; show that question **with** the ledger. Otherwise print
the ledger at the end. Full matrix: `references/decision-table.md`.

## 5. Quality rule (goes into every brief)

- `mvp-mode` inactive: **the best design wins over the smallest diff.**
- `mvp-mode` active: the simpler design wins, as long as it does not lower what reaches the
  product's user.
- Ponytail-style "least code" findings decide *how* code is written, never *which* design wins.

## 6. Live facts and cross-phase amendments

A fact found in phase K that contradicts phase J's SPEC/CONTEXT, `REQUIREMENTS.md` or `ROADMAP.md` amends them, dated, with the markup in `references/log-formats.md`. Each file is committed on the branch of the lowest open unit that owns it, then the units above are restacked: J's SPEC and CONTEXT on J's unit; `REQUIREMENTS.md`, `ROADMAP.md`, STATE.md, todos, config and the goal file on the lowest open unit (the first line under `stack:` in the where-am-I output whose unit id starts with `phase-` and whose state is `open`; a `finished` or `ready` unit never receives them, and with no such unit they go on the current branch). When J has no `open` unit (finished, ready, merged or none), J's amended files go on the lowest open unit too: ledger them and name them in the end report. Grep the other phases for the statement first. A coupling (K's decision constrains J's HOW) is handed to J's discuss. Worked example 5 shows a live fact amending earlier SPECs.

**One switch per owner unit, one restack per phase step.** Batch the step's writes by owner unit, lowest first: `python3 <FOLD_PY> start --phase <J> --repo <REPO>`, `python3 <FOLD_PY> guard --phase <J> --repo <REPO>`, then `git -C <REPO> branch --show-current` must print J's unit branch from `show --all` (otherwise stop) before one commit of J's files with the resolved GSD command `query commit`; the same for the next owner unit up; then one `python3 <FOLD_PY> restack --repo <REPO>`, which after a commit on a lower unit pushes nothing in that run, its trunk cascade included (a restacked unit that was pushed before waits as `pending`; a never-pushed unit stays unpushed); then `python3 <FOLD_PY> start --phase <K> --repo <REPO>`, `python3 <FOLD_PY> guard --phase <K> --repo <REPO>` and the same check for K's unit branch, back to the unit the step came from. Commit before `restack` or `start`. Read `references/branches.md` § Writing a file on its owning unit before the first cross-unit write: it holds the numbered steps, the missing-directory case going back up and the push rules.

**Going to an earlier phase J** (to read, write or amend its files, or to plan it after the chain): run `python3 <FOLD_PY> start --phase <J> --repo <REPO>` (it reuses and checks out J's open unit), then `python3 <FOLD_PY> guard --phase <J> --repo <REPO>`, then check that `git -C <REPO> branch --show-current` prints J's unit branch from `show --all`, and touch J's files in the checkout (read or write, including a grep of J's documents) only after all three pass; the return to K runs the same three steps. These two commands are the only way to switch: never move a branch, check one out by hand or edit `.git/ai-kit-stack.json`; a refusal goes to `references/branches.md`. A read-only `git -C <REPO> show refs/heads/<unit branch>:<path>` (or `git grep` on that ref) needs no switch; a write does.

## 7. Pacing

A phase's analyzer must never start before that phase's spec step has finished: its Locked WHAT input is this phase's committed SPEC, so the SPEC must exist and be current first. Run phases in sequence by default. One overlap is allowed, only where the host has background subagents with completion notices and phase K+1's SPEC is already committed and current on its own unit (for example from an earlier run): start phase K+1's analyzer while you write phase K's CONTEXT when coupling is low, with the brief's coupling block (it reads K+1's documents from K+1's unit branch, never by switching K's checkout), and use its result only after its completion notice arrives. Phase K's own analyzer never runs while phase K's CONTEXT is being written: that CONTEXT is built from its result. Without background subagents, run phases strictly in sequence (flag that gap in the log).

## NEVER

- **NEVER pass `--assumptions` to the discuss command** — it routes to a listing workflow that
  writes nothing; the run looks complete and produces no CONTEXT.
- **NEVER pass `--auto` to discuss in assumptions mode** — it auto-advances into plan-phase
  and accepts the analyzer's default for Unclear items, bypassing jev and the log
  (the interactive path runs standard discuss mode with `--analyze --all --batch` instead).
- **NEVER merge several gray areas into one jev item** — one item's context changes another's answer.
- **NEVER treat a jev answer as the decision** — log it as advisory; the decision is yours,
  with its reason.
- **NEVER send code, diffs, file contents, config values or secrets to jev** — summaries only,
  never a key, config value or file content in a jev item.
- **NEVER flip `workflow.discuss_mode`, `mode` or `workflow.mvp_mode` to pick a run path or
  get assumptions mode** — plan-phase and progress read them too, and a crash leaves them
  flipped.
- **NEVER regenerate an existing CONTEXT wholesale** — user-locked decisions from an earlier
  interactive discuss are lost silently; amend in place.
- **NEVER hand-write the Edge Coverage floor** — the engine's floor depends on the exact
  requirement text; prose-derived rows drift from the engine's output.
- **NEVER switch, move or reset a branch by hand or edit `.git/ai-kit-stack.json`** — the stack
  record then disagrees with git and the next `start` or `restack` refuses or restacks onto the
  wrong tip; switch only through `fold.py start` and `guard` (§6).
- **NEVER print or log a key** — the ledger is printed and the logs are committed on unit
  branches that restack and push, so a key there reaches git history and the remote; any key
  check is the `decisions-advisor` skill's job.

## Gotchas

- `config-get` without `--default` exits "Key not found" when the key is unset (§0 steps 6–7).
- GSD reports two failures with exit 0: `roadmap analyze` prints `error` beside `phases: []`
  (§0 step 4), and `state.record-session` with no STATE.md prints `{"error": "STATE.md not found"}`
  (end-of-range step (3)). Read the JSON, not the exit code (observed live: Evidence).
- A later phase's dated amendment makes a SPEC look newer than its CONTEXT (§0 step 4).
- `spec-phase.md` does not parse `--ws`, and its `--auto` reuse of a SPEC skips its commit step
  (§0 step 2, §1).
- `init.phase-op` reports `agents_installed` / `missing_agents` / `agent_runtime`; trust it over
  assumptions about the host. Without subagents the analyzer brief runs inline (§2), and §7's
  overlap does not apply.

## References — load only at the trigger

- `references/decision-table.md` — before the first gray-area decision, with or without jev.
- `references/analyzer-brief.md` — before spawning (or running inline) the analyzer.
- `references/spec-step.md` — before spec-phase's Step 5.5, and for a reused SPEC.
- `references/log-formats.md` — before writing a SPEC Interview Log, CONTEXT, DISCUSSION-LOG,
  an amendment, or the ledger.
- `references/relay-and-summary.md` — before the auto path's pre-run summary or the first interactive relay.
- `references/branches.md` — for the where-am-I step, at the first refusal of a fold command, for a missing phase directory, before the first cross-unit write or going back to an earlier phase, before the end-of-range order, and for the end report.
- `references/agent-skills-diagnostics.md` — only when §0 step 8 finds an agent that is not clean.
- `references/worked-examples.md` — only when a case is unclear: an override, a second
  opinion, a both-low item, an out-of-scope fix.

Do NOT load the references for a phase the automatic proposal skipped because its SPEC
and CONTEXT are already current. An explicit range or list still runs that phase.

## Evidence

- One real run scored the same item 0.74, then 0.67.
- History of the low-answer rule: `references/log-formats.md` § Evidence.
- The two exit-0 failures under Gotchas: observed on gsd-core 1.22.0 on 2026-12-01 (a scratch
  project: no ROADMAP.md, then no STATE.md).
- gsd-core 1.22.0 workflows, read 2026-12-01: `spec-phase.md` has no `--ws` parsing; the todo
  fold threshold is "score >= 0.4" (`discuss-phase-assumptions.md`, `discuss-phase.md`);
  discuss-phase enters advisor mode only when `USER-PROFILE.md` exists. Re-check a newer install.
