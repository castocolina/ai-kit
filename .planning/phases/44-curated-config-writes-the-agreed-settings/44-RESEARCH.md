# Phase 44: curated-config writes the agreed settings - Research

**Researched:** 2026-11-28
**Domain:** ai-kit `ai-kit-gsd-curated-config` (stdlib-only Python) writing GSD 1.22.0 config through `gsd-tools`
**Confidence:** HIGH for Part A and the code facts (every claim below was read or run this session); MEDIUM where marked.

Provenance tags: `[VERIFIED: path:lines]` = file opened this session, anchor quoted; `[RAN: script]` = hermetic run, scratch
project and scratch HOME under `tmp/p44-plan/research/`; `[ASSUMED]` = not verified. All runs used `AI_KIT_REFUSE_REAL_HOME=1`.
No host CLI, no network, no real home config was touched.

<user_constraints>
## User Constraints (from CONTEXT.md)

Locked decisions D-01..D-09 stand and were not re-discussed (see `44-CONTEXT.md`). Claude's discretion: function and module names,
the allowed-effort source, the `response_language` literal, the graphify detection helper, the report wording. Deferred (out of
scope): an automatic effort sync under a standing approval; turning `workflow.use_worktrees` off.
</user_constraints>

## Summary

Part A: (1) GSD 1.22.0 **already re-runs the plan checker after `/gsd-plan-phase --reviews` amends a plan and before execution**,
by default; one key (`workflow.plan_check`, default true) controls it. Curated-config records the citation and writes no new key.
(2) Every curated-config **config** write already goes through `gsd-tools config-set` (the v1 commands through `gsd.config_set`,
the v2 `apply` through `config_set_strict`); the only direct writes are a rollback restore, the plan file, the runner script and
caches. An apply never touches a key outside the plan, except a deliberate reconcile on a freshly created config. (3) The
launch directory is the main checkout (`git rev-parse --git-common-dir` parent); repo code already finds it
(`host._main_checkout` / `_linked_main_checkout`); here it equals the checkout, so one sync.

Five SPEC statements are contradicted by the code (section "SPEC contradictions"); the largest is that **no role -> GSD agent map
exists**: skill assignment today is `skill_affinity.json` families, and `roles.py` is a model/effort module.

**Primary recommendation:** build on the existing v2 plan machinery (`make_entry`, `plan-set`, `apply` via `config_set_strict`,
`followups`); add new keys to the closed key set deliberately (they become reconcile candidates); validate effort values in
curated-config before the write, because `gsd-tools config-set` accepts any effort string.

## Part A

### A1. Plan checker after review (requirement 7)

(a) **YES, by default.** `[VERIFIED: .claude/gsd-core/workflows/plan-phase.md]`:
- :9 `Default flow: Research (if needed) -> Plan -> Verify -> Done. Orchestrates gsd-phase-researcher, gsd-planner, and gsd-plan-checker agents with a revision loop (max 3 iterations).`
- :975 `` **`## PLANNING COMPLETE`:** Display plan count. If `--skip-verify` or `plan_checker_enabled` is false (from init): skip to step 13. Otherwise: step 10. `` Nothing in the `--reviews` path skips step 10: `--reviews` only skips research (:346 `**Skip if:** `--gaps` flag or `--skip-research` flag or `--reviews` flag.`) and changes the planner prompt (:753 `**Mode:** {standard | gap_closure | reviews}`).
- :1033 the checker prompt carries `**Mode:** {standard | gap_closure | reviews}`; :1072 `**If Mode is reviews:** Read REVIEWS.md and verify each current actionable review finding is visible in executable PLAN.md content or explicitly deferred/rejected in the relevant PLAN.md.`; :1074 an invisible finding returns `## ISSUES FOUND`.
- :1125 `## 12. Revision Loop (Max 3 Iterations)`; :1274 `Spawn checker again (step 10), then increment `iteration_count`.`
- :1288 (bounce, only when `workflow.plan_bounce`): `After all plans are bounced, re-run the plan checker (step 10) on the modified plans`.
- `/gsd-plan-review-convergence` replans through the same workflow: `[VERIFIED: workflows/plan-review-convergence.md:610]` `Replan via inline Skill("gsd-plan-phase --reviews") — NOT wrapped in Agent(); inline lets plan-phase spawn gsd-planner/gsd-plan-checker at depth 1`.
- Before execution there is **no second check**: `rg -n -i "plan.check|plan-check|checker" workflows/execute-phase.md` matches only the agent list (:58 `- gsd-plan-checker — Reviews plan quality before execution`, :61, :64) and no gate.

(b) Controlling keys. `workflow.plan_check` (the only key gating step 10; init maps it: `[VERIFIED: bin/lib/init.cjs:1153]` `plan_checker_enabled: config.plan_checker`, alias `[VERIFIED: bin/lib/config.cjs:58]` `'plan_checker': 'workflow.plan_check'`). Per-run flag `--skip-verify` (:975). The iteration cap (3) and the stall handling are hard-coded in the workflow (:1125); `--max-cycles` (default 3, `plan-review-convergence.md:36-37` `if [ -z "$MAX_CYCLES" ]; then MAX_CYCLES=3; fi`) is a CLI flag of the convergence command, not a config key. `workflow.plan_review_convergence` gates only the convergence loop (`plan-review-convergence.md:60,68-76`), not the checker.

(c) Defaults. `workflow.plan_check` = `true` `[VERIFIED: references/planning-config.md:285]` `| `workflow.plan_check` | boolean | `true` | `true`, `false` | Run plan-checker agent to validate plans.` `[RAN: defaults_probe.sh]` on a fresh `{}` config: `config-get workflow.plan_check` prints `Error: Key not found: workflow.plan_check` but `query init.plan-phase 1 --pick plan_checker_enabled` prints `true`. `workflow.plan_review_convergence`: no default in the defaults manifest; absent key makes `config-get` fail and the workflow's `|| echo "false"` yields disabled `[RAN]` `Error: Key not found: workflow.plan_review_convergence`.

(d) `config-set` acceptance `[RAN: configset_probe.sh]`: `workflow.plan_check true`, `workflow.plan_review_convergence true`, `workflow.plan_bounce true` all print `"updated": true`. `plan_review.max_cycles` and an invented key are refused with `Error: Unknown config key: ... Valid keys: ...` (so no iteration-cap key exists).

**Result:** GSD does it by default. Curated-config writes nothing new for R7; it records this citation (dated SPEC amendment, D-08).
Note the existing writes: presets already set `workflow.plan_check: True` in every rigor `[VERIFIED: skills/ai-kit-gsd-curated-config/ai_kit_gsd_curated_config/presets.py:43,62,81]` and the v1 bundle sets it `[VERIFIED: workflow_defaults.py:21]` `"plan_check": True,`. The one residual risk to record in the plan text: an owner-set `workflow.plan_check = false` or a `--skip-verify` run disables the re-check; curated-config must never overwrite an owner `false` with a silent `true` for R7 (it should be a plan entry shown as the owner's choice).

**Proposed classification of the six R7 edge rows** (orchestrator amends the SPEC):

- boundary: **backstop**: held-out fixture: the amendment cites `plan-phase.md:975,1033,1274`; a fixture config with owner `workflow.plan_check = false` stays `false` after apply and the plan shows it. (Cap 3 is a GSD constant, not curated-config's.)
- adjacency: **backstop**: fixture: unplanned neighbours `workflow.plan_bounce` and `workflow.plan_review_convergence` survive an apply (they sit beside `plan_check`; bounce re-runs the checker, :1288).
- empty: **covered** by the R7 acceptance "fixture config shows the result (keys set, or unchanged)": a config with no `workflow.*` yields no new write for R7.
- ordering: **dismissed**: checker order (planner, checker, revision loop, then execute) is GSD workflow control flow (`plan-phase.md` steps 8-13), no key and no write of ours.
- precision: **dismissed**: the iteration cap and stall thresholds are GSD constants/keys outside this phase (`:1125`; `planner.stall_*` keys exist in `planning-config.md:44,328` and are not R7's).
- concurrency: **dismissed**: GSD runs planner and checker sequentially in one orchestrator; apply writes keys one after another.

### A2. Write path (requirement 1)

**Does every curated-config write go through `gsd-tools config-set`? Yes for the target config; the other writers are not config.**

Writers in `skills/ai-kit-gsd-curated-config/ai_kit_gsd_curated_config/*.py` `[VERIFIED: rg open(|write_text|json.dump(|os.replace|mkstemp|shutil.copy|config_set|config_backup]`:

| Place | Classification |
|---|---|
| `apply.py:742-753` `_apply_config_writes` -> `ctx.gsd_mod.config_set_strict(ctx.call, key, value)` | target config, through gsd-tools (v2) |
| `cli.py:110,120,147,250,341,355,454,478,492,502` `gsd.config_set(...)` (apply-profile, critical agents, execution, review, claude-md-path, workflow-defaults) | target config, through gsd-tools (v1) |
| `apply.py:817` `ensure_config_exists` -> `config-new-project` (cli.py:98 too) | target config creation, through gsd-tools |
| `apply.py:569,576-580` `config_backup.restore_backup(config_path, progress.backup)` inside `_rollback` | **direct write of the target config on failure** (restore); the AST test allows exactly this |
| `config_backup.py:51-62,99-121,204` (`mkstemp`, `open(...,"wb")`) | backup, snapshot and marker files |
| `plan_io.py:456` `cache.cache_write_text(target, canonical_json(plan), ...)` | the plan file (`write_plan`, atomic) |
| `apply.py:725` `cross_ai_script.write_script(plan)`; `cross_ai_script.py` | the cross-AI runner script |
| `gsd_docs.py:220,225` `cache.cache_write_text` | docs cache under `.aikit/gsd-docs/` |
| `skill_scan.py:36,109`, `frontend_detect.py:29`, `plan_io.py:36,386` `open(path, encoding=...)` | reads only |

`GsdTools` `[VERIFIED: skills/ai-kit-spec-review/ai_kit_spec/gsd_tools.py:137-141]`:
`class GsdTools(NamedTuple):` ... `node_bin: str` / `gsd_tools_path: str`. Resolved by `resolve_gsd_tools(env, start, ...)` (`:118`) from `gsd_tools_candidates` (project-local roots first, then host homes, then a `gsd_run` launcher on PATH; `:105-115`); curated-config resolves its own through `host.resolve_gsd_core` (`host.py:122-139`, labels `scope = "local" if install_root in local_set else "global"`).
`config_set` (`:263-286`): `[tools.node_bin, tools.gsd_tools_path, "config-set", key, _coerce_value(value), "--project-dir", project_dir]`, returns `(True, stdout)` or `(False, stderr)`, never raises on subprocess failure. `config_set_strict` (`:217-247`) takes a `ConfigCall(tools, project_dir, run_fn, env)` and runs `query config-set <key> <encoded> --project-dir <dir>`; `encode_value_strict` (`:176-205`) refuses values that config-set would re-type (strings equal to `true/false/null`, numeric-looking strings, strings starting `[`/`{`) with `ValueError(f"{key}: {detail} would be re-typed by config-set")`. `config_get` (`:289-315`) returns `ConfigGetResult(found, value, error)`; a clean miss is `stderr == f"Error: Key not found: {key}"`. There is no custom error class: failures are `(False, text)` tuples and `ValueError` from the encoder.

**Apply loop** `[VERIFIED: apply.py:805-839]`: `_prepare_writes` builds `rows = diff_entries(plan, live, inv)` and `writes = [*reconcile, *((row["key"], row["to"]) for row in rows if row["kind"] != "keep")]`, then `writes.sort(key=lambda row: write_order(row[0], "unset" if row[1] is None else "set"))`. `write_order` `[VERIFIED: :397-398]` is `(key.split(".")[0], 0 if op == "unset" else 1, key)`: **sorted by top-level key family, unsets first, then alphabetically by full key, not plan order.** This matters for the SPEC's ordering backstops: `graphify.auto_update` sorts before `graphify.enabled`, and `model_profile` (family `model_profile`) writes before `workflow.*`/`effort.*` only by alphabetical family accident. A "written in order" requirement needs a change to `write_order` or a different mechanism (see pitfalls).
Order of the whole apply `[VERIFIED: :871-899]`: open marker, take backup, `_pre_commit` (prepare writes, script step, config writes), report `applied`, cleanup, attach follow-ups. A failed `config_set_strict` records `report["failed_key"]`, `report["error"] = f"config-set {key} failed: ..."` and rolls back (restore backup + remove created runner), exit 1.

**Does an apply of a plan without key X leave X? Yes**, with one deliberate exception. `diff_entries` iterates `plan.get("entries")` only (`:129-146`); no code path unsets a key that is not a plan entry, except `reconcile_writes` (`:439-450`), which runs **only when `config_existed` is false** (`:830` `reconcile = reconcile_writes(plan, live, plan["host"]) if created_config else []`) and only for `presets.is_managed(key, host)`, `model_policy.*` and `resolve_model_ids` (claude). So an existing config's `workflow.skip_discuss` is never touched. Evidence of the idea in tests: `tests/test_curated_config_e2e.py:465-495` (v1 `apply-workflow-defaults` leaves `some_other_key` and `workflow.some_other_workflow_key`). **Pitfall for this phase:** `presets.is_managed` is true for every key in `MANAGED_KEYS` (all preset tables, conditional and cross-AI keys, `model_profile`) and `MANAGED_PREFIXES`; any new key added to those tuples becomes a reconcile-unset candidate on a freshly created config. Add the new keys (graphify, response_language, ...) to `closed_key_set`/probing **without** adding them to `MANAGED_KEYS`, or accept reconcile knowingly.

Test that records calls today `[VERIFIED: tests/test_curated_config_apply.py:1634-1667]`: `class _RecordingRun:` wraps a `FakeRun`, logs every argv in `argv_log`, and answers `row[0] == "node" and row[2] == "query" and row[3] == "config-set"` with `'{"updated": true}'`; `_config_set_keys(log)` (`:1690-1695`) returns the keys. Direct-write guard `[VERIFIED: :2879-2909]`: `class TestWritePathDiscipline` ... `test_apply_has_no_direct_write` runs `_apply_write_path_findings(tree)` over `apply.py`'s AST (`open "w"`, `os.replace`, `shutil.copyfile`, `cache_write_*`, and `restore_backup` outside `_rollback` are findings). The SPEC acceptance "a seam spy records only config-set calls" is thus a small extension of `_RecordingRun` (assert every argv is `config-set`/`config-new-project`/`agent-skills`).

**Validation gap (important for R1):** `[RAN: effort_probe.sh]` `config-set effort.agent_overrides.gsd-executor BOGUS` prints `"updated": true ... "previousValue": "medium"`: **gsd-tools does not validate effort values**; `plan_io._validate_entry_value` (`plan_io.py:976-993`) checks only cross-AI, timeout, command and agent_skills keys. So effort validation is entirely new curated-config code (see B4).

### A3. Worktree launch directory (requirement 6)

Owner rule (the only place it is written is the owner's memory, not a repo doc; `rg -n -i "launch dir"` over repo `*.md` outside `.planning` phases found nothing): `[VERIFIED: ~/.claude/projects/.../memory/feedback_gsd_agent_model_effort_via_gsd_tools.md:15]` `In a worktree session launched from the main checkout, subagent definitions load from the launch dir's `.claude/agents`. So also run `effort sync --apply --runtime claude --config-dir <main>/.claude --project-dir <worktree>`, and verify that `rg -l '^effort: xhigh'` comes back empty in both agents dirs.`

**Answer:** the second directory is the **main worktree** = `dirname(git rev-parse --path-format=absolute --git-common-dir)`. The sync arguments: `--config-dir <main>/.claude` (where the launch session loads agents) with `--project-dir <checkout>` (whose `.planning/config.json` holds the settings). Note this differs from today's `effort_sync_argv`, which derives both from one `project_dir` (`followups.py:121-133`).
Existing code that already finds it `[VERIFIED: ai_kit_gsd_curated_config/host.py:82-99,114-119]`: `_main_checkout(project_dir, run_fn)` runs `["git", "-C", project_dir, "rev-parse", "--path-format=absolute", "--git-common-dir"]` and returns `os.path.dirname(common)` when `os.path.basename(common) == ".git"` (else `None`); `_linked_main_checkout(project_dir, root, run_fn)` returns the main checkout only `if not main or os.path.normpath(main) == os.path.normpath(root): return None`, i.e. exactly "a linked worktree of another dir". Both are underscore-private; the plan must expose a public wrapper. Other repo spots using git-common-dir: `tools/common_probe.py:97`, `skills/ai-kit-commit-fold/scripts/flow_record.py:103`, `skills/ai-kit-spec-review/ai_kit_spec/capability_block.py:490`.
Live in this repo `[RAN]`: `git worktree list --porcelain` prints one entry (`worktree /var/home/bazzite/git/personal/ai-kit`, `branch refs/heads/gsd/phase-44-...`) and `git rev-parse --path-format=absolute --git-common-dir` prints `<repo>/.git`, so `_linked_main_checkout` returns `None`: **checkout is its own launch directory: one sync** (the adjacency backstop).
gsd-core worktree handling (not needed for the launch dir, recorded for the plan): executor worktrees are forked by the harness or by GSD (`planning-config.md:449`), `worktree.baseRef:"head"` lives in `.claude/settings.local.json`; `bin/lib/worktree-base-ref.cjs` and `worktree-safety.cjs` exist; `gsd-tools worktree` is a verb. I did not read them; no host env var carrying the launch dir was found `[ASSUMED]` (not searched exhaustively).

`effort sync` verb `[RAN: effort_sync_probe.sh]` (two scratch agents dirs, one config): usage is `gsd-tools effort sync --dry-run|--apply --runtime <host> --config-dir <dir> --project-dir <dir>` (as in `followups.py:122-134`); the only subcommand is `sync` (`Error: Unknown effort subcommand. Available: sync`). Output is JSON `{"synced": 2, "skipped": 0, "changes": [{"agent": "gsd-executor", "from": "high", "to": "medium"}, ...], "dry_run": false, "agents_dir": "<config-dir>/agents"}`; with no agent files: `"reason": "no GSD agent files found"`; a second apply prints `"synced": 0, "skipped": 2, "changes": []` (idempotent); a `--config-dir` containing a space works as one argv item (`agents_dir` printed with the space). Syncing the checkout's dir leaves the other dir's files untouched until its own sync. **Stale report option:** after the applies, `--dry-run` per directory returns `changes: []` when nothing is stale, else the stale agents with `from` (old) and `to`; the file path is `<agents_dir>/<agent>.md`. This reuses `followups.effort_dry_run_count` (`:137-160`, which returns `len(changes)`) with a variant that returns the list; no frontmatter parser is needed (the repo has none for agent files: only `lens_delivery.FRONTMATTER_RE` for skill names and the wizard's `tools/setup.py:912 _read_frontmatter`, neither stdlib-runtime-safe for this). D-07 says "re-read every agent file's frontmatter"; the dry-run comparison is gsd-owned and equivalent, but if the owner wants the literal re-read, a 10-line stdlib reader of the `effort:` line is the new code.

## Part B

### B4. Effort

- Allowed set. gsd-core: `[VERIFIED: .claude/gsd-core/bin/lib/model-resolver.cjs:957,963]` `const VALID_EFFORTS = ['minimal', 'low', 'medium', 'high', 'xhigh', 'max'];` and `const EFFORT_SET = new Set([...VALID_EFFORTS, 'inherit']);`; per-host `supported` sets `[VERIFIED: bin/lib/model-catalog.cjs:223-255]` `EFFORT_ARGV`: claude `'low','medium','high','xhigh','max'` (`clamp(minimal)=low`), opencode and pi add `'minimal'`, codex without `'minimal'`. `[VERIFIED: model-catalog.cjs:192-196]` `EFFORT_RENDERING.claude ... supported: new Set(['low', 'medium', 'high', 'xhigh', 'max'])`. No gsd-tools verb prints the set `[ASSUMED]` (the `effort` verb has only `sync`). ai-kit side: `[VERIFIED: roles.py:15]` `EFFORT_LADDER = ("minimal", "low", "medium", "high", "xhigh", "max", "ultra")` (mirror of gsd-core's ladder; includes `ultra`, which GSD rejects for codex, `model-catalog.cjs:340`) and `[VERIFIED: skills/ai-kit-spec-review/ai_kit_spec/lane_effort.py:20]` `CANONICAL_LEVEL_ORDER = ("none", "off", "minimal", "low", "medium", "high", "xhigh", "max")` (lane efforts, a different domain). **Recommendation (Claude's discretion):** a curated-config constant `ALLOWED_EFFORTS` = `VALID_EFFORTS + ("inherit",)` with a per-host narrowing from `EFFORT_ARGV[host].supported`, plus a unit/e2e test that regex-reads `model-resolver.cjs:957` from the checkout-local gsd-core so drift fails loudly (arch note: stdlib only, no node call needed).
- Today's producers. `presets.py:33-98` tables (`effort.routing_tier_defaults.{heavy,standard,light}`, `effort.agent_overrides.gsd-executor`, `gsd-code-fixer`, rigorous `gsd-code-reviewer`), written as plan entries by `recommend._preset_layer` (`:122-131`) `make_entry(ctx, key, ctx.preset[key], "preset", why, **extra)`. Entry shape `[VERIFIED: recommend.py:84-98]` keys `key`, `op`, `value`, `source`, `why`, `existing` (+ `**extra`: `status`, `candidates`, `effect`). A concrete one (derived from the code above, standard rigor): `{"key": "effort.agent_overrides.gsd-executor", "op": "set", "value": "medium", "source": "preset", "why": "rigor standard preset (spec §5)", "existing": None}`. `source` values in use: `preset`, `catalog-score`, `native` (grep of `make_entry(`), **not** the SPEC's "installed docs / ai-kit seed / unverified" labels; those would be new values (or `effect` text such as `presets.py:132-135` `"unverified: ..."`).
- Agent file after sync `[RAN]`: `.claude/agents/gsd-executor.md:12:effort: high` before, `effort: medium` after `effort sync --apply` (line 12, after `name:` at line 2). `[VERIFIED: model-profiles.md:229-240]` effort is baked into `.claude/agents/gsd-*.md` frontmatter and "has no effect until `gsd_run effort sync --apply`".
- Existing frontmatter readers: none for agent `effort:` (see A3).

### B5. `followups.py` `[VERIFIED: followups.py full read]`

- `HOST_DIRS = {"claude": ".claude", "codex": ".codex", "opencode": ".opencode"}` (:18); `EFFORT_SYNC_HOSTS = ("claude", "codex", "opencode")` (:19); `REQUIRE_IDS = ("installer", "effort_sync")` (:24).
- `effort_sync_argv(node, tools, host_name, project_dir, *, apply)` (:112-134) returns `[node, tools, "effort", "sync", flag, "--runtime", host_name, "--config-dir", os.path.join(project_dir, host_dir), "--project-dir", project_dir]`.
- Row shape: `class FollowUp(NamedTuple): id, argv, cwd, purpose, alternative, detail` (:33-39) printed by `followup_dict` (:163-172). **There is no per-row `disclosures`, `required/recommended` or `fingerprint`**: those are block-level: `build_followups` returns `{"required": [...], "recommended": [...], "notes": [...], "disclosures": [...], "approve_with": "..."}` (:419-425); `recommended` holds `map_codebase` (:194-202); `disclosures()` are installer-only (:182-191).
- Approval path: `ai-kit-gsd-curated-config followups --plan P --inventory I --project-dir D [--approve --require installer,effort_sync --fingerprint F]` (`cli.py:962-973,764-796`). Token = `--approve` plus `--fingerprint`, `block_fingerprint(required)` = sha256 of `[{"id","argv","cwd"}...]` truncated to 16 hex (:367-370); refused when a marker is held or the fingerprint differs (`cli.py:745-761`). `run_followups` runs the rows of `block["required"]` in order and stops at the first failure (:486-520).
- **Two-directory consequence:** `_followup_force_ids` accepts only ids in `REQUIRE_IDS` (`cli.py:738-742`) and `_approve_with` builds `--require` from `REQUIRE_IDS` membership (:373-392). Two effort rows need either one id used twice (the id set dedupes) or a second id added to `REQUIRE_IDS` (then SKILL.md/test text that lists the ids changes). The approval fingerprint covers both rows automatically because both sit in `required`.
- Notes: `_no_effort_host_note` `effort sync not offered on {host}: no effort: frontmatter` (:205-206); `_missing_local_note` `effort sync not offered: no project-local gsd-core for ...` (:209-214); `_workstream_note` (:217-222); `_config_dir_note` `effort sync --config-dir value is inferred from the host layout (unverified)` (:225-226). Offer blocked by `_effort_blocked` (:305-324). Note: `followup_ids` only offers `effort_sync` when a changed key starts with `effort.` (:84-88).

### B6. Workflow defaults, detectors and keys

- `workflow_defaults.py` is **not** "writes the two UI flags": it is `WORKFLOW_DEFAULTS` (27 literal `workflow.*` keys, `:19-47`, e.g. `"plan_check": True`, `"skip_discuss": False`, `"plan_bounce": False`) and `EXCLUDED_KEYS` (`:51-60`, `ui_phase`, `ui_review`, `cross_ai_*`, `plan_review_convergence`). Its only caller is the **v1** command `cli.py:467-521 _cmd_apply_workflow_defaults` (loops `gsd.config_set(... f"workflow.{key}" ...)` then writes `workflow.ui_phase`/`workflow.ui_review` from `--ui-phase/--ui-review`). Pinned by `tests/test_curated_config_apply.py`, `tests/test_ai_kit_gsd_curated_config.py`, `tests/test_curated_config_e2e.py`.
- The v2 path writes the UI flags through presets: `[VERIFIED: presets.py:183-192]` `values["workflow.ui_phase"] = bool(project.get("frontend", False))`, `if rigor == "standard": values["workflow.ui_review"] = values["workflow.ui_phase"]`. **But** `mvp` sets `"workflow.ui_review": False` (:51) and `rigorous` sets `"workflow.ui_review": True` (:89) regardless of the frontend verdict. And `[RAN: defaults_probe.sh]` on a fresh config `config-get workflow.ui_phase` and `workflow.ui_review` both print `true` (GSD default on), so a non-UI project needs an explicit `false`.
- `frontend_detect.py` public API `[VERIFIED: :40,78]`: `package_json_deps(project_dir, isfile_fn=..., read_fn=...)`, `detect_frontend_present(project_dir, isfile_fn=os.path.isfile, read_fn=_read_text) -> bool` (package.json deps in `("react", "vue", "svelte", "next", "@angular/core", "solid-js")` OR a README word-boundary hit in `("react", "vue", "svelte", "angular", "next.js")`). `claude_md_detect.py` `[VERIFIED: :12-24]` `_CANDIDATE_FILENAMES = ("AGENTS.md", "CLAUDE.local.md", "AGENTS.local.md", "CLAUDE.md")`, `detect_claude_md_path(project_dir, isfile_fn=os.path.isfile)` returns `"./<name>"` or `None`. Both feed `project_facts.py:64-68` (`"frontend"`, `"instruction_file"`, `"intel_index_present"`).
- Installed-docs keys (`.claude/gsd-core/references/planning-config.md`):
  - `response_language`: `:52` default `null`; `:271` `| `response_language` | string\|null | `null` | Any language name | Language for user-facing prompts (e.g., `"Portuguese"`, `"Japanese"`) |`; the literal for English is `[VERIFIED: :497]` `"response_language": "English"`.
  - `claude_md_path`: not documented in planning-config.md; default `[VERIFIED: bin/shared/config-defaults.manifest.json:16]` `"claude_md_path": "./.claude/CLAUDE.md"` and `templates/config.json:54`. `plan_edit.STRING_KEYS` already keeps it a string (`plan_edit.py:29-36`).
  - `git.branching_strategy` default `"none"` (`:34,13`), values `"none"|"phase"|"milestone"` (`:344`); `git.phase_branch_template` default `"gsd/phase-{phase}-{slug}"` (`:39,349`); `:435` `The `phase_branch_template` ... fields are only used when `branching_strategy` is set to `"phase"``.
  - `intel`: the key is `intel.enabled` `[VERIFIED: :396]` `| `intel.enabled` | boolean | `false` | ... Enable queryable codebase intelligence system.`; a capability-owned key (`workflows/settings.md:553`). Already in presets (`presets.py:52,70,90`), not at mvp.
  - `workflow.use_worktrees` `[VERIFIED: :42]` `| `workflow.use_worktrees` | `true` | Whether executor agents run in isolated git worktrees. ... if your branch is ahead of `origin/HEAD` (a diverged milestone or feature branch), GSD auto-degrades to sequential and prints a warning; set `worktree.baseRef:"head"` in `.claude/settings.local.json` to restore parallel execution.` Case 1 detail `[VERIFIED: :449]` `GSD automatically degrades to sequential execution for that run and prints a one-line `⚠ Worktree base mismatch` warning. To restore parallel execution permanently, set `worktree.baseRef:"head"` in `.claude/settings.local.json` (run `gsd_run worktree set-baseref`).` Case 2 `[VERIFIED: :449]` `On a runtime whose declared `dispatch.isolation` is `none`, an explicit `true` is a config the execution workflows fail closed on; `/gsd-health` reports it as warning `W025` and `/gsd-settings` offers to repair it (#2486).` (The SPEC's second case wording "`worktree.baseRef:"head"` degrade" is the restore, not a degrade.)
- `config-set` acceptance `[RAN: configset_probe.sh]`, each printed `"updated": true`: `response_language English`, `claude_md_path AGENTS.md`, `git.branching_strategy phase`, `git.phase_branch_template gsd/phase-{phase}-{slug}`, `intel.enabled true`, `workflow.use_worktrees true`, `graphify.enabled true`, `graphify.auto_update true`, `workflow.ui_phase true`, `workflow.ui_review true`, `workflow.cross_ai_execution true`, `model_profile balanced`, `dynamic_routing.enabled true`, `effort.routing_tier_defaults.heavy xhigh`, `effort.agent_overrides.gsd-executor medium`. `intel.enabled`, `graphify.enabled`, `workflow.ui_*` and `dynamic_routing.*` are accepted even though the "Valid keys" list in the refusal text omits them (capability/pattern keys); the refusal text lists `graphify.auto_update`, `git.*`, `response_language`, `claude_md_path`, `workflow.use_worktrees`.
- Note: `claude_md_path` needs a missing-file refusal that gsd-tools does not give (it accepted `AGENTS.md` in a project with no such file) `[RAN]`: the check is curated-config's (`claude_md_detect` only ever returns existing files).

### B7. Graphify

- `workflows/settings.md:58-59` `- `graphify.enabled` — enable project knowledge graph (/gsd-graphify) (default: false if absent)` / `- `graphify.auto_update` — opt-in: auto-rebuild graph after main HEAD advances (#3347) (default: `false`)`; `:141` `If `graphify.enabled` is off, omit the `graphify.auto_update` question and preserve the existing `graphify.auto_update` value in config (do not overwrite).` (GSD's own order is enabled first.)
- `bin/lib/graphify.cjs:36` `message: 'graphify is not enabled. Enable with: gsd-tools config-set graphify.enabled true'`; `:98` `'graphify is not installed.\n\nInstall with:\n  uv pip install graphifyy && graphify install'`; detection `:94` `execTool('graphify', ['--help'], { timeout: 5000 })`.
- `references/planner-graphify-auto-update.md:9` `When `graphify.auto_update: true`, the bundled `hooks/gsd-graphify-update.sh` PostToolUse hook fires after HEAD-advancing git operations on the default branch and dispatches `graphify update .` in a detached subprocess.`; `:67` `The auto-update mechanism is opt-in (`graphify.auto_update: false` by default per issue #3347).`
- Effect text for plan entries: `graphify.enabled` = "enable `/gsd-graphify` commands, builds and queries a project knowledge graph in `.planning/graphs/`" (`settings.md:457` `Enable /gsd-graphify commands. Builds and queries a project knowledge graph.`); `graphify.auto_update` = the :9 sentence.
- Existing detection in the repo: `skills/ai-kit-commit-fold/scripts/flow_index.py:190-194` `exe = which("graphify")` ... `"graphify: not installed; would run graphify update ."` (binary only, `which` injected); `skills/_shared/ai_kit_rules_common/tool_presence.py:35-38` counts presence as `shutil.which("graphify", path=search_path) is not None or os.path.isdir(os.path.join(root, "graphify-out"))` (binary **or** an output dir, wider than D-05's "binary installed"). Curated-config's own pattern is an injected `deps.which_fn` (`gsd_catalog.resolve_node_binary(deps.which_fn)`, used at `followups.py:351`). **Recommendation:** `deps.which_fn("graphify")` inside curated-config (no cross-skill import; honest to D-05). The inventory does **not** record installed tools besides CLIs: `inventory.py:170-182` records `installed_runtimes` only; so add one inventory fact (e.g. `project.graphify_installed`, plumbed like `project.intel_index_present`, `plan_io.py:299`) or detect inside recommend via a seam.
- `fold_adapters._graphify_config` (`:491-521`) already reads `graphify.enabled` and `graph_path` for the index flow: ai-kit's graphify copy only applies when `graphify.enabled` is true, a reason to write it on a project that has graphify.

### B8. Skills (requirement 3)

- `skills.py` is the **affinity-family** resolver: `validate_affinity` (`:67`), `resolve(affinity, inv, facts, rigor)` (`:304`), `proposals` (`:403`), `locate` (`:136`), `reference_for` (`:156`), constants `PROPOSAL_CAP = 10`, `NOT_INSTALLED = "not installed"`. It reads `skill_affinity.json` (`plan_io.AFFINITY_PATH`, `plan_io.py:25`; loaded in `cli.py:555`): 10 families `{id, skills, agents, when}`, e.g. `{"agents": ["gsd-code-reviewer","gsd-security-auditor","gsd-nyquist-auditor","gsd-eval-auditor","gsd-ui-auditor"], "id": "ponytail-reviewers", "skills": ["ponytail-review","ponytail-audit"], "when": null}`; `when` is one of `presets.GATES = ("tdd_mode","frontend","db","system_one_backend")`.
- `roles.py` `[VERIFIED: :1-16]` `"""Role selection helpers for spec §4 ..."""`: it is **model/effort/tier** logic (`TIER_PURPOSE`, `EFFORT_LADDER`, `claude_alias_for`, `clamp_effort`, ...). **There is no skill-role -> GSD-agent mapping anywhere.** D-04's "through the existing roles.py" is wrong; the mapping must be created (new data or code). Risk: the same role maps to different agent sets today (`review_lens` skills `ponytail-review`/`ponytail-audit` -> five reviewer agents, `ponytail-debt` -> `gsd-verifier` only, `reducing-entropy` -> `gsd-code-reviewer`+`gsd-code-fixer`); a pure role -> agents function changes today's wiring unless the table keeps per-skill exceptions.
- Role table `[VERIFIED: skills/ai-kit-spec-review/references/skill-roles.json]`: `{"schema": 1, "roles": ["review_lens", "edit_lens", "ui_lens", "code_index", "decision_helper", "host_control", "skill_judge", "unsorted"], "rows": [...]}`, row shape `{"name": "impeccable", "kind": "skill", "role": "ui_lens", "source": "judged 2026-11-16 from the skill's own description"}` (14 rows; `simplify` carries `"built_in": "claude"`; the MCP row carries `launch`). Loaded by `skill_table.load_seed` (`ai_kit_spec/skill_table.py:32-39`); user sorts live in `[skills.roles]` of `.aikit/config.toml` (`user_roles`, `:107-125`). Skills in `skill_affinity.json` such as `test-driven-development`, `frontend-design`, `systematic-debugging`, `mermaid-diagrams`, `react-dev`, `database-schema-designer` are **not** in the seed table (they would be `unsorted`).
- Inventory: `inventory._skill_roles` (`inventory.py:380-391`) puts `parts["skill_roles"] = table.scan(env, project_dir)` (per host: `{"skills": [{"name","role","role_source","path","root_kind","addressable"}], "roots", "mcp", "mcp_note", "notes"}`, `skill_table.py:216-242`), emitted in the inventory (`:464`); an absent review package leaves it out with a note (`:374-377`).
- `classify-skills` offer: `cli.py:1107-1128` `sub.add_parser("classify-skills").add_argument("--cwd", default=None)` and `confirm-skill-role --name --role [--global] --cwd`, handled by the review package's `skill_classify.COMMANDS` (advisory jev proposals); SKILL.md `:369` documents it ("for an `unsorted` skill run `... classify-skills --cwd "<target>"` (advisory proposals when jev is installed, none without it)"; it names the file a sort writes `<target>/.aikit/config.toml`).
- Proposed category for the `unclassified` R3 edge row: **adjacency**, resolved as **covered/backstop**: "a skill whose role maps to no GSD agent (e.g. `code_index`, `decision_helper`, `host_control`, `skill_judge`, or a role with no agent entry) is neither assigned nor offered to classify-skills; an `unsorted` skill is offered, never assigned". Check: held-out fixture with one skill per outcome (role with agents -> assigned; role without agents -> listed as "no agent" note; `unsorted` -> in classify offer; absent from host -> nowhere). A second candidate row, **empty** (host with no skills) -> no `agent_skills` entries and a note; backstop fixture.

### B9. Lens wiring (requirement 5)

- Phase 39 names it `[VERIFIED: 39-CONTEXT.md:218,288-289]` `... Lens wiring is 44's.` / `**Phase 44**: wires lenses into GSD agents from the table, and for a rendered GSD hook generates the `--prepend-file` block with `capability-block` and carries a window to the runner (the runner never reads the catalog).` The second half (hook `--prepend-file` block, window) is **not** in the SPEC's R5; flag it as an unowned item (A open question below).
- Where it is stored: GSD config `agent_skills.<agent>` lists (plus the generated lens brief `.planning/lens-brief/SKILL.md` that lists expected lenses). ai-kit's own current wiring `[VERIFIED: .planning/config.json:102-106]` `"gsd-code-reviewer": ["global:ponytail:ponytail-review", ".planning/lens-brief", "skills/jev-fast-decision"]` and `[VERIFIED: .planning/lens-brief/SKILL.md:14-21]` `## Expected lenses` `- gsd-ui-researcher: global:impeccable`, `- gsd-ui-checker: global:impeccable`, `- gsd-ui-auditor: global:impeccable`, `- gsd-planner: global:ponytail:ponytail`, `- gsd-plan-checker: global:ponytail:ponytail`, `- gsd-code-reviewer: global:ponytail:ponytail-review`. The checker that pins the shape `[VERIFIED: tools/check_dogfood.py:384-421]`: `LENS_BRIEF_ENTRY = ".planning/lens-brief"`, lens first, `.planning/lens-brief` right after the lens, `skills/jev-fast-decision` present, `BRIEF_AGENTS = ("gsd-phase-researcher", "gsd-planner", "gsd-executor")` also carry `.aikit/brief` after the lens-brief. Again the agent <-> lens map exists only as the brief's list (`check_dogfood._expected_lenses`); no curated-config code holds it. So **R5 needs the same new role -> agent table as R3**, with these ai-kit facts as the golden target: `ui_lens` -> `gsd-ui-researcher`, `gsd-ui-checker`, `gsd-ui-auditor`; planner/plan-checker get the `edit_lens` `ponytail`; `gsd-code-reviewer` gets a `review_lens`.
- Runtime ability to load plugin skills: not recorded as a field. Closest facts: `skill_table.HOST_SKILL_ROOTS` (claude, codex, opencode, cursor, copilot, pi, agents) and `[VERIFIED: skill_table.py:172]` the comment `codex and copilot loading these folders is unverified`; plugin skills are scanned **for claude only** (`_host_entry`: `if host == "claude": skills.extend(plugin_skills)`, `:232-233`; plugin rows have `root_kind: "plugin"`). `skill_scan.ponytail_visibility` documents "Claude plugin skills are not counted" (`skill_scan.py:295-298`). So "plugin skill on a runtime that cannot load it" = a `root_kind == "plugin"` row under a non-claude host, which cannot occur in today's scan; the fixture must build such a row by hand or the plan adds a runtime-loads-plugins table (new, `[ASSUMED]` it is simply `claude`).
- A fixture for "copy of ai-kit's own wiring yields an empty change" must be synthetic (tests never read `.planning/`: AGENTS.md "No test reads the repo's `.planning/`"): copy the six `## Expected lenses` lines and the `agent_skills` shape above into `tests/fixtures/` (the existing `tests/fixtures/curated_config_v2/repo-config.json` has an `agent_skills` block at line 87 and is a v2 config fixture, not the lens wiring).

### B10. jev

- Only `changelog.py` calls jev today `[VERIFIED: rg "jev_names|find_jev|ask_items"]`: `jev = gsd_catalog.load_ai_kit_spec_module("jev_names") if entries else None` (:176), `entry_path = jev.find_jev(env)` (:177), `answers = jev.ask_items(entry_path, items, env, _budgeted(run, JEV_BUDGET_SECONDS), strict=True)` (:191), floor `STABLE_TOP` from `lane_order` (:186), bounded run via `detection.bounded_run` (:188-190). Items are `{"id","type":"choice","instructions","context","criteria"}` with a redacted, ASCII, length-capped summary (`changelog.py:150-157`).
- **`recommend.py`, `skills.py` and `skill_scan.py` do not call jev** (they only mention the `jev-fast-decision` skill name: `skills.py:456-462`, `recommend.py:1095-1096,1144-1147`). The SPEC's "jev is already used in recommend.py, skills.py and skill_scan.py" is wrong; "effort classified with jev when present" is new code, modelled on `changelog.jev_label_entries`.
- No-jev fallback: absent module/`find_jev` -> `{}` (changelog.py:178-179) and the keyword default decides, with `decided_by` recorded (`DECIDED_JEV`/`DECIDED_DEFAULT`, `:25`). For effort the fallback is "catalog or default effort is used and the run says so" (SPEC R1).
- Payload test analogs `[VERIFIED: tests/test_curated_config_changelog.py]`: `TestJevPayload` (:375, records the items passed to `ask_items`), `TestJevNeverGates` (:417), `TestJevBudget` (:474), `TestInstructionReachesJevAsData` (:516), `TestJevBudgetStopsTheWholeClient` (:539); patch seams `mock.patch.object(jev_names, "find_jev", return_value=None)` (:44) and `... "ask_items", return_value=answers` (:48-49).

### B11. Tests and docs

- Curated-config modules in `tests/` `[RAN: ls | rg curated]`: `test_curated_config_{apply,apply_e2e,cascade,changelog,cross_ai,docs,e2e,flow_text,followups,golden,gsd_docs_cli,inventory,plan_edit,recommend,script,skills,v1_records}.py`, `test_ai_kit_gsd_curated_config.py`, `test_ai_kit_gsd_curated_config_matrix.py`, `test_gsd_curated_eval.py`, plus helper `gsd_curated_eval.py`. Pin points: `workflow_defaults` -> `test_curated_config_apply.py`, `test_ai_kit_gsd_curated_config.py`, `test_curated_config_e2e.py`; `followups` -> `test_curated_config_followups.py` (no test names `REQUIRE_IDS`/`effort_sync_argv` literally); `skills` -> `test_curated_config_skills.py` (`TestAffinityResolve`, `TestAffinityValidation`, `TestSkillInventoryEndToEnd`); `apply` -> `test_curated_config_apply.py`.
- `tests/test_skill_evals_shape.py` `[VERIFIED: :17-19,53-56]` `ID_RE = re.compile(r"^(casual|precise|edge)-[a-z0-9-]+$")`, `EVAL_KEYS = {"id", "prompt", "expected_output", "files", "assertions"}`, each eval needs `2+ assertions of 20+ characters`; ids must be unique; each prefix must occur at least once; every skill must list at least one eval input file overall. `evals.json` today has **9** evals (`[VERIFIED: evals.json:5,15,26,37,47,59,71,83,95]` ids `casual-configure-gsd-fast` ... `edge-pi-provider-unset-outside-bash-tool`), not 6 as the SPEC says. One eval's shape: `{"id": "casual-just-apply-it", "prompt": "just apply it, whatever the recommendation is, I trust it", "expected_output": "Runs the recommendation, shows every dry-run add, change and remove row ...", "files": [], "assertions": ["The answer shows the dry run, one full dotted key per row, before any apply step.", ...]}`. New ids to add: e.g. `edge-unplanned-key-survives-apply`, `precise-graphify-flags-with-effects`, `precise-two-directory-effort-sync`.
- `SKILL.md`: 461 lines (`wc -l`); I found no line-cap test (`rg` over `test_curated_config_flow_text.py`, `test_skill_evals_shape.py`, `test_cross_ai_docs_text.py` for a line limit: none). skill-judge applies its own size dimension at the judge step `[ASSUMED: not checked here]`.
- Doc anchors: `tests/test_curated_config_flow_text.py` (31 tests) pins the SKILL.md flow text (cascade bullets, update offer phrases such as `"every `update.disclosures` line"`, `"gsd update"` only with `never`); `tests/test_cross_ai_docs_text.py:22,129-135` reads `CURATED_SKILL = REPO / "skills/ai-kit-gsd-curated-config/SKILL.md"` and the curated row of the skills table, and `:397-406` pins phrases (`test_curated_skill_names_the_new_rules`). Any SKILL.md edit must keep those phrases; run both modules after editing.

### B12. pylint pressure

`[RAN: count_stmts.py]` (ast.stmt count, approximates pylint): `_build_parser statements: 50` with `max-statements=50`: **at the cap; one more statement fails pylint** (pylint itself is not installed in this environment, so the count is approximate: MEDIUM). Existing helpers: `_register_ensure_runner_parser`, `_register_followups_parser` (`cli.py:962`), `_register_gsd_docs_parser`, `_register_cascade_parser`, `_register_read_parsers` (`:998`, 4 statements, the aggregator for read commands), `_register_plan_edit_parsers` (`:1005`), `_register_skill_sort_parsers` (`:1107`). New subcommands or flags go into a new `_register_*` helper called from `_build_parser` as **one** replacement statement (swap an existing inline block for the helper call, since adding a call line is +1): safest is to add the new parser inside `_register_read_parsers` (called already) or `_register_followups_parser`. `_cmd_followups` is at 24 statements (cap 50) and `main` at 8; the dispatch table `_COMMAND_HANDLERS` (:1131-1154) needs one entry per new command.

### B13. Edge floor `[RAN]`
`python3 skills/ai-kit-gsd-spec-discuss/scripts/edge_floor.py check .planning/phases/44-curated-config-writes-the-agreed-settings/44-SPEC.md`:
```
{
 "ok": true,
 "floor_rows": 33,
 "table_rows": 33,
 "missing": [],
 "unmarked_extra": [],
 "unclassified_not_unresolved": []
}
```

## SPEC contradictions found (the orchestrator amends the SPEC, not this file)

1. **R3/D-04 role -> agent map does not exist.** `roles.py` is model/effort code (`roles.py:1-16`); skill assignment is `skill_affinity.json` families (skill name -> agents, 10 families); the role table `skill-roles.json` has no agent field and misses most affinity skills. R3/R5 need a new role -> agent table, and the same role currently maps to different agent sets.
2. **"`workflow_defaults.py` writes the two UI flags" (Background, R2 Current) is false**: it is a 27-key literal bundle used only by the v1 command; v2 writes UI flags via presets, with `mvp` forcing `ui_review false` and `rigorous` forcing `ui_review true` regardless of UI detection (`presets.py:51,89`), which conflicts with R2's "UI project both true, non-UI false". Also GSD's own default for both flags is `true` (RAN), so non-UI needs an explicit `false`.
3. **"jev is already used in recommend.py, skills.py and skill_scan.py" is false**; only `changelog.py` calls jev. R1's "effort classified with jev when present" is new code.
4. **R1 "sets the balanced profile / presets already write dynamic_routing.* for the adaptive profile"**: today's flow passes `--profile adaptive` (`SKILL.md:121,127`), `balanced` is valid (`cli.py:49`) but not the flow's default, and `dynamic_routing.*` comes from the `rigorous` preset only (`presets.py:94-96`), not from the profile. Which profile Phase 43's "profile becomes a default" means is undecided in the files read.
5. **Evals count**: 9 today, not 6 (`evals.json`).
6. Minor: the second `use_worktrees` docs case is mis-stated in the SPEC as `worktree.baseRef:"head"` degrading; per the docs `baseRef:"head"` restores parallel execution (`planning-config.md:42,449`). D-08 / R7 edge classifications above replace the six unresolved rows. The SPEC also says "**write order = plan order**" for ordering backstops, but apply sorts by `write_order` (family, unset-first, key).

## Standard Stack

Stdlib-only Python, no new dependency (AGENTS.md runtime rule). Reuse, do not add: `make_entry`/`plan-set`/`plan-unset`, `config_set_strict` + `_RecordingRun`, `followups` block + fingerprint, `host._linked_main_checkout`, `gsd_catalog.load_ai_kit_spec_module("jev_names")`, `frontend_detect`, `claude_md_detect`. **Package Legitimacy Audit:** no external packages are installed by this phase; none to audit.

## Architecture Patterns

```
recommend (plan entries: key, op, value, source, why, existing, effect)
   -> plan-set / plan-unset (owner edits)        -> plan.json (atomic write)
   -> apply --dry-run (diff_entries: add/change/remove/keep)
   -> apply: marker -> backup -> writes sorted by write_order -> config_set_strict -> gsd-tools config-set
        failure -> _rollback (restore_backup, the only direct config write)
   -> followups (required rows: installer, effort_sync x N dirs) -> --approve --fingerprint -> run_followups
   -> stale report: effort sync --dry-run per dir, changes[] non-empty = stale agent files
```

Patterns: one plan entry per default with `why` and a visible label; owner-set values become `keep`-style entries (never overwritten); new detectors take injected `isfile_fn`/`which_fn`/`run_fn` seams like the existing ones; new CLI parsers via `_register_*` helpers.

## Don't Hand-Roll

| Problem | Use instead |
|---|---|
| writing config | `gsd-tools config-set` through `config_set_strict` (never a JSON write) |
| the main worktree path | `host._linked_main_checkout` (expose publicly) |
| effort drift detection | `effort sync --dry-run` `changes[]` |
| jev calls | `jev_names.find_jev` + `ask_items` with the `changelog` budget/floor pattern |
| atomic file writes | `ai_kit_spec.cache.cache_write_text` |

## Common Pitfalls

1. **Reconcile on a fresh config.** New keys added to `MANAGED_KEYS` become unset candidates (`apply.py:431-450`) when the config is created by the apply. Keep new keys out of `MANAGED_KEYS` or test the fresh-config path.
2. **Write order is not plan order.** `write_order` groups by top-level family (`apply.py:397-398`); `graphify.auto_update` writes before `graphify.enabled`. Order-sensitive requirements (graphify, profile before overrides) need `write_order` changed (with `tests/test_curated_config_apply.py` ordering tests updated) or must be proven order-independent: GSD's `graphify.auto_update` is documented as preserved while enabled is off (`settings.md:141`), so the order may not matter functionally, but the SPEC backstop says it does.
3. **gsd-tools does not validate effort values** (RAN `BOGUS` accepted); effort validation must run before any write, per host (`EFFORT_ARGV` sets differ: `minimal` is not valid for claude/codex agent frontmatter; `clamp(minimal)=low`).
4. **`REQUIRE_IDS` and `--require`**: two effort rows need an id decision (`cli.py:738-742`).
5. **`write_order` with `None` values and owner `false`**: an owner-set `graphify.enabled = false` must appear as a `keep`/owner-choice entry; `_diff_kind` treats `op == "set"` with a different value as `change`, so the entry must be `op: "keep"` (`apply.py:120-126`).
6. **`pylint max-statements`** in `_build_parser` (at 50).
7. **`claude_md_path` form**: the detector returns `./AGENTS.md` (`claude_md_detect.py:23`), gsd-tools accepts any string and does not check the file exists (RAN); curated-config must check `os.path.isfile`.
8. **Closed key set / probing**: `plan-set` of a key the inventory did not probe only warns (`plan_edit.py:456-460`); a key in `valid_keys.rejected` is refused (`:447-452`). Add the new keys to `closed_key_set` so inventory probes them.

## Assumptions Log

| # | Claim | Section | Risk if wrong |
|---|-------|---------|---------------|
| A1 | No gsd-tools verb prints the allowed effort set | B4 | a verb could replace the mirrored constant |
| A2 | No host env var carries the worktree launch directory | A3 | a simpler source than `git-common-dir` might exist (not searched exhaustively) |
| A3 | `claude` is the only runtime that loads plugin skills | B9 | the plugin-skill gate would need a table |
| A4 | skill-judge's size dimension may flag the 461-line SKILL.md | B11 | extra trimming work before the judge loop |
| A5 | pylint statement count equals my `ast.stmt` count | B12 | the cap could trip at 49 or 51 (pylint not installed here) |

## Open Questions (RESOLVED)

All five were settled by the orchestrator in `44-SPEC.md` "Amendments (2026-11-28, after research)".

1. **Which profile does "the balanced profile" (R1) mean in the v2 flow, given `--profile adaptive` is hard-coded in SKILL.md:121,127?** RESOLVED (amendment 4): the default flow passes `--profile balanced`; `adaptive` stays reachable as a `plan:profile` edit.
2. **Role -> agent table (R3/R5):** RESOLVED (amendment 6): `roles.SKILL_ROLE_AGENTS`, one skill per role per agent, adds only; family wiring stays.
3. **Hook `--prepend-file` block and window (39-CONTEXT.md:288-289)** RESOLVED (amendment 10): not in this SPEC; reported to the owner, unplanned.
4. **Stale report form (D-07):** RESOLVED (amendment 3): `effort sync --dry-run` per directory, `changes[]` reported with paths.
5. **Effort-sync row ids:** RESOLVED (amendment 3): both rows keep the id `effort_sync`.

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| node | gsd-tools runs | yes | on PATH (probe scripts ran) | none needed |
| gsd-core (project-local) | all config writes | yes | 1.22.0 (`.claude/gsd-core`) | none |
| uv | `unit-uv` tests | yes (`/home/bazzite/.local/bin/uv`) | not queried | none |
| pylint | cap check | no (`No module named pylint`) | - | run under `uv` at plan time; counts above approximate |
| graphify binary | R4 fixtures | not probed | - | fixtures inject `which_fn` |

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | `unittest`, one subprocess per module through `tools/run_unittest_parallel.py` |
| Config | `Makefile` targets `test-unit`, `test-integration`, `e2e-test`, `arch-test` |
| Quick run | `python3 tools/run_unittest_parallel.py <module>` |
| Full suite | `make test` |

### Phase Requirements -> Test Map
| Req | Behavior | Module (existing -> new) | Command |
|-----|----------|---------------------------|---------|
| R1 | unplanned key survives; invalid effort refused naming the key; spy sees only `config-set`; no-jev note | `tests/test_curated_config_apply.py` (`_RecordingRun`, `TestWritePathDiscipline`) + new `tests/test_curated_config_effort.py` (validator, jev payload analog of `test_curated_config_changelog.py:375`) | `python3 tools/run_unittest_parallel.py test_curated_config_apply` |
| R2 | defaults entries, `claude_md_path` refusal, custom template reported, `use_worktrees` note | new `tests/test_curated_config_defaults.py` (plus `test_curated_config_recommend.py`) | `python3 tools/run_unittest_parallel.py test_curated_config_defaults` |
| R3 | role-keyed assignment, absent skill never assigned, unsorted in classify offer | `tests/test_curated_config_skills.py` | `... test_curated_config_skills` |
| R4 | graphify present/absent/owner `false` | new `tests/test_curated_config_defaults.py` (injected `which_fn`) | same |
| R5 | lens proposal, empty change on ai-kit's own wiring (synthetic fixture), plugin skill gate | `tests/test_curated_config_skills.py` + fixture under `tests/fixtures/` | same |
| R6 | two dirs listed and run after approval, stale report, host without frontmatter not offered, dir with spaces | `tests/test_curated_config_followups.py` | `... test_curated_config_followups` |
| R7 | recorded citation, fixture config unchanged (owner `plan_check=false` kept) | `tests/test_curated_config_apply.py` + doc text in `tests/test_curated_config_flow_text.py` | `... test_curated_config_flow_text` |
| R8 | new evals, judge bar | `tests/test_skill_evals_shape.py`, `tests/test_curated_config_flow_text.py`, `tests/test_cross_ai_docs_text.py`; `make check-dogfood` | `python3 tools/run_unittest_parallel.py test_skill_evals_shape` |

New `tests/test_*.py` modules join the `unit` group automatically (AGENTS.md); `tests/test_gate_scope.py` enforces the placement.

E2E suites that must stay green (all use checkout-local gsd-core): `tests/test_curated_config_e2e.py`, `tests/test_curated_config_apply_e2e.py`, `tests/test_cross_ai_runner_e2e.py` (mentions curated), run through `make e2e-test`; also `make arch-test` (`tests/test_arch.py`) and `tests/test_curated_config_golden.py`/`test_ai_kit_gsd_curated_config_matrix.py` if a golden plan changes (new default entries change golden plans: expect fixture refreshes).

### Wave 0 Gaps
- `tests/test_curated_config_effort.py` and `tests/test_curated_config_defaults.py` (new)
- a synthetic lens-wiring fixture under `tests/fixtures/` (no `.planning/` reads)
- extend `_RecordingRun` assertions (every argv is `config-set`/`config-new-project`/`agent-skills`)

## Security Domain

| ASVS | Applies | Control |
|------|---------|---------|
| V5 input validation | yes | validate effort values and `claude_md_path` before any write; `encode_value_strict` refuses re-typed strings |
| V4 access control | yes | no write under `~/.claude` or user-level config; scratch-HOME mtime test; effort sync only after approval token (`--approve --fingerprint`) |
| V6 cryptography | no | `block_fingerprint` is an integrity tag only |

Threats: argv injection into follow-ups (pass paths as single argv items; verified with a path containing a space `[RAN]`); jev data exposure (only redacted summaries, never config values or secrets: `changelog.summary` pattern, `shapes.redact`).

## Sources

Primary (read/run this session): `.claude/gsd-core/workflows/{plan-phase,plan-review-convergence,execute-phase,settings}.md`, `.claude/gsd-core/references/{planning-config,model-profiles,planner-graphify-auto-update}.md`, `.claude/gsd-core/bin/lib/{init,config,graphify,model-resolver,model-catalog,install-effort-resolver}.cjs`, `bin/shared/config-defaults.manifest.json`; `skills/ai-kit-gsd-curated-config/**`, `skills/ai-kit-spec-review/ai_kit_spec/{gsd_tools,skill_table}.py`, `references/skill-roles.json`, `tools/check_dogfood.py`, `tests/test_curated_config_apply.py`, `tests/test_skill_evals_shape.py`; scratch runs `tmp/p44-plan/research/{configset_probe,effort_probe,effort_sync_probe,defaults_probe}.sh`, `count_stmts.py` (scratch project and HOME under `tmp/p44-plan/research/`).

## Metadata

Confidence: Part A HIGH (read plus run); Part B code facts HIGH; pylint count and the A1-A5 assumptions MEDIUM/LOW as logged. Not run: the unit test suites and `pylint`. Research date 2026-11-28; valid while `.claude/gsd-core` stays at 1.22.0 and the cited files are unchanged.
