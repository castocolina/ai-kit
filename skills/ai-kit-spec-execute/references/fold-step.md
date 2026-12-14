# Fold the finished plan (Step 5)

MANDATORY: read this file in full before running its block; do NOT load it at any other point.
Before the first fold command, locate the sibling `ai-kit-project-rules` using the block's
`FOLD_PY` lookup (load the scalars first); stop if it is not found. From that skill's root,
read `assets/playbooks/end-of-unit.md`, `references/folding-policy.md` (the fold policy), and
`references/adapter-guide.md` (the unit flow). Its helper is `scripts/playbooks_close.py`.
All these paths are under the discovered sibling. With `FOLD_PY` resolved, derive its root with
`RULES_DIR="$(dirname "$(dirname "$FOLD_PY")")"`. Before running the block:

- Run `python3 "$RULES_DIR/scripts/playbooks_close.py" counts --verdict <verdict-path> --summary <summary-path>` with paths to the actual available evidence; add `--draft <draft-path>` when checking an existing close draft. Do not invent evidence or assume paths are set. If required evidence is missing, report it as unknown and stop before close text, as the playbook directs.
- Run `python3 "$RULES_DIR/scripts/playbooks_close.py" untracked --root "$CWD"` for the current checkout.

Inspect `unresolved` in the counts JSON: the helper reports unresolved evidence even when it exits
successfully. Follow the playbook's fresh-evidence and untracked-file instructions; do not remove
another run's files.

Closes the plan's unit: `fold.py checkpoint --plan "$PLAN_FILE" --base "$FOLD_BASE" --final` folds
the plan's commits (`FOLD_BASE..HEAD`) into one commit per logical feature and marks the unit
finished. Run it once, after the code review step (`code-review.md`) passes; the block refuses unless
that review passed for the tree of the current HEAD. Check the PR after checkpoint before deciding
whether to run `ready`. The folding policy is the fold skill's `references/folding-policy.md`;
the unit flow is its `references/adapter-guide.md`.

One `Bash` call. `<SCALARS path printed by the task-paths block>` is the literal path the
task-paths block printed.

## The block

```bash
SCALARS="<SCALARS path printed by the task-paths block>"
while IFS= read -r l; do k=${l%%=*}; [[ $k =~ ^[A-Z][A-Z0-9_]*$ ]] || continue; printf -v "$k" '%s' "${l#*=}"; done < "$SCALARS"
# end-of-unit.md and playbooks_close.py report verdicts and untracked files before folding.
for n in SKILL_DIR PLAN_FILE FOLD_BASE CWD SHIM QUOTA_PATH PROJECT_KEY; do case "${!n}" in ""|"<"*)
  printf 'ERROR: %s is empty or a placeholder -- fill it from the scalar file\n' "$n"; exit 1 ;; esac; done
CR_STATE="$(dirname "$QUOTA_PATH")/superpowers-run-${PROJECT_KEY}-code-review/state.json"
CR_HEAD="$(python3 -c 'import json,sys; s=json.load(open(sys.argv[1])); print(s["reviewed_head"] if s.get("state") in ("pass", "owner_accepted") else "")' "$CR_STATE" 2>/dev/null)"
CR_TREE="$(git -C "$CWD" rev-parse -q --verify "${CR_HEAD:-none}^{tree}" 2>/dev/null)"
if [ -z "$CR_TREE" ] || [ "$CR_TREE" != "$(git -C "$CWD" rev-parse 'HEAD^{tree}')" ]; then
  printf 'ERROR: the code review has not passed for HEAD (%s) -- STOP and tell the user\n' "$CR_STATE"; exit 1
fi
python3 "$SHIM" close-transports --transport-record "$(dirname "$QUOTA_PATH")/superpowers-run-${PROJECT_KEY}-transport.json" > "$(dirname "$QUOTA_PATH")/superpowers-run-${PROJECT_KEY}-close-transports.json" 2>&1 || printf 'WARNING: close-transports exited %s; the runner sweep closes leftovers at its next start\n' "$?" >&2
FOLD_PY=""
for d in "$(dirname "$SKILL_DIR")/ai-kit-project-rules" \
         "${CLAUDE_CONFIG_DIR:-$HOME/.claude}/skills/ai-kit-project-rules" \
         "$HOME/.agents/skills/ai-kit-project-rules" \
         "${XDG_CONFIG_HOME:-$HOME/.config}/opencode/skills/ai-kit-project-rules" \
         "${CURSOR_CONFIG_DIR:-$HOME/.cursor}/skills/ai-kit-project-rules" \
         "${PI_CODING_AGENT_DIR:-$HOME/.pi/agent}/skills/ai-kit-project-rules"; do
  [ -f "$d/scripts/fold.py" ] && { FOLD_PY="$d/scripts/fold.py"; break; }
done
if [ -z "$FOLD_PY" ]; then
  printf 'ERROR: ai-kit-project-rules (scripts/fold.py) is not installed -- STOP and tell the user\n'
  exit 1
fi
if [ "${UNIT_FLOW:-1}" = 0 ]; then  # Step 1 ran without the unit flow: fold only, no push, no PR
  python3 "$FOLD_PY" superpowers --plan "$PLAN_FILE" --base "$FOLD_BASE" --repo "$CWD"; exit $?
fi
python3 "$FOLD_PY" checkpoint --plan "$PLAN_FILE" --base "$FOLD_BASE" --final --repo "$CWD"
exit $?
```

## Running it

- Run the block yourself, as written, in this run's checkout, and relay every flow report verbatim
  (a branch-moving, pushing step stays with the controller, never a subagent in another checkout).
- Before the block, run the fold skill's [Push consent check](../../ai-kit-project-rules/references/fold.md#push-consent) (item 1:
  `fold.py consent status`, `fold.py settings show`, `git remote -v`, all read-only); when the remote
  or targets differ from what the owner approved, an old grant does not cover them: run no syncing
  command, ask, and wait for the answer. For an MVP checkpoint that can advance the target branch,
  name that branch and wait for the owner's explicit yes.
- Before folding, the block closes the plan's recorded lane transports (`close-transports`, see `dispatch-external-cli.md` "Lane transport"); its JSON goes to `superpowers-run-<key>-close-transports.json` and a failure is a warning, never a stop.
- The block runs only `fold.py checkpoint --plan "$PLAN_FILE" --base "$FOLD_BASE" --final`
  (or the standalone fold below) and returns that command's exit status. Its flow report starts
  `flow checkpoint <unit>:`. Each flow report ends `outcome: <unit> <done | nothing to do |
  skipped (no consent) | refused <reason>>`; a refusal before the unit resolves (an unreadable
  plan, say) prints only `flow <command>: refused: <reason>: <detail>`. A `skipped (no consent)`
  outcome means no push ran: relay the skipped lines, stop and keep the scalars for resumption.
- After a successful checkpoint, apply the canonical [Unit flow PR check](../../ai-kit-project-rules/references/fold.md#unit-flow):
  run `fold.py show --plan` and read `pr:`. An expected GitHub draft with `pr: none` stops for the
  recovery path there; never open it by hand. For an MVP target push, verify the remote target holds
  the unit tip, then report done without `ready`. The canonical rule also permits a non-GitHub
  primary remote that has no PR integration; do not treat every `pr: none` as a GitHub failure.
- For a valid draft, or a non-GitHub primary remote that has no PR integration, run
  `python3 "$FOLD_PY" ready --plan "$PLAN_FILE" --repo "$CWD"` in a separate call and relay its
  report. Shell variables do not persist between calls: reload the scalar file using the block's
  loader and resolve `FOLD_PY` using the same lookup in the block (or carry the exact path it found);
  use that same `fold.py` for `show` and `ready`. A skipped or refused `ready` stops and keeps the
  scalars. Only `done` or `nothing to do` from the permitted `ready`, or a verified MVP target push,
  completes the unit.
- A refusal does not undo the steps before it: a catch-up push, the checkpoint's fold or its push
  can already be done when a later stage refuses, and the refusal report shows only its `refused:`
  line. Show the report, name the failed stage (`checkpoint` or `ready`) and the reason (the fold
  skill's [Read the report](../../ai-kit-project-rules/references/fold.md#read-the-report) lists what to tell the user for each one, and
  `references/unit-contract.md` lists the flow's reason codes). Before telling the owner what
  completed, check read-only: the local tip (`git -C "$CWD" rev-parse HEAD`), the recorded unit
  state and PR number (`fold.py show --plan "$PLAN_FILE" --repo "$CWD"`, the `fold.py` the block found;
  it makes no remote call) and, when a push or `ready` may have run, the remote branch tip and the
  PR's state on the remote host. Then stop the run. Never move
  the branch by hand. A refused `ready` leaves the PR a draft.
- With `UNIT_FLOW=0` (Step 1's start was refused `no_remote` or `no_trunk` and the user chose to
  go on), the block folds with `fold.py superpowers --plan` and runs no `ready`; nothing is pushed.
  Its report's last line is `outcome: <unit> <folded | nothing to fold | refused <reason>> (<mode>)`:
  `folded` and `nothing to fold` (exit 0) are its successful outcomes, so they clear the run's
  start scalars exactly as `done` and `nothing to do` do (`SKILL.md` Step 5); a refusal keeps them.
- Only after actual completion (the permitted `ready`, verified MVP target push, or successful
  standalone fold above), `SKILL.md` Step 5 clears the start scalars, then
  clears the seed mark (so a later run of this plan seeds its first task at round 0) and removes the
  code review's run folder, in one call opened by the scalar loader:
  `printf 'SEEDED_TASK=\n' | tee -a "$SCALARS"; rm -f -- "$(dirname "$QUOTA_PATH")/superpowers-run-${PROJECT_KEY}-code-review/"*; rmdir -- "$(dirname "$QUOTA_PATH")/superpowers-run-${PROJECT_KEY}-code-review"`.
  A refusal keeps all of them.
- superpowers' finishing step is not used to merge, push or open a PR for this unit. A plan run
  inline, without this skill, follows the same three commands: `fold.py start --plan`, then
  `fold.py checkpoint --plan` with `--base` and `--final`, then the canonical PR check and, only
  when it permits, `fold.py ready --plan`.
