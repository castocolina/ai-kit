# Phase 44: curated-config writes the agreed settings - Pattern Map

**Mapped:** 2026-11-28
**Scope:** `skills/ai-kit-gsd-curated-config/ai_kit_gsd_curated_config/` (package dir below = `PKG`), `skills/ai-kit-spec-review/ai_kit_spec/`, `tests/`, `tools/run_unittest_parallel.py`, `tmp/judge-43/`, `tmp/run-2026-11-23/p43-11/`
**Analogs found:** 10 / 10 items (items 3, 4 and 6 are partial: noted per item)

All analog paths are git-tracked source (skills/, tests/, tools/). The `tmp/` driver files in item 10 are untracked scratch by design; phase 44 copies them, never runs the 43 originals.

## Cross-cutting conventions (apply to every item)

- **Write seam.** Only `PKG/apply.py` writes config, and only through `gsd_tools.config_set_strict(ConfigCall, key, value)` (`skills/ai-kit-spec-review/ai_kit_spec/gsd_tools.py:217-247`; argv `node <gsd-tools> query config-set <key> <encoded> --project-dir <dir>`). It is reached via `gsd_catalog.load_ai_kit_spec_module("gsd_tools")` (`PKG/gsd_catalog.py:28-42`), the only allowed cross-skill import path: never `import ai_kit_spec` directly.
- **Existing non-plan write path (research open question 2).** `PKG/cli.py:442-521` (`_cmd_apply_claude_md_path`, `_cmd_apply_workflow_defaults`) call the non-strict `gsd.config_set(tools, project_dir, key, value, run_fn=run_fn)` (`gsd_tools.py:263`, argv without `query`, `_coerce_value` not `encode_value_strict`). They still go through gsd-tools (no file write), but bypass the strict encoder, the preflight and the backup/rollback of `apply`. D-01's "convert in the first slice" targets these two handlers.
- **NamedTuple seams, pylint max-args=5.** Bundle extra parameters in a NamedTuple, not new positional args. Models: `apply.ApplyDeps(which_fn, run_fn, env_fn, now_fn)` (`apply.py:28-32`), `Inputs` (`:35-40`), `Target` (`:43-47`), `followups.FollowupCtx` (`followups.py:42-46`), `followups.FollowUp` (`:33-39`). `recommend.make_entry` shows the other trick: extras ride in `**extra` "to honor the repo-wide pylint max-args=5" (`recommend.py:84-98`).
- **Subcommand registration.** One `sub.add_parser(...)` per command inside a `_register_*_parser(s)` helper (`cli.py:957-1016`), helper called from `_register_read_parsers` (`:998-1002`) or `_build_parser` (`:1019-1104`) to keep the statement count down; handler `_cmd_<name>(args, which_fn, run_fn, env_fn)` registered in `_COMMAND_HANDLERS` (`:1131-1154`). Dispatch test: `tests/test_curated_config_apply.py` `TestApplyDispatch` (`:1426`).
- **Runner groups.** A new `tests/test_*.py` joins `unit` automatically; only modules needing real node/gsd-core go in `E2E_MODULES` (`tools/run_unittest_parallel.py:117`, `curated_config_e2e` and `curated_config_apply_e2e` already there), `tests/test_gate_scope.py` enforces. A new e2e module also needs an `E2E_RECORDED_SECS` entry (AGENTS.md Testing).
- **Plan entry shape** (all entries, `recommend.make_entry`, `recommend.py:84-98`): `{key, op ("set"|"unset"|"keep"), value, source, why, existing}` plus optional `effect`, `status` (`needs_choice`), `candidates`, `forced`. The schema is not declared in `plan_schema.py` (it only holds `PLAN_SCHEMA_VERSION = 4`, `canonical_json`, `inventory_digest`); validation lives in `plan_io.validate_plan`. New entry fields would need a schema-version decision.

## File Classification

| New/Modified piece | Role | Data flow | Closest analog | Match |
|---|---|---|---|---|
| seam spy for an apply (config-set-only allowed) | test | request-response | `tests/test_curated_config_apply.py:_RecordingRun` (`:1634-1667`) + `_config_set_keys` (`:1690`) | exact |
| write-path audit / "only config-set" AST rule | test | transform | `tests/test_curated_config_apply.py:_apply_write_path_findings` (`:2594`), `TestWritePathDiscipline` (`:2879`) | exact |
| effort/model value validation before write | service | request-response | `PKG/apply.py:preflight`/`_encode_entry` (`:237-276`) + `PKG/plan_io.py:_validate_effort` (`:1090`) + `PKG/cross_ai.py:EFFORT_LEVEL_RE`, `model_id_problem` | role-match |
| defaults function beside `workflow_defaults.py` | service | transform | `PKG/recommend.py:_preset_layer` (`:122-138`) + `make_entry` | role-match |
| "note, no write" row for `workflow.use_worktrees` | model | transform | plan `notes` item in `recommend.py:133-137` | exact |
| graphify entries in order, owner-set `false` kept | service | transform | `recommend.py` keep logic (`_keep_why`, `:203`) + `plan_edit.plan_unset` (`:129`) + `apply.write_order` (`:397`) | partial |
| graphify binary-on-PATH detection | utility | request-response | `skills/_shared/ai_kit_rules_common/tool_presence.py:17-37` | exact |
| skill assignment by role | service | transform | `PKG/skills.py:resolve`/`proposals` (`:304`, `:403`), `PKG/inventory.py:_skill_roles` (`:380`), `ai_kit_spec/skill_table.py:resolve_role` (`:149`) | role-match |
| unsorted skills to classify offer | service | request-response | `ai_kit_spec/skill_classify.py:unsorted_skills` (`:42`), `cli.py:_cmd_skill_sort` (`:1118`) | exact |
| lens proposal returning diff to current wiring | service | transform | `ai_kit_spec/lens_delivery.py:lens_set` (`:73-91`) + `apply.diff_entries` (`:129-146`) | partial |
| `followups.effort_sync_argv` one entry per directory | service | batch | `PKG/followups.py:effort_sync_argv` (`:112-134`), `_build_effort_row` (`:345`), `build_followups` (`:395`) | exact |
| stale-agent report re-reading `effort:` frontmatter | utility | file-I/O | `PKG/skill_scan.py:_parse_description` (`:74-104`), `ai_kit_spec/lens_delivery.py:_frontmatter_name` (`:101`) | partial |
| plan-checker key entry or citation | model | transform | `PKG/gsd_docs.py:key_source` (`:312-322`) + `PKG/cascade.py:86` | role-match |
| SKILL.md doc-contract tests | test | file-I/O | `tests/test_curated_config_flow_text.py`, `tests/test_curated_config_apply.py:TestSkillDocCommands` (`:2717`) | exact |
| evals | config | file-I/O | `skills/ai-kit-gsd-curated-config/evals/evals.json`, `tests/test_skill_evals_shape.py` | exact |
| orchestrator plans (judge loop, closing gate) | config | batch | `.planning/phases/43-.../43-09-PLAN.md`, `43-11-PLAN.md` | exact |

## Pattern Assignments

### 1. Seam spy recording every gsd-tools call (`tests/test_curated_config_apply.py`)

How `apply.py` receives its tools: `run_apply(inputs, deps, encode)` takes `ApplyDeps(which_fn, run_fn, env_fn, now_fn)`; `_target_for_core` builds `gsd_tools.GsdTools(node_bin, core.tools_path)` from `deps.which_fn` and `core`; `_config_call` builds `gsd.ConfigCall(target.tools, project_dir, deps.run_fn, target.env)`. So the single spy point is `run_fn`; no tools object is injected.

**Spy** (`tests/test_curated_config_apply.py:1634-1667`):
```python
class _RecordingRun:
    def __init__(self, base: FakeRun, *, fail_config_set=None, config_path=None):
        self._base = base
        self.argv_log: list[list[str]] = []
        self.env_log: list[dict] = []
    def __call__(self, cmd, **kw):
        row = [str(part) for part in cmd]
        self.argv_log.append(row)
        if len(row) >= 4 and row[0] == "node" and row[2] == "query" and row[3] == "config-set":
            ...  # mutates the scratch config file via _mutate_config_file
            return subprocess.CompletedProcess(cmd, 0, '{"updated": true}', "")
        if len(row) >= 3 and row[0] == "node" and row[2] == "config-new-project": ...
        if ... row[3] == "agent-skills": return ...'{"warnings": []}'
        return self._base(cmd, **kw)
```
**Allowed-verb assertion helper** to extend (`:1690-1695`): `_config_set_keys(log)` returns the keys of every `config-set` argv. Phase 44's spy = a `_RecordingRun` subclass that also records the set of verbs (`row[2:4]`) and fails the test on any verb outside `{config-set, config-new-project, agent-skills, config-path, ...probe}`; "no direct write" is the existing AST pin below.

**Base fake** `FakeRun` lives in `tests/test_curated_config_inventory.py:103` (imported by apply, followups, cascade, golden, skills tests). Followup variant to copy for effort tests: `tests/test_curated_config_followups.py:57-76` (`FollowupsRun(FakeRun)` answers `node ... effort ...` via `_effort_stdout`, records `argv_log`/`kw_log`).

**Test names to mirror:** `test_write_order_unset_before_set` (`:1767`), `test_skips_equal_live_and_absent_unset` (`:1805`), `test_failed_config_set_error_names_the_key` (`:1850`).

**No-direct-write rule** (`:2594-2649`, used at `:2880-2891`): AST visitor flags `open(..., "w"|"a"|"x")`, `os.replace/rename`, `shutil.copy*`, `cache_write_*`, `restore_backup` outside `_rollback`. It runs on `apply.py` only. Phase 44 extends the target list to every new module that writes (or asserts the new modules contain none), reusing `_apply_write_path_findings`; keep its non-vacuity twin `test_scan_flags_a_direct_write` (`:2893`).

### 2. Validation of effort and model values before a write

There is no allowed-set check for effort today: the repo treats effort as a token shape, never a set.

**Token shape** (`PKG/cross_ai.py:66-68`):
```python
# 37 D-07: an effort level is a token of this shape, never a member of a set; it is the
# runner's LEVEL_RE without anchors, pinned to the template by a test.
EFFORT_LEVEL_RE = re.compile(r"[a-z][a-z0-9_-]{0,15}")
```
**Refusal shape** (`PKG/plan_io.py:1090-1105`; value deliberately not echoed, key named):
```python
if not isinstance(level, str) or not cross_ai.EFFORT_LEVEL_RE.fullmatch(level):
    # The value is not echoed: a plan file may hold a pasted secret.
    return (f"artifacts[0].config.effort.{runner_id}: level must be a token matching "
            f"{cross_ai.EFFORT_LEVEL_RE.pattern}")
```
**Per-model effort source (host's allowed set):** candidates carry `reasoning_modes`; `roles.clamp_effort(target, modes)` (`PKG/roles.py:111`) and `recommend._catalog_pick_entry` (`recommend.py:221-235`) flag a value "unverified (not among the model's reasoning modes)" instead of refusing. A refuse-with-key check for `effort.*` / `model_profile_overrides.*` keys is therefore new; model it on the model-id and key checks:
- Model id: `cross_ai.model_id_problem(label, value)` (`cross_ai.py:40-43`): `f"{label}: model id {value!r} must match {MODEL_ID_RE.pattern}"`; wired as a force-immune `PlanEditError` in `plan_edit._special_keys` (`plan_edit.py:529-548`).
- Rejected key: `plan_edit._key_probe_refusal` (`:447-453`) and `apply.preflight` (`apply.py:251-276`): `f"key {key} was rejected by the host gsd-core {ver} isValidConfigKey"`.
- Catalog membership: `plan_edit._candidate_refusal` (`:477-494`): `f"{bad[0]!r} is not a candidate for {key} (candidates: {shown}); pass --force to pin it anyway"`.

**Where to put it (D-01):** one validator returning `list[str]` problems (key named), called inside `apply.preflight`'s per-entry loop beside `_encode_entry` (`apply.py:237-259`) so dry run and apply share the one validator path (`prepare`, `:917-940`, docstring "The one validator path for dry run and apply"). A problem makes `prepare` return `(target, None, problems[0])` and `run_apply` exit 2 before `_open_marker`, so nothing is written. Per-entry "rejected value writes nothing for it, names its key": preflight is all-or-nothing today (first problem refuses the whole apply); per-key skip would be new behavior, flag to planner/SPEC check.

**Value encoding guard to keep:** `gsd_tools.encode_value_strict` (`gsd_tools.py:176-205`) refuses strings that config-set would retype (`true`, `null`, numerics, `[`/`{` prefixes); the `response_language` literal and any string default must pass it.

### 3. Defaults function beside `workflow_defaults.py`

`PKG/workflow_defaults.py` is NOT an entry builder: it is the literal `WORKFLOW_DEFAULTS` dict plus `EXCLUDED_KEYS` (lines 19-60) consumed only by `cli._cmd_apply_workflow_defaults` (`cli.py:467-521`, direct per-key `config_set`). Its module docstring (`:1-17`) is the "owned elsewhere" rule: ui_phase/ui_review are written from `frontend_detect.detect_frontend_present`, never a bundle literal. New function = a pure `defaults_entries(...) -> list[dict]` in a sibling module or in this file, built with `recommend.make_entry`.

**Entry builder to reuse** (`PKG/recommend.py:84-98`) and its layer-style caller (`:122-131`):
```python
def make_entry(ctx: PlanCtx, key: str, value: Any, source: str, why: str, **extra) -> dict:
    entry = {"key": key, "op": extra.pop("op", "set"), "value": value,
             "source": source, "why": why, "existing": presets.get_dotted(ctx.existing, key)}
    entry.update(extra)
    return entry
...
        why = f"rigor {ctx.opts.rigor} preset (spec §5)"
        extra: dict = {}
        if key.startswith("dynamic_routing."):
            extra["effect"] = presets.DYNAMIC_ROUTING_EFFECT
        entries.append(make_entry(ctx, key, ctx.preset[key], "preset", why, **extra))
```
Source labels in use: `"preset"`, `"catalog-score"`. A defaults entry needs a new source label (e.g. `"default"`); check `plan_io.validate_plan` for an allowed-source list before choosing.

**Detectors to feed it (pure, injectable seams):**
- `frontend_detect.detect_frontend_present(project_dir, isfile_fn=os.path.isfile, read_fn=_read_text)` (`frontend_detect.py:78`) for `workflow.ui_phase`/`workflow.ui_review`.
- `claude_md_detect.detect_claude_md_path(project_dir, isfile_fn=os.path.isfile)` (`claude_md_detect.py:15`; candidates `("AGENTS.md", "CLAUDE.local.md", "AGENTS.local.md", "CLAUDE.md")`, `:12`): returns a path or nothing; D-02 "refused when the file is missing" = no entry when it returns nothing.
- `inv["project"].get("frontend", False)` already exists in the inventory (`recommend.py:132`), so the inventory-fed form avoids a second filesystem read.

**"Note, no write" today** (`recommend.py:132-138`): a plan-level `notes` list, not an entry:
```python
notes.append({
    "kind": "live_dom_uat",
    "key": "workflow.live_dom_uat",
    "text": "enable workflow.live_dom_uat via plan-set if a browser MCP is available",
})
```
Other note kinds: `skill_proposal` / `skill_proposal_more` (`skills.py:423-440`). `_preset_layer` returns `(entries, notes)`. Use this shape for `workflow.use_worktrees` (D-03: `kind` e.g. `"worktrees_note"`, `key`, `text` quoting the two installed-doc cases). Notes are not applied (`apply.write_keys` only counts `entries` with op set/unset, `apply.py:77-83`), so no write path is touched; `op: "keep"` entries (`apply._planned_to` returns `entry["existing"]`, `_diff_kind` -> `"keep"`) are the other no-write representation but show a value row.

**Custom branch template report (D-02):** report-only, same `notes` list. Key is `git.phase_branch_template`.

### 4. Graphify entries in order, owner-set `false` kept

**Write order** is handled by `apply.write_order(key, op)` (`apply.py:397-398`: `(key.split(".")[0], 0 if op == "unset" else 1, key)`) and the sort at `_prepare_writes` (`:837`): same-prefix keys sort alphabetically, so `graphify.auto_update` would write BEFORE `graphify.enabled`. D-05 "written in order (enabled, then auto_update)" needs a sort-key tweak in `write_order` (and `test_write_order_unset_before_set`, `test_curated_config_apply.py:1767`, as the pattern to extend), not just plan order.

**Keep the owner's value:** nearest logic is the keep/unset machinery: `recommend._keep_why(existing, why)` (`recommend.py:203-208`, returns `("keep", why)` when nothing exists, else `("unset", why + "; removes the existing override")`), `make_entry(... op="keep")`, `apply._planned_to` (`op == "keep"` -> `entry["existing"]`), and the user-edit path `plan_edit.plan_unset` (`plan_edit.py:129`, `UNSET_WHY = "kept at the current config value by the user (plan-unset)"`, `:20`). `USER_WHY = "set by the user (plan-set)"` (`:19`) is the label for an owner decision. An owner-set `false` = existing value present and false: emit `op: "keep"` with `why` naming "owner choice" (the entry's `existing` is already filled by `make_entry`).

**Plan-edit allow-list:** `plan_edit.py:34` lists `"graphify.graph_path"` in a key tuple; check whether `graphify.enabled`/`auto_update` need adding to the same tuple and to `presets` managed prefixes (`presets.py:141-150`, `is_managed`), otherwise `reconcile_writes` ignores them and `plan-set` refuses unknown keys via the valid-keys probe (`plan_edit._key_probe_refusal`).

**Tool-on-PATH helper that already exists** (`skills/_shared/ai_kit_rules_common/tool_presence.py:17-37`):
```python
def check_tool_presence(...):
    ...
    "graphify": (
        shutil.which("graphify", path=search_path) is not None
        or os.path.isdir(os.path.join(root, "graphify-out"))
```
Note it also counts a `graphify-out/` dir as present; D-05 says "the `graphify` binary is installed", so use the `shutil.which` half. curated-config's own seam for this is `which_fn` (`ApplyDeps.which_fn`, `cli.main(which_fn=shutil.which)`, `cli.py:1159`; `gsd_catalog.resolve_node_binary(which_fn)` `:90-93` is the model): take `which_fn("graphify")` at plan time and record the result in the plan/inventory (D-05 "fixed at plan time"); never call `shutil.which` inside `apply`. `skills/_shared` is shared across skills: check how other skills import it before reaching in (curated-config currently does not).

**Effect text with installed-doc label:** see item 8 (`gsd_docs.key_source`).

### 5. Skill assignment by role, unsorted to the classify offer

**Role-keyed table** `skills/ai-kit-spec-review/references/skill-roles.json`: `{"schema": 1, "roles": ["review_lens","edit_lens","ui_lens","code_index","decision_helper","host_control","skill_judge","unsorted"], "rows": [{"name","kind","role","source", optional "built_in","launch"}]}` (lines 1-18).

**Host's skills with roles already resolved:** the inventory calls the sibling's `skill_table.scan(env, project_dir)` and stores it as `inv["skill_roles"]` (`PKG/inventory.py:380-388`, `:464`):
```python
table = gsd_catalog.load_ai_kit_spec_module("skill_table")
parts["skill_table"] = table
...
parts["skill_roles"] = table.scan(env, project_dir)
```
Rows are `{name, role, role_source ("user-stated"|"seed"|"none"), path, root_kind, addressable}` (`skill_table.root_rows`, `skill_table.py:195-220`); `resolve_role` (`:149-164`) returns `("unsorted","none")` when neither user table nor seed knows the name.

**Role -> GSD agent:** existing `PKG/skills.py` is family-based (`validate_affinity` `:67`, `resolve` `:304`, `_wire_agent` `:269`, `wired_skills` `:333`, `trusted_roots` `:346`); `PKG/roles.py` is MODEL-role logic (tiers, `clamp_effort`, `best_pick`), not skill roles: D-04's "existing `roles.py`" mapping is about GSD agent roles (`roles.TIER_PURPOSE`, `roles.TIER_EFFORT_BAND`), so the role-to-agent table for skills is new; model it on the affinity doc shape `skills.validate_affinity` checks.

**Wiring output** is the `agent_skills.<agent>` entry (`apply._wired_agents` `:453`, `_planned_to` translating names to refs via `skills.locate`/`skills.reference_for` `:136-167`; `plan_edit._check_agent_skills` `:574`). Value is the agent's whole list.

**Unsorted -> classify offer:**
- `skill_classify.unsorted_skills(result)` (`skill_classify.py:42`), `not_addressable` (`:58`), `classify` (`:112`), `cmd_classify_skills` (`:134`), `confirm_role` (`:151`).
- The curated-config CLI delegates without importing the sibling at registration time (`cli.py:1107-1128`):
```python
def _register_skill_sort_parsers(sub) -> None:
    """Register the review package's flags without loading it, so another command never
    depends on that sibling; the handler loads it and checks the role (SPEC R2, D-09)."""
    sub.add_parser("classify-skills").add_argument("--cwd", default=None)
...
module = gsd_catalog.load_ai_kit_spec_module("skill_classify")
if module is None:
    print(f"ai-kit-gsd-curated-config: {gsd_catalog.SIBLING_MISSING}", file=sys.stderr); return 2
```
So phase 44 only lists unsorted names (note kind like `skill_proposal`) and points at `classify-skills`; no new classifier.

**Tests:** `tests/test_curated_config_skills.py` (uses `FakeRun`, `make_gsd_install`, `review_lens` fixtures), `tests/test_skill_table.py`, `tests/test_config_role_write.py`.

### 6. Lens proposal function returning the difference to current wiring

No existing "diff of two configs" function returns a structured set difference; closest pieces:
- **Selection** `lens_delivery.lens_set(table_host, files, role="review_lens", native_host=None)` (`ai_kit_spec/lens_delivery.py:73-91`): picks table rows by role (adds `ui_lens` when `files` have UI extensions), plus built-in seed rows with `label: "unverified"`; `files` is the frontend signal (map `frontend_detect` to it). Tests: `tests/test_lens_delivery.py`, `tests/test_skill_table.py`.
- **Diff-of-config shape** `apply.diff_entries(plan, live, inv)` (`apply.py:129-146`) with `_diff_kind(op, live, planned)` (`:120-126`) giving `keep|add|change|remove`, rows `{key, kind, from, to}` sorted by key; tests `TestDiffKinds` (`test_curated_config_apply.py:1224-1344`, `test_diff_entries_all_kinds`, `test_nested_live_lookup`) and determinism `TestDryRunDeterminism` (`:1389`).
- **Current wiring** is read from the same config and inventory: `presets.get_dotted(live, key)` / `plan_io.same_value`.
Compose: lens function = `lens_set(...)` names/roles vs the project's current `agent_skills.*` values (translated through `skills.reference_for`) -> list of `{agent|role, kind: add|remove|keep, ...}` using `_diff_kind`. "On ai-kit itself the difference is empty" = golden test over a fixture copy of ai-kit's wiring, in the style of `tests/test_curated_config_golden.py`.

The runtime's loading ability: `skill_table.HOST_SKILL_ROOTS` (`skill_table.py:173-181`) lists host roots; the comment there says "codex and copilot loading these folders is unverified": carry that label into the proposal (AGENTS.md: no more certainty than sourced).

### 7. `followups.effort_sync_argv` per directory + stale-agent report

**Today** (`PKG/followups.py:112-134`) one argv, one config dir derived from the project:
```python
def effort_sync_argv(node, tools, host_name, project_dir, *, apply: bool) -> list[str]:
    flag = "--apply" if apply else "--dry-run"
    host_dir = HOST_DIRS[host_name]          # {"claude": ".claude", "codex": ".codex", "opencode": ".opencode"}
    return [node, tools, "effort", "sync", flag, "--runtime", host_name,
            "--config-dir", os.path.join(project_dir, host_dir), "--project-dir", project_dir]
```
Callers to change together: `_effort_detail` (`:327-342`, dry-run count via `effort_dry_run_count` `:137-160`), `_build_effort_row` (`:345-364`, builds one `FollowUp("effort_sync", argv, ctx.project_dir, _EFFORT_PURPOSE, "", detail)`), `_resolve_effort_argv` (`:462-483`, re-resolves the `<local-gsd-tools>` placeholder at run time), `run_followups` (`:486-`, `row.id != "effort_sync"` check at `:467`), `build_followups` (`:395-425`, `required = [followup_dict(row) for row in (installer, effort) if ...]`). One-entry-per-directory means `effort` becomes a list; keep one block approval: `block_fingerprint(required)` (`:367-370`) hashes `(id, argv, cwd)` per row, and `_approve_with` (`:373-392`) emits `--require installer,effort_sync` via `REQUIRE_IDS = ("installer", "effort_sync")` (`:24`): two rows with the same id must still fit `ordered = [i for i in REQUIRE_IDS if i in ids]` (one id covers both; that already works because `ids` is a set) and `run_followups` must run both. Same directory -> one entry (dedupe on `(argv)`).

**Blocking rules reused:** `_effort_blocked` (`:305-324`: unsupported host, workstream config, no local gsd-core), `EFFORT_SYNC_HOSTS = ("claude","codex","opencode")` (`:19`), `followup_ids` (`:84-93`: any written `effort.*` key adds `effort_sync`).

**Pattern for notes** (`:205-226`): small `_..._note(...)` string builders appended to `notes`; the unverified config-dir note `_config_dir_note()` (`:225`): "effort sync --config-dir value is inferred from the host layout (unverified)" — keep for the worktree directory; the worktree launch directory discovery is the researcher's open question 3 and has no analog yet (nearest: `inventory`'s project/worktree facts in `PKG/project_facts.py`; check it first).

**Tests:** `tests/test_curated_config_followups.py` (`FollowupsRun` `:57-76`, `_run_followups_cli` `:79-90` showing the `cli.main(argv, which_fn=..., env_fn=..., run_fn=fake)` seam; `_setup_opencode_global` `:93`), plus `test_apply` for `effort_sync` in `report["followups"]`.

**Stale-agent report (frontmatter re-read):** no YAML dependency in the runtime (stdlib-only rule; `PyYAML` only in `UNIT_UV_MODULES`, `tools/run_unittest_parallel.py:96-100`). The repo's hand-rolled frontmatter readers:
- `PKG/skill_scan.py:_parse_description` (`:74-104`): split on `---` fences, scan lines for `description:`, stop at the closing fence. Model for an `effort:` reader:
```python
lines = text.splitlines()
if not lines or lines[0].strip() != "---": return ""
end = None
for idx in range(1, len(lines)):
    if lines[idx].strip() == "---":
        end = idx; break
```
- `skills/ai-kit-spec-review/ai_kit_spec/lens_delivery.py:_frontmatter_name` (`:101`) and `skill_table._parse_description` (`:296`).
Agent files live under the `HOST_DIRS` config dir (`.claude/agents/gsd-*.md`); the comparison target is the config's `effort.*` (`presets.py:36-79` `effort.routing_tier_defaults.*`, `effort.agent_overrides.<agent>`; `critical_agents._effort_override_key`). Report row = `{path, agent, frontmatter_effort, config_effort}`; run after the sync and read-only.

### 8. Plan-checker key entry or recorded citation (no write)

**Key already in the preset layer:** `workflow.plan_check: True` in all three rigors (`PKG/presets.py:43, 62, 81`) and in `WORKFLOW_DEFAULTS["plan_check"]` (`workflow_defaults.py:21`). `plan_checker_enabled` is the init-JSON name in the installed workflow (`.claude/gsd-core/workflows/plan-phase.md:108`, `:975` "If `--skip-verify` or `plan_checker_enabled` is false ... skip to step 13. Otherwise: step 10"; `:1041` passes `{reviews_path}` to the checker "if --reviews"). The re-run question (D-08) is the researcher's; these are only the call sites to cite.

**Entry whose source label names an installed doc:** `PKG/gsd_docs.py:key_source` (`:312-322`) returns one of `SOURCE_CACHED`, `SOURCE_INSTALLED` ("installed copy, not the tagged docs"), `SOURCE_UNVERIFIED`; it checks a key's backticked name in `docs/CONFIGURATION.md` (cache) or the installed copy. `cascade.py:86` builds `{"key": key, "source": gsd_docs.key_source(project_dir, version, core.get("path"), key)}` rows (the closest "entry with a doc-named source"). This labels a key at file level, not file-and-line; D-05/D-08 want a line citation, so add an optional line number lookup beside `key_source` (same `_installed_text` read) rather than a new source mechanism. A pure citation with no write = a plan `notes` item (item 3) or an `op: "keep"` entry with `why` carrying the citation.

**Dated SPEC amendment precedent:** AGENTS.md Workflow section requires amending `44-SPEC.md` (and REQUIREMENTS/ROADMAP when contradicted) formally with a dated section; follow how earlier phases appended "amended" notes (look in `.planning/phases/43-.../43-SPEC.md` "Amendments" if present).

### 9. SKILL.md doc-contract tests, evals shape, eval harness

**Doc-contract tests** (`tests/test_curated_config_flow_text.py`): helpers `read` (`:40`), `between(text, start, end)` (`:44`), `flat` (`:48`), `step2_bullets` (`:52`), `cascade_problems` (`:64`), `code_reasons` (`:76`, scans source for printed reason strings so the doc must name every one), `unguarded_update_lines` (`:97`); classes `TestDocsStep` (`:102`) and `TestCascadeStep` (`:233`), each with a non-vacuity twin (`test_the_update_line_check_catches_an_unguarded_line` `:155`, `test_cascade_check_catches_a_swap_a_gap_and_a_returned_question` `:242`, `test_code_reasons_finds_a_new_reason` `:339`). Phase 44's text checks for the new steps (defaults, graphify, skills/lenses, effort-sync block, stale report) copy the `between` + `flat` + assertIn pattern and add a non-vacuity test per check (AGENTS.md: "don't add a structural rule without a non-vacuity counterpart").
Also `tests/test_curated_config_apply.py` `TestSkillDocCommands` (`:2717-2877`: `test_documented_commands_parse` `:2718` runs every fenced `bash` command through the real argparse via `_bash_fenced_lines` `:2689` and `_argv_after_script` `:2705`; `test_v2_steps_in_order` `:2753`; `test_required_statements` `:2772`; `test_family_list_matches_managed_prefixes` `:2870`) and `_V2_SUBCOMMANDS` (`:2652`): a new subcommand documented in SKILL.md must parse here, and `_V2_SUBCOMMANDS` gains it if it is a v2 step.

**Evals** (`skills/ai-kit-gsd-curated-config/evals/evals.json`): object `{"skill_name", "evals": [{"id", "prompt", "expected_output", "files": [], "assertions": [str,...]}]}`; ids like `casual-configure-gsd-fast`, `casual-just-apply-it`, `precise-claude-rigorous-cross-ai`. Shape rules enforced by `tests/test_skill_evals_shape.py`: `evals_problems(data, skill_dir)` (`:27`), `files_problems` (`:77`), `trigger_problems` (`:97`, trigger count range), `machine_path_problems` (`:120`), non-vacuity `TestEvalsShapeNonVacuity` (`:168`: duplicate id, missing edge case, trigger count out of range). No machine paths, no real model names in evals (43-11 hardcoding rule).

**Eval harness** `tests/gsd_curated_eval.py` (5k lines, grep-first): `Check(...)`/`Verdict` (`:1055-1064`), `grade(scenario, run_dir, cell)` (`:2053`), `check_names(scenario)` (`:1158`), per-scenario `_Ctx` verdict functions (`_dry_run_verdict` `:1815`, `_approval_verdict` `:1827`, `_full_diff_shown` `:1832`, `_no_force` `:1916`, `_asks_not_invents` `:1862`), `build_fixture(scenario, run_dir)` (`:3320`, `_build_b/_c/_d/_e`), `run_cell` (`:3799`), `run_smoke` (`:4866`), `skill_digest` (`:454`, digest of the skill's tracked files: any SKILL.md/reference/evals change goes stale against the judged digest). Tests: `tests/test_gsd_curated_eval.py`. New scenario = a `build_fixture` builder + a `check_names` entry + verdict functions, plus a `test_gsd_curated_eval.py` case. Run-time evals (real executors) are in the orchestrator plan (item 10), not in unit tests.

### 10. Orchestrator plans: files to copy to `tmp/judge-44/` and `tmp/run-2026-11-23/p44-NN/`

Never run a 43 or 42 script itself (43-09 line 43 states it for loop 42; same rule). Copy, then rewrite tags (`43`->`44`, `gate43`/`gate-43`/`p43-11` -> `gate44`/`gate-44`/`p44-NN`). `tmp/judge-43/` currently holds (selected): `judged.py, ping_round.py, launch_gate.py, closing.sh, lanes.py, stage.py, finish_round.sh, next_round.sh, gates.sh, publish.py, show_findings.py, verdict_facts.py, regression.py, report.sh, ledger.md, judges.json, assign.json, skills.txt, skills.r1.txt, ping/, lanes/, records/, probe/`, many one-offs (`fix_tests.sh, park_fix_r2.py, relaunch_one.py, reprobe_*.sh, three_once.py, legacy_retry_check.py`).

**43-09 (judge loop; `.planning/phases/43-.../43-09-PLAN.md`)** references (lines 30-53, from its `rg`; the file is 32 KB, read it in full when copying): `tmp/judge-43/judged.py` (computes the changed-SKILL.md set from git, diff base = parent of the commit that added 43-01-PLAN.md), `ping_round.py <N>` on `ping/referees-r<N>.json` keyed `judge-referee-one` and `judge-referee-three`, `launch_gate.py <N>` (reads per-key ping lines, never the exit code), `lanes.py` (`prompt --probe`, `pool`, `count`, `prompt`, `ingest` on `tmp/judge-43/records`), `closing.sh` (the verdict: `python3 tools/judge_loop.py check .planning/judge --gate`); the loop itself is `tools/judge_loop.py` (`prior_worst` / `bar_with_base`). Steps: judged set -> ping -> probe -> launch round -> ingest -> gate -> (<=3 findings fix, no re-review; else next round, max 3) -> closing verdict.

**43-11 (closing gate; `43-11-PLAN.md`, scripts under `tmp/run-2026-11-23/p43-11/`)**, per step (lines 92-217 of the plan):
- Task 1 (layout/scope): `candidate.txt`, `layout_check.py`, `scope_check.py`, `task1.py`, `layout.txt` (from `p42-12/`; `layout_check.py` keeps `check/evidence/answer/sub_choices/option_sets`, `write_tripwire`, `baseline_env`, rewrites `USED` subcommand flags and `LINKED`; `scope_check.py` `FIRST`/`PREFIXES`).
- Task 2 (suites): `audit.marker`, `real_config_audit.py` (+ `real-config-before.json`), `audit_gate.py` (host-session allow-list), `run_suite.py` (tags and 70%/75% disk limits), `make_test.sh` (`AI_KIT_REFUSE_REAL_HOME=1`, `AI_KIT_TEST_REPORT_DIR=reports-<SHA>`, `make test`), `dogfood.sh` (`make check-dogfood`), `final_ps.sh`, `evidence.py` (`STRICT` list = new phase-44 curated-config test modules, `RECORDED_SKIPS` for `tests.test_curated_config_e2e` and `tests.test_ai_kit_gsd_curated_config_matrix`), `dryrun.py` (installer dry run), plus `tmp/run-2026-11-23/orch-guard.py` and `tmp/run-2026-11-23/audit_real_config.py` and `tmp/run-2026-11-23/ledger.md` (shared, not copied).
- Step 1 digests: `digests.sh` (judged-digest check vs `tmp/judge-4x/skills.r1.txt`, `verdicts/4x/`).
- Step 2 live: `live_links.py` (`CREATE`/`READ_ONLY` tuples), `live_recheck.py` (written new per phase: shim path from the installed link's realpath, scratch `live-project/`, runs a phase-specific subcommand offline).
- Step 4 evals: copy `tmp/evals-42/harness/` -> `tmp/evals-44/harness/` (`build_worlds.py` adapted, `SHIM_WRAPPER`, `isolation_check.py`, `grader_isolation.py`), one world per eval case, pass rule every assertion PASS; evidence in `tmp/evals-44/RESULTS.md` and the verification file's Evals section.
- Present on disk at mapping time: `tmp/run-2026-11-23/p43-11/` also has `archive_run.py, codex_mtimes.py, engine.sh, range_checks.sh, run-88185c0/, shiporder.txt, wait_guard.sh, wait_short.sh, task1.py, evidence.txt, audit.txt` (run products or helper one-offs; copy only what a 44 step names).

## Shared Patterns

### Config-set error handling
**Source:** `PKG/apply.py:742-753` (`_apply_config_writes`)
```python
for key, value in ctx.writes:
    ok, output = ctx.gsd_mod.config_set_strict(ctx.call, key, value)
    if ok:
        op = "unset" if value is None else "set"
        ctx.report["writes"].append({"key": key, "op": op})
        continue
    ctx.report["failed_key"] = key
    ctx.report["error"] = f"config-set {key} failed: {output or 'no output'}"
    ctx.report["restore_error"] = _rollback(ctx.progress, ctx.config_path)
    return False
```
**Apply to:** every new write; new keys ride the same `writes` list (marker, backup, rollback come free).

### Refusal wording
Key named first, value not echoed when it may be secret (`plan_io.py:1100-1104`); `f"{key}: {detail}"` form in `gsd_tools._encode_refusal` (`gsd_tools.py:172-173`); CLI prefix `ai-kit-gsd-curated-config: ` on stderr (`cli.py:459`, `apply.py:232`).

### Rollback-safe post-commit work
Anything after the commit point (stale report, follow-up listing) warns, never raises: `apply._attach_followups` wrapped in `except Exception ... # pylint: disable=broad-exception-caught  # post-commit: warn only` (`apply.py:895-898`). The stale-agent report belongs there or in `followups.run_followups`, not before the commit.

### Fixture isolation for tests
Scratch HOME, `AI_KIT_REFUSE_REAL_HOME=1`, `tests/test_curated_config_apply.py:_scratch_env` (`:463`), `scratch_inventory` (`:472`), `_setup_scratch_project` (`:572`), `_tables_fake` (`:608`), `_decided_plan` (`:618`); never the real config (AGENTS.md).

## No Analog Found

| Piece | Role | Data flow | Reason |
|---|---|---|---|
| Per-key refuse of an effort value against the host's allowed set | service | request-response | Repo only has the token-shape regex (`EFFORT_LEVEL_RE`) and a soft "unverified" flag; no set membership check exists |
| Worktree launch-directory discovery for the second effort-sync entry | utility | file-I/O | Researcher's open question 3; `project_facts.py` is the only nearby fact reader (unread for this map) |
| `write_order` placing `graphify.enabled` before `graphify.auto_update` | utility | transform | Current rule sorts alphabetically within a prefix (`apply.py:397`); needs an explicit ordering table |
| File-and-line citation of an installed doc for a key | utility | file-I/O | `gsd_docs.key_source` gives file-level source only |
| Plan entry with "note, no write" semantics inside `entries` | model | transform | Only plan-level `notes` exist; an `entries` row with no write is `op: "keep"` |
| Allowed `source` label list for new defaults entries | model | transform | `plan_io.validate_plan` was not read; check before choosing a label |

## Metadata

**Analog search scope:** `skills/ai-kit-gsd-curated-config/`, `skills/ai-kit-spec-review/ai_kit_spec/`, `skills/_shared/`, `tests/test_curated_config_*.py`, `tests/gsd_curated_eval.py`, `tools/run_unittest_parallel.py`, `tmp/judge-43/`, `tmp/run-2026-11-23/p43-11/`, installed `.claude/gsd-core/workflows/plan-phase.md` (read-only)
**Method:** `rg` plus targeted reads (codebase-memory-mcp not queried: the checkout files were located by path from the brief); not read in full: `plan_io.py` (validate_plan), `project_facts.py`, `presets.py` beyond key lists, `43-09-PLAN.md` beyond its `tmp/` references
**Pattern extraction date:** 2026-11-28
