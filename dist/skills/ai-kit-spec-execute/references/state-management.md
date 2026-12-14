# Step 2 reference: exclusion-set state management

MANDATORY read before writing to, or reading from, `$EXCLUDED_KEYS_JSON` / `$EXCLUDED_REASONS_JSON`
or the resumable-state JSON file. Every rule below is load-bearing.

## The variable set

Each value is this task's own state, and every `Bash` call starts a fresh shell. Scalars
(`$FIX_ROUND`, the keys, the paths) are appended to the plan's scalar file `$SCALARS` after every
change (`printf 'NAME=%s\n' "$NAME" | tee -a "$SCALARS"`; the last line for a name wins) and
restored by the loader that opens every `Bash` call (`SKILL.md`, Step 0); never re-typed from
memory. **JSON values follow the quoting rule: never paste their text into a command.** Each
lives in `$RUN_DIR/<NAME>.json` (`$RUN_DIR`: the task-paths block): `PRIOR_EXCLUDED_KEYS_JSON`,
`PRIOR_REASONS_JSON`, `WAVE_TRIED_JSON`, `WAVE_REASONS_JSON`, `EXCLUDED_KEYS_JSON`,
`INJECTION_JSON` and `ESCALATION_EXCLUDE_JSON`. A block that reads one starts with
`NAME="$(cat "$RUN_DIR/NAME.json")"`; one that changes it ends with
`printf '%s' "$NAME" > "$RUN_DIR/NAME.json"`. A JSON value printed for the report is never copied
back. `DISPATCH_RESULT_JSON` is the file `$DISPATCH_BASE.json`, read the same way.

`$EXCLUDED_KEYS_JSON` is a working union of two differently-sourced sets. **Never persist it
wholesale as `excluded_keys`**: a same-wave `"quota"` exclusion would then look permanent and stay
locked out after a resume. Track the inputs separately for the task's whole lifetime:

- `$PRIOR_EXCLUDED_KEYS_JSON` — the permanent exclusions this task resumed with (`'[]'` for a new
  task): `resume-exclusions`' output from an earlier wave, already stripped of every `"quota"` key.
  It changes only across a resume.
- `$PRIOR_REASONS_JSON` — `{key: reason}` for every key in `$PRIOR_EXCLUDED_KEYS_JSON`, restored
  from the same state file (`'{}'` for a new task). Without it, `resolve-injection` reports every
  excluded key it has no reason for as the generic `"no_usable_dispatch"`, replacing a real
  `"auth"` or `"configuration"` in the report the user acts on. It changes only across a resume.
- `$WAVE_TRIED_JSON` / `$WAVE_REASONS_JSON` — every key tried and rejected during this live wave
  (a `resolve-injection` result's `tried`/`reasons` on `quota_exhausted`, and a mid-dispatch
  `"quota"` failure in Step 3), with its reason. Reset to `'[]'`/`'{}'` for a new task and on
  every resume.
- `$EXCLUDED_KEYS_JSON` — the union of `$PRIOR_EXCLUDED_KEYS_JSON` and `$WAVE_TRIED_JSON`,
  recomputed whenever either changes; the only value passed as `--exclude-keys-json`. It is a
  two-set union, never three: the Rounds 4–5 floor (`$ESCALATION_EXCLUDE_JSON`,
  `references/escalation.md`) has its own `--escalation-excluded-keys-json` argument and never
  joins it.
- `$EXCLUDED_REASONS_JSON` — `$PRIOR_REASONS_JSON` merged with `$WAVE_REASONS_JSON` (the wave
  wins on a collision), recomputed at each `resolve-injection` call; the only value passed as
  `--excluded-reasons-json`. Never `$WAVE_REASONS_JSON` alone: a re-resolution whose exclusions
  already cover every candidate discovers no reasons of its own, and a resumed wave would lose
  every earlier wave's real reason.
- `$FIX_ROUND` — the fix round the task is on.
- `$LAST_DISPATCHED_KEY` — the key of the most recent dispatch for this task that returned `ok` (empty
  before the first). A `quota` or `real_error` dispatch never sets it.
- `$ESCALATION_ANCHOR_KEY` — `$LAST_DISPATCHED_KEY` copied when a fix round starts, unchanged by a
  resume. The Rounds 4–5 floor is computed from it, never from a fresh pick.

Neither derived union is ever persisted; always recompute it from its inputs.

## Pinned resume

A restored `injection_json` is pinned: it re-dispatches unchanged at any `$FIX_ROUND`. `RESUME_FOUND=0` runs "Seed a new task"; `RESUME_FOUND=1` runs "Restore". A pinned injection goes straight to Step 3 (`SKILL.md` Step 2 says how it reuses `$PROMPT_FILE`). Step 3 deletes a finished task's file on a successful dispatch; an owner restarting the plan deletes any other.

**Seed a new task:** `FIX_ROUND=0`, `LAST_DISPATCHED_KEY=''`, `ESCALATION_ANCHOR_KEY=''` and the
JSON files empty. The scalar file is per plan, so a task is marked `SEEDED_TASK=<TASK_N>` and the
three scalars are seeded only when the loaded `SEEDED_TASK` is another task: a stop that wrote no
resumable-state file (`RESUME_FOUND=0` on re-invoke) keeps its `$FIX_ROUND`, anchor and last
dispatched key, so the Rounds 4–5 floor still applies. On same-task rounds 1–3, first validate and
reuse the task's existing injection; do not empty the sets or resolve again. The `REUSE_FIX_INJECTION`
marker routes straight to Step 3's Rounds 1–3 path, not the pinned-resume prompt path: use the task
ledger's existing task and review findings to compose the fix-round brief/prompt, with APPEND for the
report; resume the same native agent when supported. Other Seed paths empty the JSON sets (that stop
saved no exclusions). An owner restarting the plan deletes the scalar file with the state files.

```bash
if [ "${SEEDED_TASK:-}" = "$TASK_N" ] && [[ "${FIX_ROUND:-0}" =~ ^[123]$ ]]; then
  python3 "$SKILL_DIR/reuse-fix-injection.py" "$RUN_DIR/INJECTION_JSON.json" \
    "${LAST_DISPATCHED_KEY+x}" "${LAST_DISPATCHED_KEY-}" "$SCALARS"
  [ "$?" -eq 0 ] || exit 1
  echo 'REUSE_FIX_INJECTION: go to Step 3 Rounds 1–3; do not resolve-injection'
  exit 0
fi
if [ "${SEEDED_TASK:-}" = "$TASK_N" ]; then echo "task $TASK_N already seeded: kept FIX_ROUND=$FIX_ROUND"
else printf 'SEEDED_TASK=%s\nFIX_ROUND=0\nLAST_DISPATCHED_KEY=\nESCALATION_ANCHOR_KEY=\n' "$TASK_N" | tee -a "$SCALARS"; fi
for n in PRIOR_EXCLUDED_KEYS_JSON WAVE_TRIED_JSON EXCLUDED_KEYS_JSON; do printf '[]' > "$RUN_DIR/$n.json"; done
for n in PRIOR_REASONS_JSON WAVE_REASONS_JSON; do printf '{}' > "$RUN_DIR/$n.json"; done
```

**Restore** from `$RESUME_STATE_PATH` (the file the task-paths block found; a wake or an owner
re-invoke both arrive here). The script checks that `framework` is `superpowers`, `plan_path` is
`$PLAN_FILE` and `task_index` is `$TASK_N` (on any mismatch it exits non-zero: STOP and report
the path, never restore it). It writes `excluded_keys`, minus the pinned `injection_json` key (that
pair is re-dispatched, so it must not stay excluded for a later round), to `PRIOR_EXCLUDED_KEYS_JSON` and, as
`EXCLUDED_KEYS_JSON`, a copy; `reasons` (only entries whose key is in `excluded_keys`; an older state
file may hold more) to `PRIOR_REASONS_JSON`; empties `WAVE_TRIED_JSON`/`WAVE_REASONS_JSON`; writes
`INJECTION_JSON` when the file holds `injection_json`; and prints the scalars, appending the same
lines to `$SCALARS` (`FIX_ROUND`, `LAST_DISPATCHED_KEY` and `ESCALATION_ANCHOR_KEY`, each empty when
absent); then re-enter Step 2 and apply Step 3's first-matching round table to the restored round and the new result, unless Restore printed a pinned injection: that always goes to Step 3, at any `$FIX_ROUND`, unchanged. Check the Restore exit status first: on failure STOP and report the state path, without dispatch or re-resolution. `INJECTION_PINNED=0` means no pin (ordinary resume only); `INJECTION_PINNED=1` and the mode printed by this invocation identify the restored pin, never stale scalars or files.

```bash
python3 - "$RESUME_STATE_PATH" "$RUN_DIR" "$PLAN_FILE" "$TASK_N" "$SCALARS" <<'PY'
import json, os, sys
path, run_dir, plan, task, scalars = sys.argv[1:6]
s = json.load(open(path, encoding="utf-8"))
if (s.get("framework"), s.get("plan_path"), str(s.get("task_index"))) != ("superpowers", plan, task):
    sys.exit("state file does not match this plan and task: " + path)
def put(name, value):
    with open(os.path.join(run_dir, name + ".json"), "w", encoding="utf-8") as f:
        f.write(json.dumps(value))
inj = s.get("injection_json")
if inj is not None:
    def safe_nonempty(value):
        return isinstance(value, str) and bool(value.strip()) and not any(ord(c) < 32 or ord(c) == 127 for c in value)
    if not isinstance(inj, dict) or inj.get("mode") not in ("native", "external_cli"):
        sys.exit("invalid pinned injection in state file: " + path)
    if inj["mode"] == "external_cli" and not all(safe_nonempty(inj.get(k)) for k in ("key", "runtime", "model")):
        sys.exit("invalid external_cli pinned injection in state file: " + path)
# the pinned key is re-dispatched unchanged, so it never stays excluded (a replacement pair re-adds it)
keys = [k for k in s.get("excluded_keys") or [] if not inj or k != inj.get("key")]
put("PRIOR_EXCLUDED_KEYS_JSON", keys)
put("EXCLUDED_KEYS_JSON", keys)
put("PRIOR_REASONS_JSON", {k: r for k, r in (s.get("reasons") or {}).items() if k in keys})
put("WAVE_TRIED_JSON", [])
put("WAVE_REASONS_JSON", {})
out = ["INJECTION_PINNED=%s" % (1 if inj is not None else 0),
       "FIX_ROUND=%s" % int(s.get("fix_round") or 0),
       "LAST_DISPATCHED_KEY=%s" % (s.get("last_dispatched_key") or ""),
       "ESCALATION_ANCHOR_KEY=%s" % (s.get("escalation_anchor_key") or "")]
if inj:
    put("INJECTION_JSON", inj)
    out += ["INJECTION_MODE=%s" % inj.get("mode"), "INJECTION_KEY=%s" % (inj.get("key") or ""),
            "INJECTION_RUNTIME=%s" % (inj.get("runtime") or "")]
out = [line.replace("\n", " ") for line in out]  # one line per scalar
print("\n".join(out))
with open(scalars, "a", encoding="utf-8") as f:
    f.write("\n".join(out) + "\n")
PY
```

A resume does not increment the round. With no pinned `injection_json`, rounds 1–3 use the new Step 2 result. Then, with a restored `$FIX_ROUND >= 4` and no `injection_json`, apply Step 3's first-matching table: session-model mode or session fallback keeps the native injection without escalation or bump, while `native` on Claude Code uses subagent-driven-development's own model bump. For the remaining rounds 4–5 ladder-escalation routes, that plain Step 2 result is only the source of `ladder_keys`: never act on its mode or dispatch it; before any dispatch, compute the floor from the restored `$ESCALATION_ANCHOR_KEY` and run `references/escalation.md`'s resolve block. A candidate that was only quota-exhausted when the
state was written is eligible again: the next `resolve-injection`
refreshes quota, so it gets a real chance to have recovered. A permanently excluded one is never
retried (a pinned key is the exception: Restore drops it, since it is re-dispatched), and the task
keeps its fix round and its escalation anchor.

That Step 2 re-entry, escalation included, applies only when the file holds no `injection_json` (a
stop before any dispatch, where selection along the ladder is still pre-dispatch). When it holds
`injection_json`, a dispatch on that pair already failed, so at any `$FIX_ROUND`: both the one-shot wake after a `RETURNCODE` 75 carrying
`retry_after_s=` and `cycle=` (router quota or a spent transient ladder) and an owner's plain
"resume" re-dispatch that object unchanged through Step 3's `dispatch-task` and skip
`resolve-injection`, so no recovered or different candidate replaces the lane. Only an owner
who names a replacement pair re-enters Step 2, with that choice ("Owner-named replacement pair"). After the runner's cap
(its effective cap, 4 hours at most) the pinned lane refuses with exit 69 until its last attempt is
older than that cap or the owner deletes the state file the refusal names; relay the refusal's own
evidence, guess no retry time, and never re-resolve. A pinned `native` injection with `"fallback": "session"` instead keeps the saved injection and goes through Step 3's native branch with its session-fallback exception, with no `resolve-injection` and no jev.

## Resumable state: writing it

Both write blocks below (and every block that reads `$RESUME_STATE_PATH`) need the loader first:
the task-paths block alone sets `PROJECT_KEY` and `RESUME_STATE_PATH` and appends them to
`$SCALARS`, so the last line is always the current task's. A block here never assigns either name
and exits non-zero on an empty `$RESUME_STATE_PATH`.

The recoverable `quota_exhausted` stop ([`resolution-stops.md#owner-stop`](resolution-stops.md#owner-stop)) runs the block below in one `Bash` call and dispatches nothing.

Only a `"quota"` key is dropped from the saved exclusions and gets a fresh chance on resume. Every
other co-tried key, `"capacity"` included, is persisted as a permanent exclusion
(`compute_resume_exclusions`), so say so in the stop report: the owner retries such a key by
deleting the state file or by naming it ("Owner-named replacement pair").

Step 3's failed-dispatch paths (`"quota"` and `"real_error"`) do not edit this block. They run
the "Pinned-injection state write" variant below, which drops the two `WAVE_*` fold lines and
persists the current `$INJECTION_JSON` as `injection_json`.

```bash
# RESUME_STATE_PATH comes from the loaded scalars (the task-paths block set it): never recompute it.
if [ -z "$RESUME_STATE_PATH" ]; then echo "ERROR: RESUME_STATE_PATH is empty -- run the loader first"; exit 1; fi
INJECTION_JSON="$(cat "$RUN_DIR/INJECTION_JSON.json")"
PRIOR_EXCLUDED_KEYS_JSON="$(cat "$RUN_DIR/PRIOR_EXCLUDED_KEYS_JSON.json")"
PRIOR_REASONS_JSON="$(cat "$RUN_DIR/PRIOR_REASONS_JSON.json")"
WAVE_TRIED_JSON="$(cat "$RUN_DIR/WAVE_TRIED_JSON.json")"
WAVE_REASONS_JSON="$(cat "$RUN_DIR/WAVE_REASONS_JSON.json")"
# Fold THIS result's tried/reasons into the wave sets first, so a key from either Step 2 or
# Step 3's mid-dispatch quota branch keeps its real reason.
WAVE_TRIED_JSON="$(python3 -c 'import json,sys; print(json.dumps(sorted(set(json.loads(sys.argv[1])) | set(json.loads(sys.argv[2])["tried"]))))' \
  "$WAVE_TRIED_JSON" "$INJECTION_JSON")"
WAVE_REASONS_JSON="$(python3 -c 'import json,sys; a=json.loads(sys.argv[1]); a.update(json.loads(sys.argv[2])["reasons"]); print(json.dumps(a))' \
  "$WAVE_REASONS_JSON" "$INJECTION_JSON")"
printf '%s' "$WAVE_TRIED_JSON" > "$RUN_DIR/WAVE_TRIED_JSON.json"
printf '%s' "$WAVE_REASONS_JSON" > "$RUN_DIR/WAVE_REASONS_JSON.json"
# The persisted exclusions come from the tested subcommand, never inline set arithmetic: it drops
# every "quota" key and keeps permanent ones. --prior-excluded-keys-json is the PRIOR set, never
# the derived $EXCLUDED_KEYS_JSON, which carries no reasons.
RESUME_EXCLUDED_KEYS_JSON="$(python3 "$SHIM" resume-exclusions --tried-json "$WAVE_TRIED_JSON" \
  --reasons-json "$WAVE_REASONS_JSON" --prior-excluded-keys-json "$PRIOR_EXCLUDED_KEYS_JSON")"
# resume-exclusions returns keys only: persist prior reasons merged with this wave's, or a key
# carried over from an earlier wave loses its reason from the second resume on. Keep only the
# persisted keys' reasons: a dropped "quota" reason must not resurface as a prior one.
PERSIST_REASONS_JSON="$(python3 -c 'import json,sys; a=json.loads(sys.argv[1]); a.update(json.loads(sys.argv[2])); k=set(json.loads(sys.argv[3])); print(json.dumps({x: r for x, r in a.items() if x in k}))' \
  "$PRIOR_REASONS_JSON" "$WAVE_REASONS_JSON" "$RESUME_EXCLUDED_KEYS_JSON")"
STATE_JSON="$(python3 -c '
import json, sys
print(json.dumps({"framework": "superpowers", "plan_path": sys.argv[1], "task_index": sys.argv[2],
                   "fix_round": int(sys.argv[3]), "excluded_keys": json.loads(sys.argv[4]),
                   "tried": json.loads(sys.argv[5]), "reasons": json.loads(sys.argv[6]),
                   "last_dispatched_key": sys.argv[7], "escalation_anchor_key": sys.argv[8]}))' \
  "$PLAN_FILE" "$TASK_N" "$FIX_ROUND" "$RESUME_EXCLUDED_KEYS_JSON" "$WAVE_TRIED_JSON" \
  "$PERSIST_REASONS_JSON" "$LAST_DISPATCHED_KEY" "$ESCALATION_ANCHOR_KEY")"
python3 "$SHIM" write-resumable-state --path "$RESUME_STATE_PATH" --state-json "$STATE_JSON" \
  || { echo "ERROR: write-resumable-state failed: no state saved -- stop, schedule nothing"; exit 1; }
printf 'RESUME_STATE_PATH=%s\n' "$RESUME_STATE_PATH"
```

A non-zero exit of either state-write block saved nothing: show its error, schedule and re-arm no
wake, and stop for the owner without naming a state path.

On exit 0, stop as [`resolution-stops.md#owner-stop`](resolution-stops.md#owner-stop) says, naming `$RESUME_STATE_PATH`.

## Pinned-injection state write

Step 3's `"quota_cycle"` and `"quota"` branch (after its own fold) and `"real_error"` branch run this block verbatim
instead of the one above. It is the same write with the two `WAVE_*` fold lines removed and
`injection_json` added, so a wake or an owner re-invoke re-dispatches the exact injection that
stopped, at the same fix round and anchor. Do not assemble it by editing the block above.

```bash
# RESUME_STATE_PATH comes from the loaded scalars (the task-paths block set it): never recompute it.
if [ -z "$RESUME_STATE_PATH" ]; then echo "ERROR: RESUME_STATE_PATH is empty -- run the loader first"; exit 1; fi
INJECTION_JSON="$(cat "$RUN_DIR/INJECTION_JSON.json")"
PRIOR_EXCLUDED_KEYS_JSON="$(cat "$RUN_DIR/PRIOR_EXCLUDED_KEYS_JSON.json")"
PRIOR_REASONS_JSON="$(cat "$RUN_DIR/PRIOR_REASONS_JSON.json")"
WAVE_TRIED_JSON="$(cat "$RUN_DIR/WAVE_TRIED_JSON.json")"
WAVE_REASONS_JSON="$(cat "$RUN_DIR/WAVE_REASONS_JSON.json")"
RESUME_EXCLUDED_KEYS_JSON="$(python3 "$SHIM" resume-exclusions --tried-json "$WAVE_TRIED_JSON" \
  --reasons-json "$WAVE_REASONS_JSON" --prior-excluded-keys-json "$PRIOR_EXCLUDED_KEYS_JSON")"
PERSIST_REASONS_JSON="$(python3 -c 'import json,sys; a=json.loads(sys.argv[1]); a.update(json.loads(sys.argv[2])); k=set(json.loads(sys.argv[3])); print(json.dumps({x: r for x, r in a.items() if x in k}))' \
  "$PRIOR_REASONS_JSON" "$WAVE_REASONS_JSON" "$RESUME_EXCLUDED_KEYS_JSON")"
STATE_JSON="$(python3 -c '
import json, sys
print(json.dumps({"framework": "superpowers", "plan_path": sys.argv[1], "task_index": sys.argv[2],
                   "fix_round": int(sys.argv[3]), "excluded_keys": json.loads(sys.argv[4]),
                   "tried": json.loads(sys.argv[5]), "reasons": json.loads(sys.argv[6]),
                   "last_dispatched_key": sys.argv[7], "escalation_anchor_key": sys.argv[8],
                   "injection_json": json.loads(sys.argv[9])}))' \
  "$PLAN_FILE" "$TASK_N" "$FIX_ROUND" "$RESUME_EXCLUDED_KEYS_JSON" "$WAVE_TRIED_JSON" \
  "$PERSIST_REASONS_JSON" "$LAST_DISPATCHED_KEY" "$ESCALATION_ANCHOR_KEY" "$INJECTION_JSON")"
python3 "$SHIM" write-resumable-state --path "$RESUME_STATE_PATH" --state-json "$STATE_JSON" \
  || { echo "ERROR: write-resumable-state failed: no state saved -- stop, schedule nothing"; exit 1; }
printf 'RESUME_STATE_PATH=%s\n' "$RESUME_STATE_PATH"
```

## Owner-named replacement pair

After a pinned stop (a `real_error`, a bad injection, an owner stop on quota), the owner may name a
different pair. `resolve-injection` has no argument that pins a key, so exclude every other key:
the owner's pair is the only candidate left. This needs the stopped task's `injection_json` (its
`ladder_keys`, the failed `key`); a stop with none re-enters plain Step 2 once the owner fixed
the cause. The recipe also removes the owner's key from the prior permanent exclusions, so naming
a permanently excluded key (`"capacity"`, say) retries it. On a re-invoke run "Restore" first, then
fill the two literals and run:

```bash
OWNER_KEY="<the ladder key the owner named, exactly as in ladder_keys>"
FAILED_REASON="<the failed key's real reason from the stop report: auth, timeout, real_error, ...>"
python3 - "$RUN_DIR" "$OWNER_KEY" "$FAILED_REASON" <<'PY'
import json, os, sys
run_dir, owner, reason = sys.argv[1:4]
def get(name):
    with open(os.path.join(run_dir, name + ".json"), encoding="utf-8") as f:
        return json.load(f)
def put(name, value):
    with open(os.path.join(run_dir, name + ".json"), "w", encoding="utf-8") as f:
        f.write(json.dumps(value))
inj = get("INJECTION_JSON")
failed, ladder = inj["key"], inj["ladder_keys"]
if owner == failed:
    sys.exit("owner named the failed pair: re-dispatch the pinned injection instead")
if owner not in ladder:
    sys.exit("owner key is not in ladder_keys: " + owner)
tried = sorted(set(get("WAVE_TRIED_JSON")) | {failed})
reasons = {**get("WAVE_REASONS_JSON"), failed: reason}
put("WAVE_TRIED_JSON", tried)
put("WAVE_REASONS_JSON", reasons)
# resolve-injection drops every excluded key, so the owner's key leaves every exclusion set first
prior = set(get("PRIOR_EXCLUDED_KEYS_JSON")) - {owner}
put("PRIOR_EXCLUDED_KEYS_JSON", sorted(prior))
put("PRIOR_REASONS_JSON", {k: v for k, v in get("PRIOR_REASONS_JSON").items() if k != owner})
put("EXCLUDED_KEYS_JSON", sorted((prior | set(tried)) - {owner}))
put("ESCALATION_EXCLUDE_JSON", sorted(set(ladder) - {owner}))
# an owner-directed pick is checked against the owner's key, never a stale gate result
allowed = os.path.join(run_dir, "ESCALATION_ALLOWED_JSON.json")
if os.path.exists(allowed):
    os.remove(allowed)
PY
```

Then run `references/escalation.md`'s "Re-running resolve-injection with the floor" block unchanged
(it reads `ESCALATION_EXCLUDE_JSON` from the file; at any `$FIX_ROUND` that set is just every key but the
owner's, so no capability floor applies and the owner's key is excluded from neither channel), handle the result as Step 2 does, and confirm
`$INJECTION_KEY` equals `$OWNER_KEY`. A different key, `quota_exhausted` or `no_candidate`, or an injection with `"fallback": "session"`, means
the owner's pair is not eligible right now: STOP and report `reasons`/`detail`, never dispatch
another key. The fix round, `$LAST_DISPATCHED_KEY` and `$ESCALATION_ANCHOR_KEY` stay as they are,
`REPORT_MODE` stays `append`, and the new pick is dispatched and pinned like any other.

## Gates and guard inputs

SKILL.md Step 3 writes these at a task's first actual dispatch: whenever the loaded scalar `GUIDANCE_READY` is not `$TASK_N`, whatever `$FIX_ROUND` and `RESUME_FOUND` say, so the first dispatch after a resume that saved no injection writes them too.

- `$RUN_DIR/gates.txt`: the project's gate commands, one per line, copied verbatim: the commands its instruction file names as the gates to run before a commit (a list or fenced block under a heading about tests, gates or checks), else the commands of this task's own verify or `Run:` steps in the plan; never a command from prose you would have to reword. With neither, or when unsure which lines count, delete an old `gates.txt` and write none.
- `$RUN_DIR/guard.txt`: the caller's commit-guard text; with none, delete an old one and write none.
- Right after, record `printf 'GUIDANCE_READY=%s\n' "$TASK_N" | tee -a "$SCALARS"`, also when neither file was written.

A fix round, a quota wake and a pinned re-dispatch find `GUIDANCE_READY` equal to `$TASK_N` and reuse both files as they are, never rewriting them, so every dispatch composes the same blocks. A fresh start clears `GUIDANCE_READY` (block 1 of [config-check.md](config-check.md)), so a re-run writes both files anew. `--owner-config .aikit/config.toml` tells the implementer never to stage, commit or revert that file; it is an instruction, not enforcement.

## NEVER

Each rule is stated here; other places point back to it.

- **Never** persist `$EXCLUDED_KEYS_JSON` wholesale as `excluded_keys`: a same-wave `"quota"` exclusion would read as permanent (Step 2; `references/state-management.md`).
- **Never** call `resolve-injection` with `--exclude-keys-json` alone, omitting `--excluded-reasons-json`: prior-wave permanent reasons then read `"no_usable_dispatch"` (Step 2).
- **Never** read `key`/`runtime` off an injection result before checking `$INJECTION_MODE`: `quota_exhausted` and `no_candidate` carry neither (Step 2).
- **Never** put `$INJECTION_RUNTIME` into an exclusion set: a runtime id is not a ladder key (Step 3).
- **Never** fold `$ESCALATION_EXCLUDE_JSON` into `$EXCLUDED_KEYS_JSON`: it marks healthy,
  never-tried candidates excluded only for a capability floor (Step 3; `references/escalation.md`).
- **Never** let a fix-loop round overwrite `$REPORT_FILE`: `REPORT_MODE` is `write` at most once per
  task, `append` after, and every prompt after the first says APPEND (Step 3).
- **Never** parse the implementer status out of `$REPORT_FILE`, only from `$DISPATCH_RESULT_JSON["stdout"]`: the free-form report can mention DONE while it documents a failure (Step 3).
- **Never switch harness, provider or model** after a failed or unusable run.
  **Never re-resolve to another candidate after a failed dispatch.** Do not re-run `resolve-injection`
  to recover; re-dispatch only the persisted injection after its one-shot wait (Step 3; ai-kit-cross-ai sections 6 and 8). The one exception is a lane the owner flagged `usage_limited` that stops on quota: it moves to its configured fallback ([resolution-stops.md#owner-stop](resolution-stops.md#owner-stop)).
- **Never** run `trust-local` without the user's explicit yes, or ask twice in one run: it makes every later run execute the project config's commands (Step 2).
- **Never** grant push consent yourself: only the owner's yes counts (the start step).
- **Never** run a pending or untrusted review roster on the session model: the owner decides (`references/code-review.md`).
- **Never** run `fold.py boundary --next` during a run: it rewrites this unit's `.aikit/brief/SKILL.md` as `unit: next`, replacing the current unit's brief, with or without `--repo` (Step 1).
