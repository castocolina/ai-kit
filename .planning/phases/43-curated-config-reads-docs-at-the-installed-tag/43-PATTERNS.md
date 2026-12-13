# Phase 43: curated-config reads docs at the installed tag - Pattern Map

**Mapped:** 2026-11-27
**Analogs found:** 10 / 10 (item 9 is a role-match only)

All paths are repo-relative and git-tracked. CLI dir: `skills/ai-kit-gsd-curated-config/ai_kit_gsd_curated_config/` (called `CC/` below).

## File Classification

| New or changed file | Role | Data flow | Closest analog | Match |
|---|---|---|---|---|
| `CC/gsd_docs.py` (fetch + cache + version check) | service | request-response + file-I/O | `skills/ai-kit-spec-review/ai_kit_spec/model_sources.py`, `ai_kit_spec/cache.py:cache_write_bytes` | role-match |
| version validator (in `gsd_docs.py`) | utility | transform | `skills/ai-kit-commit-fold/scripts/flow_stack.py:45` `_HOTFIX_NAME` | role-match |
| `CC/changelog_labels.py` (labeler) | service | batch, jev call | `skills/ai-kit-spec-review/ai_kit_spec/skill_classify.py:classify` + `jev_names.py` | exact |
| `CC/followups.py` update offer | service | request-response | `followups.py:_maybe_installer`, `build_followups` | exact |
| `CC/plan_edit.py` header pseudo-keys | service | transform | `plan_edit.py:_is_script_pseudo_key`, `_plan_set_script` | exact |
| `CC/presets.py` MVP-to-rigor table | config | transform | `presets.py:PHASE_SHIFTS`, `PRICE_PERCENTILE` | exact |
| `CC/cli.py` new subcommands | route | request-response | `cli.py:_register_ensure_runner_parser`, `_cmd_detect_frontend` | exact |
| SKILL.md Step 2 doc tests | test | n/a | `tests/test_cross_ai_skill_text.py:CuratedConfigPins` | exact |
| evals | test | n/a | `skills/ai-kit-gsd-curated-config/evals/evals.json`, `tests/test_skill_evals_shape.py` | exact |
| v1 run script under the phase folder | script | batch | `.planning/phases/29-.../judge/compare.py`, `prepare.sh` (shape only) | partial |
| guard test (v1 decision record vs subcommands) | test | transform | `tests/test_curated_config_skills.py:1764` `_build_parser()` use | role-match |

## Pattern Assignments

### 1. HTTP fetch + atomic cache: `CC/gsd_docs.py`

**Analog A (fetch with injectable seam):** `skills/ai-kit-spec-review/ai_kit_spec/model_sources.py:9-38`
```python
_TIMEOUT_SECONDS = 15
_USER_AGENT = "ai-kit-spec-config (+https://models.dev)"   # urllib's default UA gets 403 from some hosts

def _http_get_json(url: str, headers: dict) -> dict:
    merged_headers = {"User-Agent": _USER_AGENT, **headers}
    req = urllib.request.Request(url, headers=merged_headers)
    with urllib.request.urlopen(req, timeout=_TIMEOUT_SECONDS) as resp:
        return json.loads(resp.read().decode("utf-8"))

def fetch_models_dev(fetch_fn=None) -> tuple:
    fetch_fn = fetch_fn or _http_get_json
    try:
        return fetch_fn(MODELS_DEV_URL, {}), True
    except (urllib.error.URLError, TimeoutError, ValueError, OSError):
        return {}, False
```
Convention: `(data, ok)` never raises; real network only behind `fetch_fn`. New code adds a size cap (`resp.read(CAP + 1)`, refuse when longer) and a text decode; set a `User-Agent`. Report a missing tag (`urllib.error.HTTPError` 404) distinctly from an unreachable host (never guess).

**Analog B (atomic write):** `skills/ai-kit-spec-review/ai_kit_spec/cache.py:27-46` `cache_write_bytes(path, data, mode=None)` does mkstemp in the target dir, fsync, `os.replace`, cleanup on `BaseException`. curated-config already reaches this package through `gsd_catalog.load_ai_kit_spec_module` (and `plan_io.py` writes via the shared `ai_kit_spec.cache`); reuse that route rather than writing a third copy. `config_backup.py:59` (`tempfile.mkstemp(dir=parent, prefix=".bak-tmp-")`) is the in-package precedent if a local write is needed. Path-check the target with `os.path.realpath` under `<project>/.aikit/gsd-docs/` after the version check.

**Fake-fetcher tests:** `tests/test_ai_kit_spec.py:7057-7084` (`fetch_models_dev(fetch_fn=fake_fetch)`, a `failing_fetch`, a `should_not_be_called`), and `tests/test_catalog_fetch.py:89-128` (`setUp` with `tempfile.mkdtemp(prefix=...)` plus `addCleanup(rmtree)`, calls list on the fake). Copy: a calls list, a failing fetcher, a not-called fetcher, a temp project dir.

### 2. Version validator

**Analog:** `skills/ai-kit-commit-fold/scripts/flow_stack.py:45,662`
```python
_HOTFIX_NAME = re.compile(r"[A-Za-z0-9._-]{1,64}")
...
if not _HOTFIX_NAME.fullmatch(name):
```
Also `fold_engine.py:24` `_UNIT` and `fold.py:50` `_PHASE` (`fullmatch`, no `$`). No existing regex accepts `+` (build suffix); write a semver-shaped `fullmatch` pattern (digits `.` digits `.` digits, optional `-prerelease`, optional `+build`) so `/`, `\`, NUL and `..` cannot match by construction. Test: parametrized accept and refuse list with a subTest per value (style of `CuratedConfigPins` subtests). Pylint: keep the function to one return path per case (max-returns=6).

### 3. Changelog labeler with jev and keyword default

**Analog:** `skills/ai-kit-spec-review/ai_kit_spec/skill_classify.py:95-131`
```python
return {"id": f"s{index}", "type": "choice", "instructions": ROLE_QUESTION,
        "context": context,
        "criteria": {**{role: ROLE_HINTS[role] for role in PROPOSABLE}, NONE_KEY: "none ..."}}
...
def _proposals(items, pending, answers):
    for item, (name, _, _) in zip(items, pending, strict=True):
        choice, top, reason = answers.get(item["id"], (None, None, "no answer"))
        if reason == "" and choice in PROPOSABLE and isinstance(top, (int, float)):
...
entry = jev_names.find_jev(env, own_root)
if entry is None:
    out["jev"] = "absent"; return out
answers = jev_names.ask_items(entry, items, env, functools.partial(run, cwd=cwd), strict=True)
out["jev"] = "asked"
```
Item builders in `jev_names.py:80-103` (`name_item`, `class_item`): id prefix + index, `type: "choice"`, `context[:CONTEXT_CHARS]` (600), `criteria` dict. `ask_items` (`jev_names.py:140-175`) returns `{id: (choice, top, reason)}`; reason `""` means usable, anything else (`low`, `no answer`, `old`, `failed`, `timeout`) means use the default. Copy the exact "reason == '' and choice in criteria and isinstance(top, (int, float))" accept test, one item per changelog entry with only the entry summary in `context`, high/medium/low as the criteria, and a result `decided_by: "jev" | "default"` per entry plus a run-level value.
**Module loading:** curated-config reaches `ai_kit_spec` modules only through `gsd_catalog.load_ai_kit_spec_module("jev_names")` (see `cli.py:_cmd_skill_sort`); `tests/test_arch.py:1593-1667` pins which curated modules may import `ai-kit-spec-review`. A new labeler module that imports `jev_names` needs an entry there (or must take the module through the loader, like `cli.py`). Plan this explicitly.
**Payload-recording test analog:** `tests/test_curated_config_skills.py:1727-1747` (`_fake_jev({...}, calls)` plus `mock.patch("ai_kit_spec.jev_names.find_jev", return_value=entry)`, assert `len(calls)`); stronger: `tests/test_catalog_jev_names.py:151-154` (collect `payloads`, assert each `<= jev_names.BATCH_CHARS`). Add: assert payload contains the summaries only. No-jev test: `mock.patch.object(jev_names, "find_jev", return_value=None)` as in `tests/test_executor_pick.py:103`.

### 4. Update offer in `followups.py`

**Analog:** `CC/followups.py:49-59, 276-300, 393-423`
```python
def installer_argv(version: str, host_name: str) -> list[str]:
    return ["npx", "-y", f"--registry={NPM_REGISTRY}", f"--@opengsd:registry={NPM_REGISTRY}",
            f"{PACKAGE}@{version}", f"--{host_name}", "--local"]
...
return FollowUp("installer", installer_argv(version, host_name), ctx.project_dir,
                _INSTALLER_PURPOSE, _INSTALLER_ALT, f"pinned to gsd-core {version} from inventory")
...
required = [_followup_dict(row) for row in (installer, effort) if row is not None]
return {"required": required, "recommended": ..., "notes": notes,
        "disclosures": _disclosures() if has_installer else [], "approve_with": _approve_with(ctx, required)}
```
Conventions: reuse `installer_argv` (pinned `<package>@<exact version>`, never a dist-tag); a `FollowUp` NamedTuple row (`id, argv, cwd, purpose, alternative, detail`); `block_fingerprint` binds an approval to (id, argv, cwd); `REQUIRE_IDS` ordering decides which ids are approvable. A new offer id means touching `REQUIRE_IDS`, `followup_ids`, `_approve_with` ordering and `run_followups`. pylint max-args=5: pass a `FollowupCtx` (already a NamedTuple) rather than more parameters. Existing builder `_maybe_installer` has two helper signatures with 5 args exactly; do not add a sixth.
**Tests:** `tests/test_curated_config_followups.py`: `FollowupsRun(FakeRun)` records `npx_log` (lines 57-76); `_run_followups_cli(argv, env, fake)` (79-90); `_opencode_plan_inv` (111-132); classes `TestFollowupsTracer` (135), `TestFollowupOrdering` (393), `TestDisclosures` (444), `TestFollowupsApprovalGate` (620). Assert the exact argv and that `fake.npx_log == []` before approval (nothing runs an installer).

### 5. Plan header rebuild through `plan-set`

**Analog:** `CC/plan_edit.py:143-146, 194-206`
```python
def plan_set(call: EditCall, key: str, raw: str) -> tuple[dict, list[str]]:
    if _is_script_pseudo_key(key):
        return _plan_set_script(call, key, raw)
...
def _is_script_pseudo_key(key: str) -> bool:
    return key in (SCRIPT_RUNTIME_KEY, _OLD_PREFER_KEY) or key.startswith(SCRIPT_MODEL_PREFIX)
```
`EditCall(plan, inv, force, encode)` (lines 39-43) already carries `inv`, so the rebuild is `recommend.build_plan(call.inv, recommend.RecommendOpts(profile=plan["profile"], rigor=..., cross_ai_review=..., cross_ai_exec=..., affinity=...))`. Header answers live in the plan: `plan["profile"]`, `plan["rigor"]`, `plan["cross_ai"]` (`recommend.py:1251-1264`); `RecommendOpts` is `recommend.py:13-18`. Caveats to plan for: `plan["cross_ai"]` stores answers with `defaulted` flags (`recommend.py:101-118`), so re-feed only the non-defaulted ones; `skill_affinity` holds only schema/as_of, so `affinity` must be reloaded (`plan_io.load_affinity(plan_io.AFFINITY_PATH)` as in `cli.py:550`); entries edited by the user (`source: "user"`) would be lost by a full rebuild, so decide and test their carry-over. `plan_edit` imports are pure (`recommend` is allowed by its own guard per `recommend.py:5`); check `tests/test_arch.py` before adding the import.
**CLI loading:** `cli.py:595-606` `_load_plan_inputs` (`args.inventory or plan_io.sibling_inventory_path(args.plan)`), `cli.py:617-646` `_run_plan_edit` (load, `EditCall`, edit, `plan_io.validate_plan`, atomic `write_plan`, JSON report keyed by `args.key`; note the report looks up `args.key` among `entries` and falls back to `"artifact"`, so a header key needs its own `op` value).
**Tests:** `tests/test_curated_config_plan_edit.py:882 TestScriptPseudoKeys` (setUp builds `plan_path, inv_path`; calls `plan_edit.plan_set(call, "script:cross-ai.runtime", ...)` at 1090-1102; CLI route at 976). Copy that class shape for `rigor`, `profile`, `cross_ai.review`.

### 6. Seed mapping table (MVP answer to rigor)

**Analog:** `CC/presets.py:1-17, 100-105, 137`
```python
RIGORS = ("mvp", "standard", "rigorous")
# Rigor-level phase shifts: the whole phase type moves to a tier (spec §5, R8).
PHASE_SHIFTS: dict[str, dict[str, str]] = {...}
PRICE_PERCENTILE = {"mvp": 0.40, "standard": 0.75, "rigorous": None}
```
Module docstring (lines 1-11) labels the table's source and the date it was verified; copy that: a comment naming the source (owner decision 2026-11-23, 43-CONTEXT D-07) and the table `{"yes": "mvp", "no": "standard"}` as data, no I/O. Pin by a test next to `tests/test_curated_config_recommend.py:524` (`for rigor in presets.RIGORS:`) asserting exact values and that every value is in `presets.RIGORS`.

### 7. New CLI subcommand that prints JSON

**Analog:** `CC/cli.py`
- Registration helper (761-763): `def _register_ensure_runner_parser(sub): parser = sub.add_parser("ensure-runner"); parser.add_argument("--cwd", required=True)`, called inside `_build_parser` (807). Flags pattern: `--project-dir` required, `choices=` for closed sets.
- Handler (431-434): `def _cmd_detect_frontend(args, which_fn, run_fn, env_fn): ...; print(json.dumps({"frontend_present": frontend_present})); return 0`. All handlers take `(args, which_fn, run_fn, env_fn)`; unused ones are `del`-ed (`cli.py:545,650`). Refusal: `print(f"ai-kit-gsd-curated-config: {msg}", file=sys.stderr); return 2`.
- Dispatch table `_COMMAND_HANDLERS` (906-927): add each new name there; `main` (930-944) calls `handler(args, which_fn, run_fn, env_fn)`.
- Inject the fetcher the same way `connect_fn` is injected: `main(..., connect_fn=None)` only special-cases `inventory`; for a fetcher add a keyword to `main` with a default of the real fetch and special-case the command, or pass it through a module-level seam patched in tests. `cli.py` already carries many functions: keep new logic in the new module, the handler a thin wrapper (pylint max-statements 50).
- Base branch (D-08): the handler resolves the project's `gsd-tools` through `gsd_catalog.resolve_gsd_tools_path` and `run_fn`; mirror `_cmd_apply_claude_md_path` (`cli.py:437-443`, `_resolve_node_and_gsd_tools(which_fn, env_fn, project_dir=...)`).
**CLI test analog:** `tests/test_curated_config_script.py:481-531` (`cli.main(["ensure-runner", *argv])`, capture stdout); `tests/test_curated_config_followups.py:79-90 _run_followups_cli` (redirect stdout/stderr, `which_fn`, `env_fn`, `run_fn=fake`, `json.loads(out)`) is the best copy.

### 8. SKILL.md doc-contract tests and evals

**Doc-contract analog:** `tests/test_cross_ai_skill_text.py:395-438 CuratedConfigPins` (`CURATED_SKILL.read_text`, `assertIn`/`assertRegex`, `_section(text, "## heading")` helper). Constants at lines 15-23 (`CURATED_SKILL`). Also `tests/test_cross_ai_docs_text.py:189-196` (`assertLess(sec.index(a), sec.index(b))` for ordering). SKILL.md Step 2 today is line 92 (`2. **Ask the user, in one message, four questions...**`); Step 1 network ask is lines 78-85. Rewriting Step 2 breaks any test asserting "four questions": `rg "four questions|model_profile" tests/` before editing. `tests/gsd_curated_eval.py` (checks such as `ensure_runner_disclosed`, lines 1127, 1773-1776, 2028) scores a recorded transcript against the skill text; `tests/test_gsd_curated_eval.py` drives it. A changed Step 2 may need new Check rows there.
**Evals analog:** `skills/ai-kit-gsd-curated-config/evals/evals.json` ids `casual-*`, `precise-*`, `edge-*` (lines 5-58); `tests/test_skill_evals_shape.py:27-68` `evals_problems` rules (>= 5 evals, unique ids, files only under `evals/files/`, no machine path), synthetic cases at 156-186. Add cascade cases in the same three kinds.
**Judge rule:** AGENTS.md requires a skill-judge loop for any updated SKILL.md; a roadmap phase after 32 naming a SKILL.md must cite JDG-04 (checked by `make check-dogfood`).

### 9. One-off v1-run script (partial analog)

No tracked phase script runs CLI subcommands. Shape analogs: `.planning/phases/29-logical-commit-folding-and-the-shared-jev-ladder/judge/compare.py` (stdlib only, usage docstring, `HERE = Path(__file__).resolve().parent`, prints one Markdown row per item, a `selftest` mode) and `.../judge/prepare.sh`, `run_lane.sh`. Scratch HOME recipe: `tests/test_curated_config_followups.py:93-108 _setup_opencode_global` plus `tests.test_curated_config_apply._scratch_env(home, gsd_home, xdg)`, `_setup_scratch_project`; env always sets `AI_KIT_REFUSE_REAL_HOME="1"` (e.g. `tests/test_catalog_fetch.py:213`, `tests/test_spec_chain_text.py:71`: `{"HOME": home, "XDG_CACHE_HOME": ..., "AI_KIT_REFUSE_REAL_HOME": "1"}`). `tests/host_fakes.py` offers `write_host_fakes`, `host_path`, `fake_calls` (PATH stubs, no real host CLI). The script must clean its scratch directory on every exit path and write only under `tmp/`.

### 10. Guard test over a decision record and parser subcommands

**Analog:** `tests/test_curated_config_skills.py:1764-1773` (`curated_cli._build_parser().parse_args([...])`). To list names: `parser._subparsers._group_actions[0].choices` (or read keys of `cli._COMMAND_HANDLERS`, which already mirrors every registered name; prefer asserting parser choices equal `_COMMAND_HANDLERS` keys plus the record rows). AST-style alternative with non-vacuity, per AGENTS.md: `tests/test_arch.py` `TestArchNonVacuity`. Fixture home: `tests/fixtures/curated_config_v2/` (JSON fixtures such as `repo-config.json`, `runtimes.json`); put the decision record beside it. Rule from AGENTS.md: no test reads `.planning/` (arch rule, no exceptions), so the record must live under `tests/fixtures/`, not the phase folder.

## Shared Patterns

- **Test runner groups:** `tools/run_unittest_parallel.py` auto-adds a new `tests/test_*.py` to `unit`. Node or real-subprocess modules go in the e2e set (lines ~116-157, with a recorded-seconds map at ~171+); the unit and arch sets are frozensets at 92-100. `tests/test_gate_scope.py` enforces the placement; the commit hook (`staged-tests`) maps staged files to covering modules by name, so a new data file must be named by test code.
- **Stdlib only:** curated-config runtime modules import no third-party package (AGENTS.md); `urllib.request`, `hashlib`, `json`, `tempfile`, `os` only.
- **Error style:** one stderr line prefixed `ai-kit-gsd-curated-config: `, exit 2; never a traceback (`cli.py:546-579`).
- **Atomic write:** mkstemp in the target dir plus `os.replace`, cleanup on failure (`ai_kit_spec/cache.py:27-46`); never `~/.claude`.
- **Seed tables labeled with source, never a decider** (CONTEXT code_context): header comment as in `presets.py:1-11`.
- **Pylint:** `max-args=5`, `max-locals=15`, `max-branches=12`, `max-returns=6`, `max-statements=50`: use NamedTuples (`FollowupCtx`, `EditCall`, `RecommendOpts`) to bundle parameters.
- **No real home in tests:** scratch HOME, `AI_KIT_REFUSE_REAL_HOME=1`, injectable `run_fn`, `which_fn`, `env_fn`, fetcher.

## No Analog Found

| File | Role | Reason |
|---|---|---|
| semver-with-build validator | utility | no id regex accepts `+`; write new, same `fullmatch` style |
| size-capped HTTP read | utility | `model_sources._http_get_json` has no cap; add `read(cap + 1)` |
| `meta.json` with per-file sha256 | file-I/O | no sha256 cache manifest exists; `followups.block_fingerprint` (`hashlib.sha256`) is the nearest hashing idiom |
| phase script that runs the CLI | script | only the judge helper scripts exist under `.planning/phases/` |

## Metadata

**Search scope:** `skills/` (curated-config, spec-review, commit-fold), `tests/`, `tools/run_unittest_parallel.py`, `.planning/phases/*/` tracked scripts.
**Tracked check:** every analog above lives under `skills/`, `tests/`, `tools/` or `.planning/phases/` (tracked source); no gitignored mirror path named.
**Not read in full:** `recommend.py` internals beyond `build_plan`, `apply.py`, `inventory.py`, SKILL.md Steps 3 and later.
