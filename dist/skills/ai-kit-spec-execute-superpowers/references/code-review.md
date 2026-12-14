# Code review (after the final review, before Step 5)

MANDATORY: read this file in full once the final whole-branch review passes, before Step 5. Do NOT load it at any other point.

The whole plan's diff (`$FOLD_BASE..HEAD`) is reviewed after subagent-driven-development's final whole-branch review and before the fold step, in at most 3 rounds: it passes when no CRITICAL or HIGH finding is open; MEDIUM and LOW findings are listed and never block. Hold subagent-driven-development's finishing step until this step passes and Step 5 has run. The rounds run on spec review's lanes with spec review's ping, flagged switch and partial report. A resumed run always re-enters at the start block. Every `$VAR` is restored by the scalar loader (`SKILL.md`, Step 0).

## Round inputs

Load superpowers' `requesting-code-review` through the host's skill mechanism, unmodified: `BASE_SHA` is `$FOLD_BASE`, `HEAD_SHA` is the reviewed head, the plan is `$PLAN_FILE`, the description is one line saying in plain words what the plan built (`code-review-prompt` puts it on one line, drops control characters and redacts secret shapes; paths and quoted text stay).

## Start a round

One `Bash` call. `<SCALARS path printed by the task-paths block>` is the literal path the task-paths block printed (the same shape as `references/fold-step.md`).

```bash
SCALARS="<SCALARS path printed by the task-paths block>"
while IFS= read -r l; do k=${l%%=*}; [[ $k =~ ^[A-Z][A-Z0-9_]*$ ]] || continue; printf -v "$k" '%s' "${l#*=}"; done < "$SCALARS"
for n in TOOLS_PY CWD PLAN_FILE FOLD_BASE QUOTA_PATH PROJECT_KEY; do case "${!n}" in ""|"<"*)
  printf 'ERROR: %s is empty or a placeholder -- fill it from the scalar file\n' "$n"; exit 1 ;; esac; done
CR_DIR="$(dirname "$QUOTA_PATH")/superpowers-run-${PROJECT_KEY}-code-review"; mkdir -p "$CR_DIR"
HEAD_SHA="$(git -C "$CWD" rev-parse HEAD)" || exit 1
HEAD_TREE="$(git -C "$CWD" rev-parse 'HEAD^{tree}')" || exit 1
read -r ST_ROUND ST_HEAD ST_STATE <<< "$(python3 -c 'import json,sys,os; p=sys.argv[1]; s=json.load(open(p)) if os.path.exists(p) else {"round": 0, "reviewed_head": "-", "state": "none"}; print(s["round"], s["reviewed_head"], s["state"])' "$CR_DIR/state.json")"
ST_TREE="$(git -C "$CWD" rev-parse -q --verify "${ST_HEAD}^{tree}" 2>/dev/null)"  # trees, not commits: a fold rewrite keeps the tree
case "$ST_STATE" in
  none) N=1 ;;
  owner_wait) printf 'CODE_REVIEW_NEXT=fix %s\n' "$ST_ROUND"; exit 0 ;;
  fix_dispatched)
    if [ "$ST_TREE" = "$HEAD_TREE" ]; then printf 'ERROR: the round-%s fix left the reviewed tree unchanged -- STOP and tell the user\n' "$ST_ROUND"; exit 1; fi
    N=$((ST_ROUND + 1)) ;;
  pass)
    if [ "$ST_TREE" = "$HEAD_TREE" ]; then printf 'CODE_REVIEW_NEXT=fold\n'; exit 0; fi
    printf 'ERROR: HEAD moved after the code review ended (%s) -- STOP and tell the user\n' "$CR_DIR/state.json"; exit 1 ;;
  owner_accepted|cap_stop)
    if [ "$ST_TREE" != "$HEAD_TREE" ]; then printf 'CODE_REVIEW_NEXT=cap_stop_moved %s\n' "$ST_ROUND"; exit 0; fi
    if [ "$ST_STATE" = owner_accepted ]; then printf 'CODE_REVIEW_NEXT=fold\n'; exit 0; fi
    printf 'CODE_REVIEW_NEXT=cap_stop %s\n' "$ST_ROUND"; exit 0 ;;
  *) printf 'ERROR: unreadable %s -- STOP and tell the user\n' "$CR_DIR/state.json"; exit 1 ;;
esac
rm -f "$CR_DIR/iter$N-"*  # the interrupted attempt's files, so a stale .exit is never read
printf '%s\n' "$HEAD_SHA" > "$CR_DIR/iter$N-head"
printf 'CODE_REVIEW_ROUND=%s\n' "$N" | tee -a "$SCALARS"
python3 "$TOOLS_PY" code-review-prompt --base "$FOLD_BASE" --head "$HEAD_SHA" --plan "$PLAN_FILE" \
  --description "<one line: what the plan built>" --out "$CR_DIR/iter$N-prompt.txt" || exit $?
python3 "$TOOLS_PY" code-review-paths --base "$FOLD_BASE" --head "$HEAD_SHA" --cwd "$CWD" > "$CR_DIR/iter$N-paths.json" || exit $?
CS="$(python3 "$TOOLS_PY" config-status --role review --cwd "$CWD")"; CS_EXIT=$?
printf 'CODE_REVIEW_NEXT=review %s\nREVIEW_LANES=%s CS_EXIT=%s\n' "$N" "${CS%%$'\n'*}" "$CS_EXIT"
```

- `CODE_REVIEW_NEXT=fold`: go to Step 5.
- `CODE_REVIEW_NEXT=fix <R>`: first record the round, `printf 'CODE_REVIEW_ROUND=%s\n' "<R>" | tee -a "$SCALARS"`, then run **Fix state** below; do not re-run the verdict or launch a fix directly.
- `CODE_REVIEW_NEXT=cap_stop <R>`: no further review; follow the cap stop below.
- `CODE_REVIEW_NEXT=cap_stop_moved <R>`: HEAD's tree changed after the round-R cap stop or the owner's accept; follow `## Review the new head` below.
- `CODE_REVIEW_NEXT=review <N>` with `REVIEW_LANES=active CS_EXIT=0`: run the lane blocks. With `REVIEW_LANES=none CS_EXIT=0`: session-model mode, run the session-model block. Any other `REVIEW_LANES` or `CS_EXIT` (pending, untrusted, an error, exit 2): stop for the owner with that output ([`resolution-stops.md#owner-stop`](resolution-stops.md#owner-stop)); never fall back to the session model.

`code-review-paths` drops a path holding a control character with a stderr note, so the one-path-per-line `mapfile` handoff below keeps one path per argument. The stderr of `code-review-paths` may name a missing lens (`ai-kit-spec: lens <name> not installed; the review runs without it`): repeat it in the final message; the review still runs.

## Session-model mode (no review lanes)

Dispatch superpowers' code reviewer natively as `requesting-code-review` says, unmodified, with the prompt file's base, head and plan plus the lens lines printed by the native lens command of the one-lane block below (`capability-block ... --role review --native`), and write its whole report with the file-write tool to `$CR_DIR/iter$N-native.md`.

```bash
SCALARS="<SCALARS path printed by the task-paths block>"
while IFS= read -r l; do k=${l%%=*}; [[ $k =~ ^[A-Z][A-Z0-9_]*$ ]] || continue; printf -v "$k" '%s' "${l#*=}"; done < "$SCALARS"
CR_DIR="$(dirname "$QUOTA_PATH")/superpowers-run-${PROJECT_KEY}-code-review"; N="$CODE_REVIEW_ROUND"
python3 "$TOOLS_PY" code-review-normalize --report "$CR_DIR/iter$N-native.md" --out "$CR_DIR/iter$N-report.md"; echo "NORMALIZE_EXIT=$?"
[ -f "$CR_DIR/iter$N-report.md" ] && python3 "$TOOLS_PY" classify-findings --cwd "$CWD" --report "$CR_DIR/iter$N-report.md" --out "$CR_DIR/iter$N-fit.json" --out-report "$CR_DIR/iter$N-report.md" || rm -f "$CR_DIR/iter$N-fit.json"
```

`NORMALIZE_EXIT=0`: go to the verdict block. Any other value: no lane judged; stop for the owner with the stderr line.

## Lanes (review lanes configured)

### Resolve and ping

```bash
SCALARS="<SCALARS path printed by the task-paths block>"
while IFS= read -r l; do k=${l%%=*}; [[ $k =~ ^[A-Z][A-Z0-9_]*$ ]] || continue; printf -v "$k" '%s' "${l#*=}"; done < "$SCALARS"
CR_DIR="$(dirname "$QUOTA_PATH")/superpowers-run-${PROJECT_KEY}-code-review"; N="$CODE_REVIEW_ROUND"
python3 "$TOOLS_PY" probe-quota --cwd "$CWD" --quota-path "$QUOTA_PATH" || exit $?
python3 "$TOOLS_PY" resolve-reviewers --cwd "$CWD" --quota-path "$QUOTA_PATH" --source-vendor "<this host model's vendor: anthropic for a Claude session>" --cross-ai > "$CR_DIR/reviewers.json" || exit $?
python3 "$TOOLS_PY" ping-lanes --cwd "$CWD" --reviewers-json "$CR_DIR/reviewers.json" --lane-log "$CR_DIR/iter$N-lanes.jsonl" --round "$N" --quota-path "$QUOTA_PATH"; echo "PING_EXIT=$?"
```

`PING_EXIT=3` (no lane left) or `PING_EXIT=2` (configuration error): stop for the owner with that stderr line. On 0, run the one-lane block once per entry of `reviewers.json` (index 0 first), one lane at a time, each to its `.exit` file, so `switch-lane` keeps its one writer. Run a subprocess lane's block in the background (the Bash tool's `run_in_background`, or `&` plus a poll loop on a host without it), never under a foreground tool timeout shorter than its resolved timeout tiers, and poll for its `.exit` file in later calls; collect only after that file exists or the launch failed.

### One lane

```bash
SCALARS="<SCALARS path printed by the task-paths block>"
while IFS= read -r l; do k=${l%%=*}; [[ $k =~ ^[A-Z][A-Z0-9_]*$ ]] || continue; printf -v "$k" '%s' "${l#*=}"; done < "$SCALARS"
CR_DIR="$(dirname "$QUOTA_PATH")/superpowers-run-${PROJECT_KEY}-code-review"; N="$CODE_REVIEW_ROUND"
I="<this entry's reviewers.json index>"
ROUTE="$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))[int(sys.argv[2])].get("route", ""))' "$CR_DIR/reviewers.json" "$I")"
mapfile -t CR_PATHS < <(python3 -c 'import json,sys; sys.stdout.write("".join(p + "\n" for p in json.load(open(sys.argv[1]))))' "$CR_DIR/iter$N-paths.json")
if [ "$ROUTE" = native ]; then printf 'LANE=%s ROUTE=native\n' "$I"; exit 0; fi
TIMEOUT_TIERS="$(python3 "$TOOLS_PY" resolve-timeout-tiers --cwd "$CWD" --reviewers-json "$CR_DIR/reviewers.json" --index "$I")"
python3 "$TOOLS_PY" dispatch-reviewer --cwd "$CWD" --reviewers-json "$CR_DIR/reviewers.json" --index "$I" \
  --prompt-file "$CR_DIR/iter$N-prompt.txt" --timeout-tiers "$TIMEOUT_TIERS" --files "${CR_PATHS[@]}" \
  --stdout-only --lane-log "$CR_DIR/iter$N-lanes.jsonl" --round "$N" --transport-record "$(dirname "$QUOTA_PATH")/superpowers-run-${PROJECT_KEY}-transport.json" \
  > "$CR_DIR/iter$N-lane$I.md" 2> "$CR_DIR/iter$N-lane$I.err"; echo "$?" > "$CR_DIR/iter$N-lane$I.exit"
printf 'LANE=%s EXIT=%s\n' "$I" "$(cat "$CR_DIR/iter$N-lane$I.exit")"
```

`ROUTE=native`: this host runs the lane as spec review's Step 1 runs a native entry, with the prompt file's text plus the lens lines printed by `python3 "$TOOLS_PY" capability-block --runtime <the session's own runtime id> --model <the session model id> --role review --native --cwd "$CWD" --files <each path of iter$N-paths.json>`, writes the report to `$CR_DIR/iter$N-lane$I.md` and `0` to `$CR_DIR/iter$N-lane$I.exit` with the file-write tool. A custom command lane gets no lens lines: the custom launcher has no lens input, so its review runs without the lenses (a known limit). A nonzero exit on an entry whose `extra.usage_limited` is `true`: run `python3 "$TOOLS_PY" switch-lane --cwd "$CWD" --reviewers-json "$CR_DIR/reviewers.json" --index "$I" --lane-log "$CR_DIR/iter$N-lanes.jsonl" --round "$N"` once; on `switched <old> -> <new>` run this block again for the same index; any other answer leaves the lane failed. Never switch an unflagged lane. Any other nonzero exit is a failed lane; a lane that must wait for quota is an owner stop (no wake is armed inside the code review). Wait until every lane has its `.exit` file or has failed, then run the collect block.

### Collect

```bash
SCALARS="<SCALARS path printed by the task-paths block>"
while IFS= read -r l; do k=${l%%=*}; [[ $k =~ ^[A-Z][A-Z0-9_]*$ ]] || continue; printf -v "$k" '%s' "${l#*=}"; done < "$SCALARS"
CR_DIR="$(dirname "$QUOTA_PATH")/superpowers-run-${PROJECT_KEY}-code-review"; N="$CODE_REVIEW_ROUND"
COUNT="$(python3 -c 'import json,sys; print(len(json.load(open(sys.argv[1]))))' "$CR_DIR/reviewers.json")"
MERGE_ARGS=()
FIT_FILES=()
for ((I = 0; I < COUNT; I++)); do
  KEY="$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))[int(sys.argv[2])]["key"])' "$CR_DIR/reviewers.json" "$I")"
  if [ "$(cat "$CR_DIR/iter$N-lane$I.exit" 2>/dev/null)" = 0 ]; then
    python3 "$TOOLS_PY" code-review-normalize --report "$CR_DIR/iter$N-lane$I.md" --out "$CR_DIR/iter$N-lane$I.norm.md" || printf 'lane %s failed: incomplete report\n' "$KEY"
    if [ -f "$CR_DIR/iter$N-lane$I.norm.md" ] && python3 "$TOOLS_PY" classify-findings --cwd "$CWD" --report "$CR_DIR/iter$N-lane$I.norm.md" --out "$CR_DIR/iter$N-lane$I.fit.json" --out-report "$CR_DIR/iter$N-lane$I.norm.md"; then FIT_FILES+=("$CR_DIR/iter$N-lane$I.fit.json"); else rm -f "$CR_DIR/iter$N-lane$I.fit.json"; fi
  else printf 'lane %s failed: exit %s\n' "$KEY" "$(cat "$CR_DIR/iter$N-lane$I.exit" 2>/dev/null || printf missing)"; fi
  MERGE_ARGS+=("$KEY=$CR_DIR/iter$N-lane$I.norm.md")
done
if [ "${#FIT_FILES[@]}" -gt 0 ]; then python3 -c 'import json,sys; json.dump([r for p in sys.argv[2:] for r in json.load(open(p))], open(sys.argv[1], "w"))' "$CR_DIR/iter$N-fit.json" "${FIT_FILES[@]}" || rm -f "$CR_DIR/iter$N-fit.json"; fi
python3 "$TOOLS_PY" merge-reports --doc-paths "$PLAN_FILE" --cwd "$CWD" --lane-log "$CR_DIR/iter$N-lanes.jsonl" --round "$N" "${MERGE_ARGS[@]}" > "$CR_DIR/iter$N-report.md"; echo "MERGE_EXIT=$?"
```

A lane without a normalized report is a failed lane and the merge keeps the judged lanes (a partial report with a `Judged by:` line). `MERGE_EXIT` other than 0 (no lane judged, or exit 2): stop for the owner with the merge output and the round log `$CR_DIR/iter$N-lanes.jsonl`.

## Verdict

```bash
SCALARS="<SCALARS path printed by the task-paths block>"
while IFS= read -r l; do k=${l%%=*}; [[ $k =~ ^[A-Z][A-Z0-9_]*$ ]] || continue; printf -v "$k" '%s' "${l#*=}"; done < "$SCALARS"
CR_DIR="$(dirname "$QUOTA_PATH")/superpowers-run-${PROJECT_KEY}-code-review"; N="$CODE_REVIEW_ROUND"
FIT_ARGS=(); if [ -f "$CR_DIR/iter$N-fit.json" ]; then FIT_ARGS=(--fit-json "$CR_DIR/iter$N-fit.json"); fi
python3 "$TOOLS_PY" code-review-verdict --report "$CR_DIR/iter$N-report.md" --round "$N" --cap 3 "${FIT_ARGS[@]}" > "$CR_DIR/iter$N-verdict.json"
VERDICT_EXIT=$?; echo "VERDICT_EXIT=$VERDICT_EXIT"; cat "$CR_DIR/iter$N-verdict.json"
case "$VERDICT_EXIT" in 0) ST=pass ;; 1) ST=owner_wait ;; 3) ST=cap_stop ;; *) exit "$VERDICT_EXIT" ;; esac
printf '{"round": %s, "reviewed_head": "%s", "state": "%s"}\n' "$N" "$(cat "$CR_DIR/iter$N-head")" "$ST" > "$CR_DIR/state.json.tmp" && mv "$CR_DIR/state.json.tmp" "$CR_DIR/state.json"
```

`classify-findings` runs on each lane's normalized report before the merge, and on the session model's report: it asks jev, when present, whether each finding's severity fits the kind of problem, the test tier, reproducibility, end-user reach and MVP versus production, from summaries only: the severity and the five labels each finding ends with; never a title, location, code, diffs or file contents. A `higher` answer raises a finding one level and a `lower` answer moves only MEDIUM to LOW, so a CRITICAL or HIGH finding is never lowered on jev's word. It rewrites that report with the fitted severities, so `$CR_DIR/iter$N-report.md`, which the verdict, `receiving-code-review`, the gray-area classifier and the cap stop read, carries them, and a MEDIUM raised to HIGH blocks and routes as HIGH; the verdict re-checks every row of `iter$N-fit.json` against that rule and against the report. Without jev, on a low answer, or for a finding with no labels (all five read unknown, so it is never sent to jev), each finding keeps the reviewer's severity (`decided_by: default`); relay each `ai-kit-spec: finding fit:` line. A failed `classify-findings` never stops the loop: that report stays as reviewed and adds no rows. The fit runs in this code-review loop only; spec review's own loop is unchanged.

- `VERDICT_EXIT=0` (`pass`): name the verdict's `listed` findings (MEDIUM and LOW) and the report's `Judged by:` line in the final message, then continue to Step 5.
- `VERDICT_EXIT=1` (`fix`): run **Fix state** below.

- `VERDICT_EXIT=3` (`cap_stop`): the cap is reached with a CRITICAL or HIGH finding open. Show the last report and the verdict's `blocking` list and stop as [`resolution-stops.md#owner-stop`](resolution-stops.md#owner-stop) says for a code review cap stop; Step 5 does not run.
- `VERDICT_EXIT=4` or `2`: the report is incomplete or unreadable, or its fit rows fail the verdict's re-check; stop for the owner with the stderr line (no state is written).


## Fix state

Run this block on every `fix` entry, including immediately after the verdict. It never launches. A ready prompt is atomically published, not a draft; a flat `.claim` file is durable even if metadata or result is missing.

```bash
SCALARS="<SCALARS path printed by the task-paths block>"
while IFS= read -r l; do k=${l%%=*}; [[ $k =~ ^[A-Z][A-Z0-9_]*$ ]] || continue; printf -v "$k" '%s' "${l#*=}"; done < "$SCALARS"
CR_DIR="$(dirname "$QUOTA_PATH")/superpowers-run-${PROJECT_KEY}-code-review"; N="$CODE_REVIEW_ROUND"
[ -n "$N" ] || exit 1
shopt -s nullglob
attempts=("$CR_DIR/iter$N-fix-attempt-"*.claim)
legacy=("$CR_DIR/iter$N-fix-dispatch."* "$CR_DIR/iter$N-fix-prompt"*)
if [ "${#attempts[@]}" -gt 0 ]; then
  A="${attempts[${#attempts[@]}-1]%.claim}"
  printf 'FIX_NEXT=resolve\nFIX_ATTEMPT=%s\n' "$A"
elif [ -e "$CR_DIR/iter$N-fix-prompt.ready" ] || [ -e "$CR_DIR/iter$N-fix-prompt.draft" ]; then
  legacy=("$CR_DIR/iter$N-fix-dispatch."* "$CR_DIR/iter$N-fix-prompt"*)
  for f in "${legacy[@]}"; do case "$f" in *.ready|*.draft) ;; *) printf 'FIX_NEXT=owner_stop\nLEGACY_EVIDENCE=%s\n' "$f"; exit 0 ;; esac; done
  if [ -s "$CR_DIR/iter$N-fix-prompt.ready" ]; then printf 'FIX_NEXT=claim\n'; else printf 'FIX_NEXT=prepare\n'; fi
elif [ "${#legacy[@]}" -gt 0 ]; then
  printf 'FIX_NEXT=owner_stop\n'; printf 'LEGACY_EVIDENCE=%s\n' "${legacy[@]}"
else
  printf 'FIX_NEXT=prepare\n'
fi
```

`prepare`: follow superpowers' `receiving-code-review` on the round report, unmodified, with the gray-area rule below. Ask the owner about every `owner` route and wait for the answers before any fix. Compose the prompt using the Compose template of `dispatch-external-cli.md`: `<objective>` contains CRITICAL and HIGH findings, `fixer` items, and owner-answered items with their answers; `<files>` contains the named paths. Write it fully to `$CR_DIR/iter$N-fix-prompt.draft`, including the report trailer, then atomically publish it with `mv "$CR_DIR/iter$N-fix-prompt.draft" "$CR_DIR/iter$N-fix-prompt.ready"`. Only publish after all answers and the complete prompt are present. A draft without the ready file cannot skip questions. The report is `$CR_DIR/iter$N-fix-report.md`: say WRITE only when it does not exist, otherwise use the APPEND sentence from Compose. Then run Fix state again.

`claim`: bind a fresh attempt before launch using the block below. Leave `RETRY_FROM` empty for a normal launch. Only after determining the prior work has stopped and the owner explicitly authorizes retry of this same objective and pinned pair, set `RETRY_FROM` to the six-digit identifier of the latest prior attempt. Only such an authorized retry may append on the same pair. Never delete an attempt, result or report, automatically switch candidates, or re-resolve injection. Keep objective and files unchanged; on retry change only the report trailer to the Compose APPEND sentence, publishing the revised ready prompt atomically before claiming. If a report exists even on the first dispatch, use APPEND. Interruption after the exclusive claim but before launch is ambiguous and stops for the owner. A failed claim must not launch.

```bash
SCALARS="<SCALARS path printed by the task-paths block>"
while IFS= read -r l; do k=${l%%=*}; [[ $k =~ ^[A-Z][A-Z0-9_]*$ ]] || continue; printf -v "$k" '%s' "${l#*=}"; done < "$SCALARS"
CR_DIR="$(dirname "$QUOTA_PATH")/superpowers-run-${PROJECT_KEY}-code-review"; N="$CODE_REVIEW_ROUND"
[ -n "$N" ] && [ -s "$CR_DIR/iter$N-fix-prompt.ready" ] || exit 1
RETRY_FROM="<empty for first launch, or authorized prior six-digit attempt ID>"
shopt -s nullglob
attempts=("$CR_DIR/iter$N-fix-attempt-"*.claim)
if [ -z "$RETRY_FROM" ]; then
  [ "${#attempts[@]}" -eq 0 ] || { printf 'ERROR: attempt already claimed; resolve it\n'; exit 1; }
  ID=000001
else
  [[ "$RETRY_FROM" =~ ^[0-9]{6}$ ]] && [ "$RETRY_FROM" != 999999 ] || exit 1
  [ "${#attempts[@]}" -gt 0 ] && [ "${attempts[${#attempts[@]}-1]}" = "$CR_DIR/iter$N-fix-attempt-$RETRY_FROM.claim" ] || exit 1
  printf -v ID '%06d' "$((10#$RETRY_FROM + 1))"
fi
A="$CR_DIR/iter$N-fix-attempt-$ID"
( set -o noclobber; : > "$A.claim" ) || { printf 'ERROR: attempt already claimed: %s\n' "$A"; exit 1; }
printf '%s\n' "$INJECTION_MODE" > "$A.mode" || exit 1
REPORT_MODE=write; [ -e "$CR_DIR/iter$N-fix-report.md" ] && REPORT_MODE=append
printf 'PROMPT_FILE=%s\nREPORT_FILE=%s\nREPORT_MODE=%s\nDISPATCH_BASE=%s\n' "$CR_DIR/iter$N-fix-prompt.ready" "$CR_DIR/iter$N-fix-report.md" "$REPORT_MODE" "$A.dispatch" | tee -a "$SCALARS"
printf 'FIX_NEXT=launch\nFIX_ATTEMPT=%s\n' "$A"
```

`launch`: dispatch one fix implementer through Step 3's native branch or the external Dispatch block, with the last task's pinned `$RUN_DIR/INJECTION_JSON.json` and `FORMAT_BLOCK_FILE`. Do not run round-increment or escalation; leave `FIX_ROUND` unchanged. For external dispatch use the bound `DISPATCH_BASE` and background rules. For native, immediately after return atomically write exactly its canonical reported status (`DONE`, `DONE_WITH_CONCERNS`, `NEEDS_CONTEXT`, or `BLOCKED`) to `$A.native-status.tmp` then `mv` it to `$A.native-status`; do this before any other action. Then run Fix state again. Never launch again merely because the claim has no result.

`resolve`: use the attempt path printed by Fix state. Set `DISPATCH_BASE="$A.dispatch"` (do not use a stale scalar). For `external_cli`, require both its `.exit` and nonempty `.json`; otherwise stop for the owner, reporting the attempt and any `.err`. With both present, run the existing Classify block; Branch on the `class` of `CLASSIFICATION` right after the Classify block, without the task-level failure handling (no Flagged switch or task branch): only `ok` runs its existing status block. All other or malformed classes stop for the owner, relaying `cross-ai: report`, `cross-ai: upstream` and `AIKIT-XAI` lines; never enter task retry, switching, state writing or scheduling. For `native`, require the atomically recorded canonical status and run the existing Native status check. Missing, malformed, or unknown mode/status stops for the owner. In either mode, only `DONE` or `DONE_WITH_CONCERNS` succeeds; any other status stops for the owner. On success, hand `FIX_HANDOVER` to the implementer-report handling (including its concern when downgraded), then without launching run the transition below and start the next round. On any stop leave `state.json` at `owner_wait`; an explicitly authorized retry follows `claim` above, not the task retry logic.

Run this resolve block with the printed attempt path substituted. It uses the same Classify and status commands, not their task branches. Relay its stderr, including lane-result observations.

```bash
SCALARS="<SCALARS path printed by the task-paths block>"
while IFS= read -r l; do k=${l%%=*}; [[ $k =~ ^[A-Z][A-Z0-9_]*$ ]] || continue; printf -v "$k" '%s' "${l#*=}"; done < "$SCALARS"
A="<FIX_ATTEMPT printed by Fix state>"; DISPATCH_BASE="$A.dispatch"
stop() { [ ! -f "$DISPATCH_BASE.err" ] || cat "$DISPATCH_BASE.err" >&2; printf 'FIX_NEXT=owner_stop %s\n' "$A"; exit 0; }
MODE="$(cat "$A.mode" 2>/dev/null)"
case "$MODE" in
  external_cli)
    [ -s "$DISPATCH_BASE.exit" ] && [ -s "$DISPATCH_BASE.json" ] || stop
    [ "$(cat "$DISPATCH_BASE.exit")" = 0 ] || stop
    DISPATCH_RESULT_JSON="$(cat "$DISPATCH_BASE.json")"
    python3 -c 'import json,sys; assert isinstance(json.loads(sys.argv[1]), dict)' "$DISPATCH_RESULT_JSON" 2>/dev/null || stop
    CLASSIFICATION="$(python3 "$SHIM" classify-dispatch-failure --dispatch-result-json "$DISPATCH_RESULT_JSON")" || stop
    [ "$(python3 -c 'import json,sys; print(json.loads(sys.argv[1]).get("class", ""))' "$CLASSIFICATION" 2>/dev/null)" = ok ] || stop
    STATUS="$(python3 "$SHIM" implementer-status --dispatch-result-json "$DISPATCH_RESULT_JSON")" || stop
    read -r RUNNER_STATUS RUNNER_FINDINGS RUNNER_COVERAGE <<< "$(python3 "$SHIM" runner-facts --dispatch-result-json "$DISPATCH_RESULT_JSON")"
    RESULT="$(python3 "$TOOLS_PY" classify-execute-result --cwd "$CWD" --status "$STATUS" --runner-status="$RUNNER_STATUS" --findings="$RUNNER_FINDINGS" --coverage="$RUNNER_COVERAGE")" || stop ;;
  native)
    STATUS="$(cat "$A.native-status" 2>/dev/null)"
    case "$STATUS" in DONE|DONE_WITH_CONCERNS|NEEDS_CONTEXT|BLOCKED) ;; *) stop ;; esac
    RESULT="$(python3 "$TOOLS_PY" classify-execute-result --cwd "$CWD" --status "$STATUS")" || stop ;;
  *) stop ;;
esac
case "$STATUS" in DONE|DONE_WITH_CONCERNS) ;; *) stop ;; esac
HANDOVER="$(python3 -c 'import json,sys; r=json.loads(sys.argv[1]); assert r.get("class") in ("done", "partial", "another_round"); h=r["handover"]; assert h in ("DONE", "DONE_WITH_CONCERNS"); print(h)' "$RESULT" 2>/dev/null)" || stop
printf 'FIX_HANDOVER=%s\nFIX_NEXT=record\n' "$HANDOVER"
```

For `FIX_NEXT=record`, run:

```bash
SCALARS="<SCALARS path printed by the task-paths block>"
while IFS= read -r l; do k=${l%%=*}; [[ $k =~ ^[A-Z][A-Z0-9_]*$ ]] || continue; printf -v "$k" '%s' "${l#*=}"; done < "$SCALARS"
CR_DIR="$(dirname "$QUOTA_PATH")/superpowers-run-${PROJECT_KEY}-code-review"; N="$CODE_REVIEW_ROUND"
printf '{"round": %s, "reviewed_head": "%s", "state": "fix_dispatched", "fix_head": "%s"}\n' "$N" "$(cat "$CR_DIR/iter$N-head")" "$(git -C "$CWD" rev-parse HEAD)" > "$CR_DIR/state.json.tmp" && mv "$CR_DIR/state.json.tmp" "$CR_DIR/state.json"
```

## Cap stop answer

At `CODE_REVIEW_NEXT=cap_stop`, ask the owner once: accept the open findings, or stop. Accept writes `state.json` with `"state": "owner_accepted"` and, as `reviewed_head`, the head of the report shown (`$CR_DIR/iter<R>-head`, never the current HEAD) (same `printf` and `mv` as the verdict block) and continues to Step 5; stop closes the plan's lane transports, then ends the run: run one bash block holding the scalar loader line of `## Start a round` and the line `python3 "$SHIM" close-transports --transport-record "$(dirname "$QUOTA_PATH")/superpowers-run-${PROJECT_KEY}-transport.json" > "$(dirname "$QUOTA_PATH")/superpowers-run-${PROJECT_KEY}-close-transports.json" 2>&1 || printf 'WARNING: close-transports exited %s; the runner sweep closes leftovers at its next start\n' "$?" >&2` (a failure is a warning, never a stop). No further review round runs.

## Review the new head

At `CODE_REVIEW_NEXT=cap_stop_moved <R>`, HEAD's tree is no longer the tree the round-R report reviewed (the owner changed the code after the cap stop or the accept), so accepting the open findings would not cover it. Ask the owner once: review the new head, or stop (the stop of `## Cap stop answer`). Review the new head writes a fresh state, a new 3-round budget for the owner's change, then runs the start block again:

```bash
SCALARS="<SCALARS path printed by the task-paths block>"
while IFS= read -r l; do k=${l%%=*}; [[ $k =~ ^[A-Z][A-Z0-9_]*$ ]] || continue; printf -v "$k" '%s' "${l#*=}"; done < "$SCALARS"
CR_DIR="$(dirname "$QUOTA_PATH")/superpowers-run-${PROJECT_KEY}-code-review"
printf '{"round": 0, "reviewed_head": "-", "state": "none"}\n' > "$CR_DIR/state.json.tmp" && mv "$CR_DIR/state.json.tmp" "$CR_DIR/state.json"
```

## Gray areas (receiving-code-review's stop-and-discuss point)

Before asking the owner about any item `receiving-code-review` stops on, write those items to `$CR_DIR/iter$N-discuss.md` as `### Findings escalated` followed by one bullet per item, `- **<the finding title as the report names it>** — Severity: <its severity>. Reason for escalation: <why it needs a discussion>. Caller decision needed.`, then run:

```bash
SCALARS="<SCALARS path printed by the task-paths block>"
while IFS= read -r l; do k=${l%%=*}; [[ $k =~ ^[A-Z][A-Z0-9_]*$ ]] || continue; printf -v "$k" '%s' "${l#*=}"; done < "$SCALARS"
CR_DIR="$(dirname "$QUOTA_PATH")/superpowers-run-${PROJECT_KEY}-code-review"; N="$CODE_REVIEW_ROUND"
python3 "$TOOLS_PY" classify-disagreements --kind code --cwd "$CWD" --report "$CR_DIR/iter$N-report.md" \
  --fix-summary "$CR_DIR/iter$N-discuss.md" --iteration "$N" --cap 3 > "$CR_DIR/iter$N-routes.json"; echo "CLASSIFY_EXIT=$?"
```

Ask the owner only about the `owner` routes of `iter$N-routes.json`. A `fixer` item joins this round's fix; a `skipped` item is not fixed and is named in the final message with its reason. A CRITICAL or HIGH item always reaches the owner. Without jev, every item goes to the owner, as today. A nonzero `CLASSIFY_EXIT` sends every gray item to the owner.
