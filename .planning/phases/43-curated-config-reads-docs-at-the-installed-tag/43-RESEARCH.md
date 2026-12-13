# Phase 43: curated-config reads docs at the installed tag - Research

**Researched:** 2026-11-27
**Domain:** stdlib HTTP fetch and per-version cache, changelog slicing and impact labeling, a question cascade over the existing `recommend` flow, v1 subcommand evidence
**Confidence:** HIGH for in-repo facts (all read this session); MEDIUM for upstream docs (listing and changelog read, `docs/CONFIGURATION.md` content not fetched)

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions
- **D-01: The fetch uses stdlib `urllib.request` against raw GitHub at the tag** (`https://raw.githubusercontent.com/open-gsd/gsd-core/v<version>/<path>`), with a timeout and a size cap, after the skill's network ask. The repository slug and the tag prefix are seed data in one place, labeled with their source (checked 2026-11-23: repository `open-gsd/gsd-core`, tag `v1.22.0` exists), never a decider: a missing tag is reported. **Own reasoning** (jev not asked): runtime code is stdlib-only and `gh` may be absent. Ledger.
- **D-02: The first docs set is `CHANGELOG.md` plus the `docs/` pages that document the config keys curated-config writes**; the exact page list is found at plan time from the tagged `docs/` tree (one contents listing at the tag) and recorded as seed data. The installed `references/planning-config.md`, `settings.md` and `settings-advanced.md` are the offline fallback, labeled "installed copy, not the tagged docs". **Own reasoning.** Ledger.
- **D-03: The cache is `.aikit/gsd-docs/<version>/<path>` plus a `meta.json`** (fetched_at, tag, sha256 per file), written with a temp file and an atomic replace, size-capped, path-checked (a version string with a path character is refused). ai-kit prints a `.gitignore` suggestion and writes none. **Own reasoning.** Ledger.
- **D-04: The latest version comes from the package registry** (`https://registry.npmjs.org/@opengsd%2fgsd-core/latest`, stdlib fetch, same consent and label rule); installed newer than latest means no offer. **Own reasoning.** Ledger.
- **D-05: A new labeler module** (name at plan time) labels each changelog entry high, medium or low: jev through the `jev_names` pattern (summaries only, one item per entry), with a keyword default (high: security, data loss, breaking, or text naming a config key curated-config writes; medium: fix or feature naming a workflow curated-config relies on; low otherwise). Any answer that is low-confidence or missing uses the default and the run says "default". *(rule shape owner-chosen, details own reasoning)* Ledger.
- **D-06: The offer reuses the `followups` machinery** (approval-gated, pinned `@opengsd/gsd-core@<version> --<host> --local` argv, never a dist-tag name); nothing here runs an installer. *(owner rule)*
- **D-07: Step 2 of SKILL.md becomes the cascade** in one message: MVP, UI, granularity (beside MVP), runtime (asked only when another host is detected), and the base branch shown for confirmation. `recommend` keeps its flags; a small mapping (seed table, pinned by a test) turns the MVP answer into rigor (`mvp` or `standard`), and `rigorous` and the cross-AI plan review choice stay reachable as `plan-set` edits shown with their derived defaults in the plan review (owner decision 2026-11-23). The names of the GSD keys behind MVP, UI and granularity come from the tagged docs of D-02. Ledger.
- **D-08: The base branch is read through GSD's own resolver** (`git-base-branch.cjs`: config override, `origin/HEAD`, `git remote show origin`, local branches, `main`), through the project's `gsd-tools` (the exact verb is a plan-time check), and shown for confirmation. It detects the repository's default branch; whether that equals "where the merge flow lands" (stacked units merge into `main`) is the owner's confirmation. **Own reasoning.** Ledger.
- **D-09: The v1 run record is produced by a script under the phase's folder** that runs the eleven subcommands in the v1 path's order (`ensure-project` first) on a fixture project in a scratch directory with a scratch HOME and writes one row each; the owner's keep, merge or remove decisions are collected at a checkpoint in this phase's plan with the record as evidence; a guard test blocks removing a v1 entry point without a `remove` row. Whether `apply-workflow-defaults` is also a v2 step is a plan-time check. **Own reasoning.** Ledger.
- **D-10: Build order is a vertical slice.** (1) the v1 run record (evidence first, it blocks nothing else); (2) the tagged-docs fetcher and cache; (3) the changelog reader, labeler and offer; (4) the cascade and its mapping; (5) evals, docs and the skill-judge loop of `ai-kit-gsd-curated-config`.

### Claude's Discretion
Module names, the seed page list, the cache metadata fields, the keyword lists, and the exact cascade wording.

### Deferred Ideas (OUT OF SCOPE)
- A cache clean-up command for old versions (only the installed and the latest are cached now).
- Reading the tagged docs for hosts other than the installed gsd-core's.
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| R1 (CUR-01 part 1) | Tagged docs read at the installed tag, cached per version under `.aikit/` | A1, A2, A8, A14, Pitfalls 1-3 |
| R2 (CUR-01 part 2) | Update offered only when the changelog makes it worth it | A3, A7, A9, Pitfalls 4-5 |
| R3 (CUR-02) | Cascade replaces the four questions | A4, A5, A6, A11 |
| R4 (CUR-10) | Run of each v1 subcommand recorded, owner decides each | A10, A12 |
| R5 (JDG-04) | SKILL.md meets the judge bar, evals gain three | A11, Validation Architecture |
</phase_requirements>

## Summary

Every CONTEXT decision is feasible with existing seams, but eight facts change the plan. Highest impact first: (1) the upstream `CHANGELOG.md` is 1,118,717 bytes at v1.22.0 and 1,163,550 bytes at v1.23.0, so the repo's only reusable fetch cap (1 MiB in `jev_review.py`) would reject it; (2) a changelog read at the installed tag cannot contain entries newer than that tag, so R2 needs the changelog at the latest tag (a second cache folder, consistent with the CONTEXT deferral "only the installed and the latest are cached"); (3) `plan-set` can set the cascade's keys today but can never change the plan header (`rigor`, `profile`, `cross_ai`), so the owner's "rigorous and cross-AI plan review stay reachable as plan-set edits" needs new code; (4) a new curated-config module may not import `ai_kit_spec` statically: the cross-skill allowlist is frozen, the only legal route is `gsd_catalog.load_ai_kit_spec_module("<name>")`; (5) `settings.md` and `settings-advanced.md` are not in the installed `references/` (they are in `workflows/`), only `planning-config.md` is; (6) `followups.py` offers an installer only for hosts `opencode` and `codex`, pinned to the inventory (installed) version, so the update offer is a new follow-up kind; (7) `detect-*-candidate` shell out to `ai-kit-spec.py detect-runtimes`, which probes host CLIs, so the v1 run script needs a scratch PATH with no host binaries; (8) the skill-text guards forbid dates and `D-NN` ids in shipped markdown and tool versions without a constraint word in the SKILL.md main flow.

**Primary recommendation:** add three small stdlib modules to `ai_kit_gsd_curated_config` (`gsd_docs.py` fetch plus cache, `changelog.py` slice plus labeler plus offer rule, `cascade.py` mapping seed table), reach `ai_kit_spec` only through `gsd_catalog.load_ai_kit_spec_module`, and put the v1 decision rows in `tests/fixtures/curated_config_v2/` (a test may not read `.planning/`).

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| Installed-version read | skill CLI (Python) via project `gsd-tools` / `VERSION` | - | existing `host.resolve_gsd_core` returns `version` |
| Tagged-docs fetch + cache | skill CLI (new stdlib module) | project `.aikit/` folder | network only after consent; cache is project-local |
| Changelog slice + labels | skill CLI (new module) | jev client (advisory) | rules decide; jev only labels summaries |
| Update offer | skill CLI + `followups` rows | the agent relays and asks | approval-gated; the skill never runs an installer |
| Cascade questions | SKILL.md text (agent asks) | `cascade` mapping table + `plan-set` | question flow is prose; mapping is pinned code |
| Base branch detection | project `gsd-tools git base-branch` | agent confirms | GSD's own resolver, not re-implemented |
| v1 run record | phase-folder script, scratch HOME | fixture data file for the guard test | tests cannot read `.planning/` |

## Standard Stack

No external packages. Runtime code is stdlib-only (`urllib.request`, `json`, `hashlib`, `re`, `os`, `tempfile`) per AGENTS.md. Reuse in-repo: `ai_kit_spec.cache.cache_write_text` (atomic), `ai_kit_spec.jev_names`, `ai_kit_spec.lane_order.STABLE_TOP`, `ai_kit_spec.config_io` (path of `.aikit/config.toml`), all through `gsd_catalog.load_ai_kit_spec_module`.

### Package Legitimacy Audit
No external package is installed by this phase; the audit table is not applicable. `gsd-core` itself is an installed tool, and the update offer only prints a pinned command for the owner to approve. **Packages removed: none. Flagged: none.**

## A-answers (evidence)

### A1. Installed version
- `resolve_gsd_tools_path(env=None, isfile_fn=os.path.isfile, start=None)` [VERIFIED: skills/ai-kit-gsd-curated-config/ai_kit_gsd_curated_config/gsd_catalog.py:49 "def resolve_gsd_tools_path(env: dict | None = None, isfile_fn=os.path.isfile, start=None):"] delegates to `ai_kit_spec.gsd_tools.resolve_gsd_tools` (:56 "return gsd_tools.resolve_gsd_tools(env=env, start=start, isfile_fn=isfile_fn)").
- Order: root = `RUNTIME_DIR`, else `git -C start rev-parse --show-toplevel`, else `start` [VERIFIED: skills/ai-kit-spec-review/ai_kit_spec/gsd_tools.py:39 "`RUNTIME_DIR`, else the git toplevel of `start`, else `start` (gsd_run resolver rule)."]; then `<root>/gsd-core`, `<root>/.claude/gsd-core`, `<root>/.codex/gsd-core` [gsd_tools.py:93-94 "return [os.path.join(root, \"gsd-core\"), os.path.join(root, \".claude\", \"gsd-core\"),"], then host homes, then a `gsd_run` launcher. `host.resolve_gsd_core` puts `<root>/.pi|.opencode|.cursor/gsd-core` first for those hosts [host.py:22-29].
- Installed version is read from the `VERSION` file two dirs above `bin/gsd-tools.cjs` [VERIFIED: gsd_tools.py:343-353 "def gsd_core_version(gsd_tools_path: str) -> str | None:"]. `host.resolve_gsd_core(project_dir, host, deps)` already returns `GsdCore(tools_path, root, scope, version, warnings)` [VERIFIED: host.py:43-48 and :139 "version = gsd_tools.gsd_core_version(tools_path)"]; inventory stores it as `inv["gsd_core"]["version"]` [VERIFIED: inventory.py:441-446]. **Use `host.resolve_gsd_core` (or the inventory field) for the new module; it needs the host id.**
- Verb: `node .claude/gsd-core/bin/gsd-tools.cjs runtime-identity --raw` printed `{"packageName":"@opengsd/gsd-core","version":"1.22.0"}` [VERIFIED: live run this session].
- `ai_kit_spec.gsd_tools.GsdTools` is `NamedTuple` with fields `('node_bin', 'gsd_tools_path')` only: no version, no generic `run` [VERIFIED: gsd_tools.py:137-141; live probe printed `GsdTools fields: ('node_bin', 'gsd_tools_path')`]. Curated-config calls `gsd.config_set`, `config_get`, `ensure_config_exists` with its own `run_fn` (cli.py:86-110); a read-only verb call (`runtime-identity`, `git base-branch`) needs a new small `subprocess.run([node, tools, ...])` helper in the new module.
- Prerelease: `gsd_core_version` returns the raw stripped text: `'1.7.0-rc.6'` for a VERSION file of `1.7.0-rc.6`, and `''` (not `None`) for an empty file [VERIFIED: live probe `tmp/p43-plan/research/resolve_probe.py`]. `followups._SEMVER = re.compile(r"\d+\.\d+\.\d+(?:-[0-9A-Za-z.-]+)?")` fullmatch accepts the prerelease and rejects `''` and path characters [VERIFIED: followups.py:22-23, :174-178]. **Reuse that regex as the version gate; treat `''` as "no installed version".**
- Fixture project check: with `<project>/.claude/gsd-core` a symlink to this checkout's, outside any git repo, a scratch `HOME` and no `CLAUDE_CONFIG_DIR`, the resolver returned `<fixture>/project/.claude/gsd-core/bin/gsd-tools.cjs` and version `1.22.0` [VERIFIED: live probe]. A fixture created inside this repo (for example under `tmp/`) would resolve through the repo's git toplevel instead; create scratch fixtures outside any repo.

### A2. Tagged docs set (D-02)
Listing at tag `v1.22.0` [VERIFIED: `gh api repos/open-gsd/gsd-core/contents/docs?ref=v1.22.0`, names and sizes]: config pages by name: `CONFIGURATION.md` (214,729 B); also `USER-GUIDE.md` (74,036), `FEATURES.md` (323,222), `COMMANDS.md` (165,185), `CLI-TOOLS.md` (134,736), `branching.md` (12,660); dirs `reference/`, `how-to/`, `features/`, `explanation/`. `docs/reference/` (listed) holds no config-key page: `agents.md`, `planning-artifacts.md`, `plan-md.md`, `state-md.md`, `workflow-fragments.md`, matrices. There is **no small dedicated config page**.
- **Proposed seed list** (repo path inside the tag -> why): `CHANGELOG.md` (root; entries and key changes), `docs/CONFIGURATION.md` (the one page named for config keys; its coverage of `workflow.mvp_mode`, `workflow.ui_phase`, `workflow.ui_review`, `granularity`, `git.base_branch`, `runtime` is `[ASSUMED]` from its name, not fetched: the brief allowed only small pages). Add `docs/branching.md` only if the planner wants base-branch prose (`git.base_branch` is also in the installed fallback).
- **Size consequence:** the cap must exceed 1,163,550 B for the changelog; a 4 MiB cap leaves headroom for ~60 releases at ~45 KB each [VERIFIED: v1.23.0 section = 44,832 bytes]. `jev_review._MAX_RESPONSE_BYTES = 1 << 20` is too small to reuse as is [VERIFIED: jev_review.py:108].
- Installed fallback files [VERIFIED: `ls .claude/gsd-core/references`, `wc`]: `references/planning-config.md` 534 lines, 41,075 bytes. **`references/settings.md` and `references/settings-advanced.md` do not exist.** The settings docs are `workflows/settings.md` (684 lines, 40,557 B), `workflows/settings-advanced.md` (889 lines, 40,878 B), `workflows/settings-integrations.md` (348 lines, 16,127 B). SPEC and D-02 name the wrong folder. Recommended fallback seeds: `references/planning-config.md` (primary) and `workflows/settings.md` (for `workflow.ui_review`, `runtime`).

### A3. Changelog format
[VERIFIED: raw `v1.22.0` (HTTP 200, `text/plain; charset=utf-8`, 1,118,717 bytes) and `gh api ...CHANGELOG.md?ref=v1.23.0` (1,163,550 bytes), saved and parsed under `tmp/p43-plan/research/`.]
- Header: "Format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/)." then `## [Unreleased]` (empty), then `## [1.23.0] - 2026-11-23`, `## [1.22.0] - 2026-11-19`, `## [1.21.0] - 2026-11-13`, `## [1.20.1] - 2026-11-05` ... newest first. Heading regex that matched all: `^## \[(?P<ver>[^\]]+)\](?: - (?P<date>\d{4}-\d{2}-\d{2}))?\s*$`.
- Sub-sections: `### Added`, `### Changed`, `### Fixed`, `### Security`, `### Removed`, `### Deprecated` (counts over the v1.23.0 file: Fixed 30, Added 23, Changed 23, Security 15, Removed 8, Deprecated 1). The 1.23.0 section has no `### Security`.
- Entries: one bullet per line, `- **Bold title** — long prose (#NNNN)`; 0 continuation lines, 76 of 76 bullets start with a bold title and carry an issue ref; bullet length 290 min, 545 median, 2,351 max characters.
- Slice rule: read the changelog **at the latest tag** (v1.23.0), take every `## [x.y.z]` section with version greater than the installed one up to latest. The installed-tag file has no newer section (its top section is `## [1.22.0] - 2026-11-19`).
- Entries between 1.22.0 and 1.23.0: **76** (Added 5, Changed 4, Fixed 67), section is lines 9-95, 44,832 bytes.
- Three real entry lines as fixture models (titles; lines truncated here): `- **Run a plan on another runtime** — a plan that declares `executor_runtime` is executed by that runtime's own CLI in a GSD-created worktree when `workflow.cross_runtime_execution` is on ...` (Added); `- **The docs-update doc verifier now runs on its resolved model** — `/gsd:docs-update` resolved a model for `gsd-doc-verifier` but never passed it ... so project `model_profile` and overrides had n...` (Fixed, names `model_profile`); `- **Plan-review convergence records the live plan count in STATE.md** — the converged step passed the physical count taken before the loop ...` (Fixed). Planner: store these as trimmed fixture lines, not the 2 KB originals.
- Calibration (illustrative probe, not a decision): on the real 76 entries, a regex for `security` matched 0, `data loss` 1, `breaking` 1, config-write names (`config-set|model_profile|model_overrides|cross_ai|plan_review_convergence|agent_skills`) 3, workflow names (`plan-phase|execute-phase|plan-review|code-review|resolve-model|config-new-project`) 14. The real 1.22.0 to 1.23.0 slice would therefore offer under the D-05 rule: **a "medium" keyword list that is too broad offers on nearly every release; keep it narrow and have a test pin one low-only fixture.**

### A4. Key names behind the cascade (D-07) and base branch
Valid in the installed gsd-core: `isValidConfigKey` returned `true` for `workflow.mvp_mode`, `workflow.ui_phase`, `workflow.ui_review`, `workflow.ui_safety_gate`, `granularity`, `git.base_branch`, `runtime`, and `false` for `depth` and `workflow.mvp` [VERIFIED: live run of `tmp/p43-plan/research/probe_keys.cjs`].
- MVP: `workflow.mvp_mode` boolean, default false [VERIFIED: .claude/gsd-core/references/planning-config.md:307 "| `workflow.mvp_mode` | boolean | `false` |"].
- UI: `workflow.ui_phase` boolean default true [planning-config.md:295 "| `workflow.ui_phase` | boolean | `true` |"]; `workflow.ui_review` is **not** in planning-config.md but is in `workflows/settings.md:55` "`workflow.ui_review` — run visual quality audit (/gsd-ui-review) in autonomous mode (default: true if absent)".
- Granularity: `granularity` string `"coarse"`, `"standard"`, `"fine"` [planning-config.md:266 "| `granularity` | string | (none) | `\"coarse\"`, `\"standard\"`, `\"fine\"` |"]; legacy `depth` migrates to it (:445).
- Base branch override: `git.base_branch` string or null [planning-config.md:35 "| `git.base_branch` | `null` (auto-detect) |"].
- Runtime: `runtime` is a valid key (probe above); documented in `workflows/settings.md:81` "When `runtime` is set in .planning/config.json, tiers resolve to runtime-native model IDs".
- Verb: `node gsd-tools.cjs git base-branch --cwd <repo>` and the `query git.base-branch` form both print one raw line, `main`, on stdout for this repo (a stderr warning line about `~/.gsd/defaults.json` precedes it; read stdout only) [VERIFIED: live runs]. `--raw` changes nothing; there is no JSON form. Usage error: any other flag exits via `error(\"Unknown flag for git.base-branch: ...\")` [VERIFIED: bin/lib/git-base-branch.cjs "cmdGitBaseBranch"]. Resolution ladder [git-base-branch.cjs header]: "1. `git.base_branch` config override from .planning/config.json / 2. `git symbolic-ref --short refs/remotes/origin/HEAD` / 3. `git remote show origin` HEAD branch / 4. Local branch existence ... / 5. \"main\"". When tier 5 is reached with a failed git query it writes "⚠ git-base-branch: defaulted to 'main' WITHOUT verifying against this repository" to stderr; the cascade should surface that as "unverified". Tier 3 can touch the network (`git remote show origin`, 15 s timeout).

### A5. recommend, plan header, plan-set
- Parser [VERIFIED: cli.py:845-858]: `--inventory` required; `--profile` required, `choices=VALID_MODEL_PROFILES` = `("quality", "balanced", "budget", "adaptive")` (cli.py:44); `--rigor` required `choices=presets.RIGORS` = `("mvp", "standard", "rigorous")` (presets.py:14); `--cross-ai-review` and `--cross-ai-exec` `choices=("y", "n")`, default None; `--out` required.
- `RecommendOpts(profile, rigor, cross_ai_review=None, cross_ai_exec=None, affinity=None)` [VERIFIED: recommend.py:13-18]. Header from `build_plan`: `"profile": opts.profile, "rigor": opts.rigor, "cross_ai": answers` [recommend.py:1255-1257]; `answers = {"review": {"answer", "defaulted"}, "exec": {...}}` [recommend.py:101-119 `cross_ai_answers`]. Review default is `y` for `rigorous`, or `standard` on a claude/codex host with another CLI installed (`other_cli = any(not c.get("is_host", False) ...)`, :105, :111-114), else `n`. `recommend` prints only counts `{out, entries, needs_choice, notes}` (cli.py:580-590), so **the plan review cannot show rigor and the derived review default unless it reads plan.json or recommend's stdout grows those fields**.
- Rigor drives the whole plan: presets (`granularity` coarse/standard/fine, `workflow.mvp_mode` True only for mvp, `workflow.ui_review` False for mvp and True for rigorous) [presets.py:33-98], phase shifts, price ceilings and skill caps [recommend.py:346-359, :1127, :1232-1233]. UI keys: `preset_values` sets `workflow.ui_phase = bool(project.get("frontend"))`, and `workflow.ui_review` mirrors it on standard [presets.py:183-192]. The rigorous+frontend line at recommend.py:132-137 only adds a note about `workflow.live_dom_uat`; it sets no UI key.
- `plan-set` validation: no allowlist. It refuses only a key that inventory probed and gsd-core rejected, and warns on an unprobed one [VERIFIED: plan_edit.py:438-451 "key {key} was rejected by the host gsd-core {version} isValidConfigKey" and "key {key} was not probed by this inventory"]. Probed set = `presets.closed_key_set` (inventory.py:123-129): it contains `workflow.ui_phase`, `workflow.ui_review`, `granularity`, `workflow.mvp_mode` (they are in `MANAGED_KEYS` from the preset tables), but **not** `git.base_branch` or `runtime` -> `plan-set git.base_branch develop` succeeds with a stderr warning "key git.base_branch was not probed by this inventory" (exit 0). Values parse by the entry's current type: bool keys need `true`/`false` (:78-84), a string key like `granularity` takes any text (no enum check in ai-kit; gsd-core's `config-set` validates at apply, unverified here). `validate_plan` checks entries only for cross-AI, model, trusted-root and agent-skill keys (plan_io.py:976-993).
- Header: **no plan-set path changes `rigor`, `profile` or `cross_ai`.** `_plan_envelope_problem` only type-checks them (plan_io.py:917 "for key in (\"host\", \"profile\", \"rigor\", \"inventory_digest\")"), and `plan_edit` only reads `call.plan["rigor"]` (:275, :300). The nearest precedent for a non-config edit is the `script:` pseudo-key family (plan_edit.py:194-195 `_is_script_pseudo_key`). Review lanes (`review.default_reviewers`, per-lane model entries) are created only when `recommend` runs with review `y` (recommend.py:813-854), so `plan-set workflow.plan_review_convergence true` alone yields a half plan. **SPEC R3 acceptance "changeable with plan-set" needs new code** (see Open Questions 1).
- Entry `source` values: recommend writes `"preset"` or, for an explicit flag, `"user"` (recommend.py:838, :944); `plan-set` writes `source: "user"`, `why: "set by the user (plan-set)"` (plan_edit.py:19, :603-607) and `plan-unset` writes `source: "user"`, `why: "kept at the current config value by the user (plan-unset)"` (:20, :132-134). **`source` alone cannot tell a plan-set decision from an explicit recommend answer; the `why` text can.** A rebuild that must keep user decisions has to key on `why` (or add a marker field; `_validate_one_entry` ignores unknown entry fields).

### A6. "Another host detected"
Inventory fields: `host` (str), `installed_runtimes` (sorted runtime ids whose CLI is installed) [VERIFIED: inventory.py:171-181 "installed = sorted(" ... "row.get(\"installed\") is True"; :439, :456], and `candidates[].is_host` [catalog_adapter.py:413 "\"is_host\": ctx.runtime == ctx.host,"]. One boolean: `any(rt != inv["host"] for rt in inv["installed_runtimes"])`. Prefer it over `candidates` (which depend on model enumeration; `cross_ai_answers` uses candidates). `plan_edit._assert_runner_target` already reads `installed_runtimes` (plan_edit.py:361).

### A7. Update offer machinery
- Pinned argv: `installer_argv(version, host_name)` = `["npx","-y","--registry=https://registry.npmjs.org/","--@opengsd:registry=https://registry.npmjs.org/","@opengsd/gsd-core@<version>","--<host>","--local"]` [VERIFIED: followups.py:49-59]. Never a dist-tag: module docstring "pins `@opengsd/gsd-core` to the inventory-resolved version (never an npm dist-tag name)" (:3) and `_inventory_version` returns None unless `_SEMVER.fullmatch(version)` (:174-178).
- Row shape: `FollowUp(id, argv, cwd, purpose, alternative, detail)` [followups.py:33-39]; rendered by `_followup_dict` (:163-171). `disclosures` is a block-level list (`_disclosures()` :181-189, only when an installer row exists), not per row; the block is `{"required", "recommended", "notes", "disclosures", "approve_with"}` (:417-423); `recommended` rows are `{"id","text"}` (:192-200). Fingerprint: `block_fingerprint(required)` = first 16 hex of sha256 over `[{"id","argv","cwd"}]` (:365-368), bound into `approve_with` (:371-390).
- Allowlist of ids: `REQUIRE_IDS = ("installer", "effort_sync")` (:24), validated by `cli._followup_force_ids` (cli.py:673-681).
- The installer row exists only when `host_name in ("opencode","codex")` (followups.py:285-286) and pins the **inventory (installed) version** (:287, :295), never the latest; `claude` gets none. **A new kind needs:** a new id in `REQUIRE_IDS`; a `_maybe_update` builder using `installer_argv(latest, host)` for any host; an entry in `build_followups`' `required` list (:416); and the same ordering in `_approve_with`. The `followups` command needs `--plan` and `--inventory` (cli.py:766-771), but the offer belongs **before** inventory (an installer changes the gsd-core that inventory and the cached docs describe). Open Question 2.

### A8. Network and HTTP reuse
Every stdlib HTTP call in runtime code [VERIFIED: `rg -n "urllib.request|urlopen" skills tools`]:
| Where | Timeout | Size cap | Cache write |
|---|---|---|---|
| `skills/ai-kit-spec-review/ai_kit_spec/model_sources.py:25-26` `_http_get_json` | `_TIMEOUT_SECONDS = 15` | none (`resp.read()`) | none here (caller writes) |
| `skills/jev-fast-decision/scripts/jev_review.py:695-723` `_public_get` (https only, no redirect, 404 -> `FileNotFoundError`) | `_FETCH_TIMEOUT = 5.0` total deadline | `_MAX_RESPONSE_BYTES = 1 << 20` | none |
| `jev_review.py:669-692` `_get_json`, `:779`, `:1746` | per call deadline | same cap | jev records, atomic (mkstemp + replace) |
| `ai_kit_spec/detection.py:1085-1092` opencode loopback | `min(10, remaining)` | none | detection cache via `ai_kit_spec.cache` |
| `tools/cursor_quota.py:591-684` | in-function only | - | - |
| `host.py:40` `socket.create_connection` (reachability only) | - | - | - |
Atomic cache writer: `ai_kit_spec.cache.cache_write_text(path, text, mode=None)` does `makedirs`, `mkstemp` in the target folder, `fsync`, `os.replace`, folder fsync [cache.py:27-46, :83-85]; `plan_io.write_plan` already reaches it through `gsd_catalog.load_ai_kit_spec_module("cache")` (plan_io.py:448-456). **Closest reusable pattern: `jev_review._public_get` (scheme check, total deadline, cap, no redirect, 404 distinguished), but it lives in another skill, so write a ~40-line equivalent inside curated-config with a `fetch_fn` seam like `model_sources`, a 4 MiB cap and an `https`-only check. Use `cache_write_text` for each file and for `meta.json`.**
Arch rules:
- Networking boundary covers `tools/*.py` only: `test_networking_imports_are_confined` loops `os.listdir(_TOOLS)` (test_arch.py:3088-3094) and `check_networking_imports` allows the imports only inside `cursor_quota.py` functions (:517-539). **A skills module may import `urllib.request`; no arch rule forbids it.**
- Cross-skill rule: `check_cross_skill_refs` flags an import of another skill's module, `import_module("pkg.x")`, a `sys.path` call or any string holding `<other-skill>/` (test_arch.py:1518-1567). `CROSS_SKILL_ALLOWLIST` is "The list may only shrink" with `_CROSS_SKILL_FROZEN` written out (:1587-1591, :1655); `test_no_cross_skill_reach_outside_the_allowlist` fails on any unlisted hit (:2505-2513). Curated-config already holds entries for `cli.py`, `cross_ai_build.py`, `preference_match.py`, `gsd_catalog.py` (:1592-1607). **A new curated-config module must not write `from ai_kit_spec import ...` or `import_module("ai_kit_spec.x")`; it calls `gsd_catalog.load_ai_kit_spec_module("jev_names")` / `("gsd_tools")` / `("cache")` / `("lane_order")` / `("config_io")`** (string argument without `<skill>/`, so no hit). Do not write the literal path text `ai-kit-spec-review/` or `jev-fast-decision/` in the new files.

### A9. jev labeler (D-05)
- `ai_kit_spec.jev_names`: `find_jev(env, own_root=None)` returns the first installed `jev-fast-decision/scripts/jev_review.py` or `None` [jev_names.py:63-69]; `ask_items(entry, items, env, run=subprocess.run, strict=False)` returns `{item_id: (choice, top, reason)}`, `reason == ""` only for a usable answer, `"low"` when `needs_fallback`/`forced`/`fallback`, `"no answer"`, `"timeout"`, `"old"`, `"failed"` (strict, non-zero exit) [jev_names.py:121-175]. Batching: `_batches` splits at `BATCH_CHARS = 7000` of JSON (:33, :106-118); timeout `30 * (n_items + 3) + 10` s per batch (:72-73). 76 entries of ~300-char context is therefore about 4 ladder subprocess calls.
- Closest analog with a no-jev default: `skill_classify.classify` [skill_classify.py:112-131]: `entry = jev_names.find_jev(env, own_root)`; `None` -> `out["jev"] = "absent"`, nothing proposed; else `items = [role_item(...)]` and `jev_names.ask_items(entry, items, env, functools.partial(run, cwd=cwd), strict=True)`. Summary-only item builder: `jev_review.finding_item` [jev_review.py:241-258] (`{"id": f"d{index}", "type": "choice", "instructions": ..., "context": ..., "criteria": dict(CLASSES)}`). Confidence gate: `_confident` = `reason == "" and choice is not None and top is not None and top >= STABLE_TOP` [jev_review.py:261-263]; `STABLE_TOP = 0.80` [ai_kit_spec/lane_order.py:14]. (`skill_classify` uses any numeric `top`; `model_names.JUDGE_MIN_CONFIDENCE = 0.5` is a third precedent.) Use `STABLE_TOP`, loaded via `load_ai_kit_spec_module("lane_order")`.
- **Exact call shape:** `jev = gsd_catalog.load_ai_kit_spec_module("jev_names")`; if `jev is None` or `jev.find_jev(env) is None` -> keyword default, say "default". Else items `{"id": f"c{i}", "type": "choice", "instructions": IMPACT_QUESTION, "context": <bold title + first sentence, ASCII-printable, capped, no code or config values>, "criteria": {"high": "...", "medium": "...", "low": "..."}}`; `answers = jev.ask_items(entry, items, env, run, strict=True)`; accept `(choice, top, "")` only when `choice in criteria and top >= STABLE_TOP`, else the keyword label for that item and the run says "default" for it. Report per entry which decided.
- Payload-recording test analogs: `_fake_jev(answers, calls)` records `(input, cwd)` and returns `{"items": {id: {"decided_by": "fake", "fake": {...}}}}` [tests/test_curated_config_skills.py:53-64]; the no-jev pin uses `mock.patch("ai_kit_spec.jev_names.find_jev", return_value=entry)` (:1737); the "payload holds summaries only" shape test is `tests/test_jev_review.py:360-379` (a regex over each item's context, plus `answers_run` at :68-76 which does `calls.append({"payload": json.loads(input), ...})`). Model the new tests on these; the secret-shape redaction used by `role_item` is `ai_kit_spec.secret_shapes.redact`.

### A10. The eleven v1 subcommands (cli.py handlers, flags, effects)
`_COMMAND_HANDLERS` at cli.py:906-927; parser at :794-879. Resolver for every `apply-*`/`ensure-project`: `_resolve_node_and_gsd_tools(which_fn, env_fn, project_dir)` -> `gsd_catalog.resolve_gsd_tools_path(env_fn(), start=project_dir)` [cli.py:59-83]: project-local `gsd-core` wins (A1), so the symlinked fixture resolves; `node` comes from `which_fn("node")`.
| # | Command (handler line) | Required flags | Executes / reads | Writes |
|---|---|---|---|---|
| 1 | `ensure-project` (cli.py:86) | `--project-dir` | gsd-tools `config-new-project --cwd <dir> --raw`; creates `<dir>/.planning/` first (gsd_tools.py:372-396) | `.planning/config.json` (may copy `~/.gsd/defaults.json`) |
| 2 | `apply-profile` (:98) | `--project-dir`, `--profile` (choices) | `config-set model_profile <p>` | one key |
| 3 | `apply-critical-agents` (:156) | `--project-dir` | `config-set` per unconditional pair; `node -e` query of `lib/model-catalog.cjs` for the heavy sweep (gsd_catalog.py:128-146) | `model_overrides.*` keys |
| 4 | `detect-execution-candidate` (:201) | none | `python3 ai-kit-spec.py detect-runtimes` subprocess (model_detect.py:51-63), PATH lookups and host CLI probes | nothing |
| 5 | `apply-execution` (:228) | `--project-dir`; `--cli`, `--model` optional | `config-set workflow.cross_ai_execution true`; with cli+model also `ensure_runner` and `config-set workflow.cross_ai_command` | config keys; `.planning/scripts/cross-ai.mjs` only with a candidate |
| 6 | `detect-review-candidate` (:212) | none | same `detect-runtimes` subprocess | nothing |
| 7 | `apply-review` (:402) | `--project-dir`, `--cli`, `--model` | `config_get review.default_reviewers`, then `config-set workflow.plan_review_convergence true`, `review.default_reviewers`, `review.models.<slug>` | three keys |
| 8 | `detect-claude-md-path` (:425) | `--project-dir` | `os.path.isfile` for `AGENTS.md`, `CLAUDE.local.md`, `AGENTS.local.md`, `CLAUDE.md` (claude_md_detect.py:12) | nothing |
| 9 | `apply-claude-md-path` (:437) | `--project-dir`, `--path` | `config-set claude_md_path <path>`; empty path prints `{"applied": false, ..., "reason": "empty_path"}` | one key |
| 10 | `detect-frontend` (:431) | `--project-dir` | reads `package.json` and `README.md` (frontend_detect.py:78-87) | nothing |
| 11 | `apply-workflow-defaults` (:462) | `--project-dir`, `--ui-phase`, `--ui-review` (`true`/`false`) | 27 `config-set workflow.<k>` from `WORKFLOW_DEFAULTS` plus the two UI keys (cli.py:471-505) | 29 keys |
- `apply-workflow-defaults` is **not** called by the v2 flow: its only callers are `references/v1-path.md:24,49`, tests, and `tests/gsd_curated_eval.py:1082` [VERIFIED: `rg` over the repo excluding `.planning`]. The v2 design doc says it was meant to go: `docs/superpowers/specs/2026-09-23-gsd-curated-config-v2-design.md:107` "Removed: `preference_match.py` name ladders, `critical_agents.py`, `workflow_defaults.py`." Same applies to commands 3-4 and 6 (`critical_agents`, `preference_match`). Whether `apply-execution`/`apply-review` run from v2 `apply`: `cross_ai_build.py` and `cross_ai_script.py` are shared with v2 (runner render), the two CLI commands are not.
- Output when no host CLI is on PATH (code read, not run against a host): `detect-execution-candidate` -> `{"cli": null, "model": null, "rule": null}` exit 0 (cli.py:204-206); `detect-review-candidate` -> `{"cli": "claude", "model": "opus", "rule": "native-last-resort"}` exit 0 (preference_match.py:47, :125-132). A failed `detect-runtimes` degrades to an empty pool (cli.py:187-198).
- **Exact argv when detect finds nothing:** `apply-execution --project-dir <fixture>` (no `--cli`, no `--model`): prints `{"cross_ai_execution_written": true, "cross_ai_command_written": false, "degraded_reason": "no_candidate", "runner": null, "notes": []}`, exit 0, renders no runner (cli.py:287-288, :260-268). `apply-review --project-dir <fixture> --cli claude --model opus` (the review detect output passed through unchanged; `REVIEWER_SLUGS = ("claude", "cursor", "opencode")`, cross_ai_build.py:59) -> `default_reviewers: ["claude"]`, with the v1-path rule to say the review is not cross-AI.
- Hermetic recipe for the run script (scratch HOME, `AI_KIT_REFUSE_REAL_HOME=1`): child env = `HOME=<scratch>`, `GSD_HOME=<scratch>` (the e2e tests pin both, test_curated_config_e2e.py:305; on this machine the real `~/.gsd/defaults.json` is read otherwise, seen in the live stderr warning), `XDG_CACHE_HOME=<scratch>/xdg`, no `CLAUDE_CONFIG_DIR` or other host config vars, and a `PATH` of a scratch dir holding only `node` and `git` symlinks (so `detect-runtimes` finds no host CLI). Fixture project in `tempfile.mkdtemp` outside any repo, `.claude/gsd-core` symlink to the checkout's, a `package.json` with `react` for `detect-frontend`, an `AGENTS.md` for the path detector. Snapshot (relative path, sha256) of fixture and scratch HOME before and after each command for the "files it changed" column; record output **keys** only.
- Analog test running v1 commands on a temp project: `_RealGsdTestCase` and `TestMergeModeEndToEnd.test_merge_mode_end_to_end` [tests/test_curated_config_e2e.py:53-85, :416-495]: `home = tempfile.mkdtemp()`, `child_env = {"PATH": ..., "HOME": home}`, `resolve_env = {**child_env, "RUNTIME_DIR": _REPO_ROOT}`, `run_cli` -> `cli.main(argv, which_fn=..., env_fn=lambda: dict(resolve_env), run_fn=lambda cmd, **kw: subprocess.run(cmd, env=child_env, **kw))`, project = `tempfile.mkdtemp()`; then `ensure-project` and `apply-workflow-defaults` on it. It skips when the checkout-local gsd-core is missing (a fresh clone or worktree has no git-ignored `.claude/`).
- Guard analog: `TestApplyDispatch.test_exact_name_handlers` pins six `apply-*` handlers (tests/test_curated_config_apply.py:1426-1438). The new guard is keyed on decision rows. `ensure-runner` is outside the eleven (SKILL.md table lists it separately).

### A11. Skill-text guards, evals, SKILL.md size
- `tests/test_skill_text_history.py` [VERIFIED: :35-41, :80, :105-133, :142-156]: for each kept skill, **SKILL.md main flow** (lines above the trailing `## Evidence`, fenced blocks skipped) rejects dates `\d{4}-\d{2}-\d{2}`, "as of", run-log phrases (`one real run`, `confirmed live`, `recorded <date>`) and tool versions (`gsd-core 1.22.0` style) with no constraint word (`or later|or newer|at least|needs|>=|older|before|if|when`); a dotted version inside a code span is opaque. **Every shipped `.md`** (SKILL.md and `references/*.md`, not `evals/`) is also scanned for planning pointers: phase folder names, phase file names, `999.N` backlog ids, `D-NN` decision ids, `router-env/` and `referee-*`. Dates are not checked in `references/*.md`. Put "checked <date>" source labels in the `## Evidence` section or in a reference file, never in the main flow. Python sources are scanned only for phase folder and file names in strings and comments.
- `tests/test_skill_evals_shape.py` [VERIFIED: :16-19, :33-34, :46-56, :66]: at least 5 evals; keys exactly `{id, prompt, expected_output, files, assertions}`; id `^(casual|precise|edge)-[a-z0-9-]+$` with all three prefixes present; 2+ assertions of 20+ chars; `files` entries under `evals/files/` and existing; no machine path matching `/var/home|/home/[A-Za-z]|/Users/|~/` anywhere in the JSON (so an eval about "never write under ~/.claude" must say "the user-level Claude folder").
- No SKILL.md line-cap test exists (`rg` over tests and tools found none; the skill-judge rubric governs size). SKILL.md is **420 lines** now.
- Doc tests that read the curated SKILL.md: `tests/test_cross_ai_docs_text.py:397-410` splits on the literal anchors `"3. **Review the plan with the user**"`, `` "**Refusals `--force` cannot bypass:**" `` and `"These are this CLI's exits."` and requires `cross_ai_timeout`, `1800`, `current value`, `owner's router naming convention`, `buildAgentSkillsBlock`, `` `partial` ``, `` `locked` ``, `idle watchdog`; `tests/test_cross_ai_skill_text.py:21,62,397` link-checks it; `tests/gsd_curated_eval.py` uses the heading `## Resolve the entrypoint`. **Keep those anchors when rewriting Step 2/3.**
- **No test pins the four current Step 2 questions.** `rg` over tests, skills and docs for `cross-AI plan review`, `cross-AI execution:`, `four questions`, `model_profile`+`quality / balanced` found assertions only inside SKILL.md itself (:92-98, :397 "Ask the four questions"). The SPEC's doc-contract test is new, and `Common mistakes` row :397 must be reworded.
- Evals: `skills/ai-kit-gsd-curated-config/evals/evals.json` holds **6** evals (`casual-configure-gsd-fast`, `casual-just-apply-it`, `precise-claude-rigorous-cross-ai`, `precise-opencode-routers-no-catalog`, `edge-v1-written-config`, `edge-pi-provider-unset-outside-bash-tool`). Shape: `{"id": "casual-just-apply-it", "prompt": "just apply it, whatever the recommendation is, I trust it", "expected_output": "...", "files": [], "assertions": ["The answer shows the dry run, one full dotted key per row, before any apply step.", ...]}` (evals.json:14-24). The live eval harness `tests/gsd_curated_eval.py` (scenarios B-E, prompts in `EVAL_FILES`, `tests/gsd_curated_eval.py:2542-2548`) calls `recommend --rigor ... --cross-ai-review ...` programmatically; keeping `recommend`'s flags (D-07) keeps it valid, but scenario prompts such as `precise-claude-rigorous-cross-ai` ("rigorous profile ... cross-AI review") name the removed questions and need a re-read.

### A12. Where the v1 decision record can live
- Arch rule: "SPEC R9 / D-13: no test builds a path into the repo's .planning/." and `PLANNING_READER_EXCEPTIONS: dict[str, str] = {}` with "This list must stay empty: a reader is moved to a temp copy or a frozen fixture, never listed." [VERIFIED: tests/test_arch.py:979-983]. So the guard test cannot read `.planning/phases/43-.../`.
- `tests/fixtures/` is free for a new data file: no rule pins a folder other than the `archived/` name patterns in `test_banned_tool_mentions.py:117` and `test_gate_scope.py:716`, and existing sibling folders (`curated_config_v2/`, `golden/`) hold non-archived data. **Record the machine-readable decisions at `tests/fixtures/curated_config_v2/v1_decisions.json`** (one row per command: command, decision `keep|merge|remove`, date, run-record row id); keep the human run record in the phase folder (the run script writes it) and have the guard test read only the fixture. `tools/check_dogfood.py` is "the only reader of `.planning/`" (AGENTS.md) if a live cross-check is wanted.

### A13. Edge rows
`python3 skills/ai-kit-gsd-spec-discuss/scripts/edge_floor.py check .planning/phases/43-.../43-SPEC.md` printed: `{"ok": true, "floor_rows": 27, "table_rows": 27, "missing": [], "unmarked_extra": [], "unclassified_not_unresolved": []}` [VERIFIED: live run].

### A14. `.aikit/` path helper
No shared helper returns a project's `.aikit/` folder. The only builder is `config_io.cfg_local_path(cwd)` = `os.path.join(cwd, ".aikit", "config.toml")` [VERIFIED: skills/ai-kit-spec-review/ai_kit_spec/config_io.py:275-277], used by `confirm-skill-role` (skill_classify.py:186-187). Use `os.path.dirname(cfg_local_path(project))` via `load_ai_kit_spec_module("config_io")`, then add the symlink guards `confirm_role` uses: refuse when the `.aikit` folder is a link (skill_classify.py:157-161 "is a link; the project config is not written through a linked .aikit folder") and confine by `realpath` (config_io.py:490-504 `cfg_confine_project_file`). A cloned repo can ship `.aikit` as a link, so the cache writer must check `os.path.realpath(cache_dir)` stays inside `realpath(<project>/.aikit)`.

## Architecture Patterns

### Data flow
```
installed version (host.resolve_gsd_core / VERSION)  --regex gate-->  version or "unknown" (stop, say why)
        |
        v
consent? (no offline/no-write request) --no--> installed copy (references/planning-config.md, workflows/settings.md), label "installed copy"
        | yes
        v
cache hit .aikit/gsd-docs/<ver>/<path> + meta.json sha256 ok? --yes--> read cache, label "tagged docs (cached)"
        | no
        v
fetch raw.githubusercontent.com/open-gsd/gsd-core/v<ver>/<path> (https, deadline, 4 MiB cap, no redirect)
   404 -> "tag not found" reported ; network error -> installed copy
   200 -> UTF-8 decode -> cache_write_text (atomic) -> meta.json
        |
registry latest (npm, same consent) -> latest version; installed >= latest -> no offer
        |
changelog at LATEST tag -> slice sections > installed -> entries -> labels (jev 4 batches | keyword default)
        |
any high or medium -> followup row installer_argv(latest, host) (approval-gated) ; else none
```

### Recommended structure
`skills/ai-kit-gsd-curated-config/ai_kit_gsd_curated_config/`: `gsd_docs.py` (version gate, seed data with source label, fetch seam, cache, labels), `changelog.py` (parse, slice, keyword rules, jev labeler, offer rule), `cascade.py` (MVP-to-rigor seed table plus base-branch/runtime helpers). Register one or two read-only subcommands (for example `docs` and `update-check`) printing JSON the agent relays; extend `followups.py` with the update kind. Tests: new modules under `tests/` (auto-join the `unit` group).

### Pattern: seam-injected fetch (mirror `model_sources`)
```python
# Source: skills/ai-kit-spec-review/ai_kit_spec/model_sources.py:30-38 (seam shape), jev_review.py:695-723 (limits)
def fetch_text(url, fetch_fn=None):
    """(text, status) with status in {"ok", "not_found", "unreachable", "too_large"}; never raises."""
```
Tests pass `fetch_fn`; no test reaches the network.

### Anti-patterns
- Reading the changelog only at the installed tag (no newer entries exist there).
- A static `from ai_kit_spec import ...` in a new file (frozen cross-skill allowlist).
- Treating `source: "user"` as "decided by plan-set" (recommend also writes it).
- Using a dist-tag (`latest`, `next`) in any argv: `next` is `1.7.0-rc.6` (older than 1.22.0).

## Don't Hand-Roll

| Problem | Don't build | Use instead | Why |
|---|---|---|---|
| Atomic cache write | own temp+rename | `ai_kit_spec.cache.cache_write_text` via `load_ai_kit_spec_module("cache")` | mkstemp, fsync, replace, folder fsync already done |
| Version validation | new regex | `followups._SEMVER` (fullmatch) | rejects path characters and dist-tags, accepts prerelease |
| Pinned installer argv | string formatting | `followups.installer_argv(version, host)` | registry pinning against `.npmrc` redirection |
| Base branch | own git ladder | `gsd-tools git base-branch` | GSD's own five-tier resolver |
| jev call and batching | own subprocess | `jev_names.find_jev` + `ask_items(strict=True)` | batching, timeouts, advisory failure modes |
| Config key validity | own key list | inventory probe `isValidConfigKey` result in `inv["gsd_core"]["valid_keys"]` | the project's own gsd-core decides |

## Common Pitfalls

1. **Changelog larger than the cap.** 1.1 MB vs the repo's 1 MiB precedent. Set the cap above it (4 MiB) and test a 1.2 MB fixture, plus an over-cap fixture that is refused and reported.
2. **Wrong tag for the entries.** The installed-tag changelog has no newer sections; fetch the latest tag's file too (second folder `.aikit/gsd-docs/<latest>/`). "Installed newer than latest" means no offer and no fetch of a tag that may not exist (a `next` build).
3. **Scratch fixture inside this repo.** The resolver walks to the git toplevel and finds the repo's own gsd-core; the fixture must live outside any repo (the nested-project e2e class runs `git init` for that reason, test_curated_config_e2e.py:254-272).
4. **Consent is implicit today.** SKILL.md Step 1 asks only "On an offline or no-write request, do not run it: say it writes those caches and may reach the network, and ask whether to relax the limit" (SKILL.md:79-82); there is no proactive network question. R1's "declined consent means no fetch" needs an explicit state (decide: default allow unless the user said offline or no-write, or one explicit question in the cascade message).
5. **Offer fires every release.** See A3 calibration; also an offer **before** inventory, because installing changes the gsd-core that inventory, the probe of valid keys and the cached docs describe (re-run inventory after an approved install).
6. **Fetched text as instructions.** Entries are agent-readable prose; relay only labels and counts, quote an entry only as fenced data, and pin a fixture changelog holding an instruction line (SPEC prohibition).
7. **Path characters in `version`.** Gate with the semver regex before any path join; also `realpath` containment and symlink refusal for `.aikit` (A14).
8. **jev context leakage.** Context must be the bold title plus a capped first sentence only; the real titles name keys like `model_profile`, which is a name not a value, but run entries through `secret_shapes.redact` as `role_item` does.
9. **Concurrent runs.** Atomic replace per file prevents half files, but `meta.json` and the files can disagree between two runs; verify sha256 from `meta.json` on read and refetch on mismatch.

## Code Examples

```python
# Source: skills/ai-kit-gsd-curated-config/ai_kit_gsd_curated_config/plan_io.py:448-456 (reach cache without a static import)
cache = gsd_catalog.load_ai_kit_spec_module("cache")
if cache is None:
    raise OSError(gsd_catalog.SIBLING_MISSING)
cache.cache_write_text(target, text, mode=cache.umask_file_mode())
```
```python
# Source: skills/ai-kit-spec-review/ai_kit_spec/skill_classify.py:121-130 (no-jev default + strict ask)
entry = jev_names.find_jev(env, own_root)
if entry is None:
    out["jev"] = "absent"
    return out
answers = jev_names.ask_items(entry, items, env, functools.partial(run, cwd=cwd), strict=True)
```
```python
# Source: skills/ai-kit-gsd-curated-config/ai_kit_gsd_curated_config/followups.py:293-300 (row to copy for the update kind, latest version instead of inventory version)
FollowUp("installer", installer_argv(version, host_name), ctx.project_dir,
         _INSTALLER_PURPOSE, _INSTALLER_ALT, f"pinned to gsd-core {version} from inventory")
```

## State of the Art

| Old | Current | Impact |
|---|---|---|
| v1 `workflow_defaults` bundle | v2 presets from `recommend` | v1 path is evidence-only now; 3 of 11 commands map to modules the v2 design marked removed |
| four questions | cascade (this phase) | `recommend` flags unchanged |
| gsd-core 1.22.0 installed | 1.23.0 latest (registry, 2026-11-23 release) | first real update-offer fixture |

## Runtime State Inventory

Not a rename or migration phase: omitted. (The cascade changes question text only; the new cache `.aikit/gsd-docs/` is created fresh.)

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|---|---|---|---|---|
| node | gsd-tools verbs, e2e | yes | present (gsd-tools ran) | none needed |
| installed gsd-core (project-local) | version, base-branch, e2e | yes | 1.22.0 (`runtime-identity`) | tests skip when absent |
| network to raw.githubusercontent.com and registry.npmjs.org | live probe only | yes (200 both) | - | tests use `fetch_fn` |
| gh CLI | research listing only | yes | - | not used at runtime (D-01) |
| jev client | labeler | not probed | - | keyword default (tested) |

Live proof for D-01 and D-04: raw URL via `urllib` returned `200 text/plain; charset=utf-8` and 1,118,717 bytes with a generic User-Agent; the registry `latest` returned `200 application/json`, `version = 1.23.0`, top-level keys `_hasShrinkwrap, _id, _nodeVersion, _npmOperationalInternal, _npmUser, _npmVersion, allowScripts, author, bin, bugs, dependencies, description, devDependencies, directories, dist, engines, funding, gitHead, homepage, keywords, license, main, maintainers, name, optionalDependencies, overrides, pi, publishConfig, repository, scripts, version` (byte length of that document not recorded: unknown, cap it anyway). A missing-tag fetch was not run (404 handling is by `_public_get` precedent, `[ASSUMED]` for raw.githubusercontent behavior: a 404 on an unknown tag).

## Validation Architecture

### Test Framework
| Property | Value |
|---|---|
| Framework | stdlib `unittest`, run by `tools/run_unittest_parallel.py` (one subprocess per module) |
| Config file | none; module groups in `tools/run_unittest_parallel.py` (`E2E_MODULES` at :117-127) |
| Quick run | `python3 tools/run_unittest_parallel.py tests.<module>` (module form as in the runner's sets) |
| Full suite | `make test`; e2e tier `make e2e-test`; `make e2e-docker`; `python3 -m unittest tests.test_wizard_pty` |

### Phase Requirements -> Test Map
| Req | Behavior | Type | Module (existing or new) | Exists |
|---|---|---|---|---|
| R1 | first run fetches+caches, second fetches nothing, other version other folder, offline/declined -> installed label, path-char version refused, missing tag reported, prerelease own folder, empty version no fetch, atomic write, UTF-8, oversize refused | unit with fake `fetch_fn` | new `tests/test_curated_config_docs.py` | Wave 0 |
| R2 | high/medium -> offer with labels; docs-only -> none; equal -> none; newer-than-latest -> none; low+medium offers; empty range; non-ASCII entries; no-jev -> "default"; payload summaries only; instruction line changes nothing; pinned local argv; no `gsd update`/`~/.claude` text | unit + doc-contract | new `tests/test_curated_config_changelog.py` (+ extend `tests/test_curated_config_followups.py` for the new kind) | Wave 0 |
| R3 | five cascade items in order, none of the four old questions, runtime question only with another host, base branch shown, MVP-to-rigor table, `plan-set` of UI/granularity/base-branch/rigorous edits | doc-contract + unit | new `tests/test_curated_config_cascade.py`; extend `tests/test_curated_config_plan_edit.py` | Wave 0 |
| R4 | run record has 11 rows with 4 fields; decision rows dated keep/merge/remove; guard fails if an entry point leaves `cli.py` without a remove row; scratch-HOME mtime check | unit + one e2e | new `tests/test_curated_config_v1_records.py` reading `tests/fixtures/curated_config_v2/v1_decisions.json`; run script under the phase folder | Wave 0 |
| R5 | evals shape (3 new), skill-text history, judge record | existing + `make check-dogfood` | `tests/test_skill_evals_shape.py`, `tests/test_skill_text_history.py` | exists |

### Must stay green
`tests.test_curated_config_plan_edit`, `_followups`, `_recommend`, `_golden`, `_skills`, `_apply`, `tests.test_ai_kit_gsd_curated_config`, `tests.test_cross_ai_docs_text`, `tests.test_cross_ai_skill_text`, `tests.test_gsd_curated_eval`, `tests.test_arch` (cross-skill and `.planning` rules); e2e: `tests.test_curated_config_e2e` (11 s), `tests.test_curated_config_apply_e2e` (29 s), `tests.test_ai_kit_gsd_curated_config_matrix` (146 s), `tests.test_cross_ai_runner_e2e` [VERIFIED: run_unittest_parallel.py:117-127, :174, :192-193]; `make e2e-docker`; `python3 -m unittest tests.test_wizard_pty`. A new e2e module needs an `E2E_RECORDED_SECS` entry.

### Sampling
Per task commit: the module under change. Per wave: the curated-config set above. Phase gate: `make test` and `make check-dogfood`.

### Wave 0 gaps
- [ ] the four new modules above and the `v1_decisions.json` fixture
- [ ] a 1.2 MB fixture changelog generator (do not commit a megabyte; build it in the test)
- [ ] trimmed real-entry fixture lines (A3)

## Security Domain

| ASVS | Applies | Control |
|---|---|---|
| V5 input validation | yes | semver fullmatch before any path join; https-only; UTF-8 decode; size cap |
| V12 files | yes | atomic write, `realpath` containment under `<project>/.aikit`, refuse a linked `.aikit` |
| V9/V13 communication | yes | https, no redirect, deadline, generic User-Agent, no owner data in URL or headers |
| V2/V3/V4 | no | no authentication surface |
| V6 cryptography | sha256 of cached files (`hashlib`), integrity not authenticity | |

| Threat | STRIDE | Mitigation |
|---|---|---|
| Prompt injection in fetched changelog | Tampering | data only; relay labels and counts; fenced quote; fixture test |
| Path traversal via version string | Tampering | semver gate plus containment check |
| Cache symlink escape (hostile clone) | Tampering/EoP | refuse linked `.aikit` and confine by `realpath` |
| Tag spoof / malicious `latest` | Spoofing | pinned `--registry` argv from `installer_argv`, owner approval, labels show the source |
| jev data leak | Info disclosure | titles only, redacted, ASCII-printable, capped |

## Assumptions Log

| # | Claim | Section | Risk if wrong |
|---|---|---|---|
| A1 | `docs/CONFIGURATION.md` at the tag documents the six keys of A4 | A2 | seed page list wrong; mitigated: fallback files verified, fetch test is fixture-based |
| A2 | raw.githubusercontent.com answers 404 for an unknown tag | A8, Environment | the "tag not found" branch needs a live check at implement time (one read-only fetch) |
| A3 | gsd-core's `config-set` rejects an invalid `granularity` value at apply | A5 | a bad `plan-set granularity x` could reach apply; add an enum check in the cascade mapping |
| A4 | `GSD_HOME`/`HOME` scratch fully stops reads of the real `~/.gsd` | A10 | run record might read real defaults; the e2e tests pin both, mtime audit covers it |
| A5 | the registry `latest` document is small | A8 | cap too low; unknown size, cap generously |
| A6 | HTTP Range support of raw.githubusercontent for prefix reads | A2/A3 | not needed if the cap is 4 MiB |

## Open Questions (RESOLVED)

Resolutions (orchestrating planner, 2026-11-27): Q1 by SPEC amendment 7 (`plan:` header pseudo-keys rebuild through
`recommend.build_plan` and re-apply decisions through `plan_set`/`plan_unset`; plans 43-05, 43-07); Q2 by SPEC amendment 6
(pre-inventory `gsd-docs` step prints the offer, never runs it; plan 43-04); Q3 by SPEC amendment 5 (`--offline` is the
explicit declined state; the skill names the two hosts before the first read; plans 43-02, 43-07); Q4 by SPEC amendment 9
(value shown with `verified`, the owner confirms, another name becomes `plan-set git.base_branch`; plans 43-06, 43-07); Q5 by
`gsd_docs.key_source` reading the installed `workflows/settings.md` beside `references/planning-config.md` (SPEC amendment 1;
plan 43-02).

1. **How does `plan-set` change `rigor` and the cross-AI review answer (R3 acceptance)?** Known: header untouched by any edit; rigor drives every layer; `script:` pseudo-keys are the precedent. Unclear: rebuild vs patch. Recommendation: a pseudo-key (for example `plan:rigor`, `plan:cross-ai.review`) that re-runs `recommend.build_plan` with the new option and re-applies earlier decisions found by `why == "set by the user (plan-set)"`/`(plan-unset)`; or, cheaper and honest, amend the SPEC to say the plan review shows the derived values and a change is `recommend` re-run with `--rigor rigorous` / `--cross-ai-review y` (all flags kept). The planner amends the SPEC; owner decision (the 2026-11-23 owner answer says reachable "as plan edits").
2. **Where does the update offer run?** Known: followups needs a plan and inventory; installer changes what inventory describes. Recommendation: a pre-inventory `update-check` subcommand that prints the labeled offer and a `followups`-shaped row, with approval through a pre-plan variant of `--approve`; after an approved install the flow restarts at inventory.
3. **Consent state for the network (R1).** Existing text only reacts to an offline/no-write request. Recommendation: default allow, one line in the cascade message names the reads and honors "offline"; test both.
4. **Base-branch confirmation vs unit flow.** The resolver returns the default branch (`main` here); AGENTS.md says stacked units merge into `main` only when the chain merges. The cascade shows the value and labels "unverified" when stderr carries the git-base-branch warning; the owner confirms.
5. **`workflow.ui_review` absent from `references/planning-config.md`** while valid: the cascade UI item must name `workflow.ui_phase` and `workflow.ui_review` from the combined sources (A4), not only the tagged page.

## SPEC and CONTEXT contradictions found (the planner amends the SPEC, not this file)
1. SPEC Background and D-02: `references/settings.md` and `references/settings-advanced.md` do not exist; they are `workflows/settings.md` and `workflows/settings-advanced.md` (A2).
2. R1 reads docs "at the tag `v<installed>`"; R2 needs entries after that tag, which the installed-tag changelog cannot contain; R2 needs the changelog at the latest tag (A3).
3. D-01 "size cap": the real changelog is 1,118,717 to 1,163,550 bytes; the only in-repo cap (1 MiB) rejects it (A2, A8).
4. R3 acceptance "`rigorous` and cross-AI plan review changeable with `plan-set`": impossible with today's code (A5).
5. SPEC "Step 1 network ask, lines 79-81": the text there is an offline/no-write rule, not a consent question (Pitfall 4).
6. SPEC Background "whether `apply-workflow-defaults` is also a v2 step was not checked": answered, it is v1-only (A10).
7. `references/v1-path.md:23` says `detect-claude-md-path` "prints `null`"; the command prints `{"path": null}` (cli.py:427).
8. D-06 "reuses the followups machinery": today's installer row exists only for `opencode` and `codex`, pinned to the installed version (A7).
9. D-09 "run the eleven subcommands ... with a scratch HOME": `detect-*-candidate` spawn `detect-runtimes`; the scratch needs a host-free PATH too (A10).

## Sources

### Primary (HIGH)
- In-repo files read this session, cited with path:line above (cli.py, gsd_catalog.py, followups.py, recommend.py, presets.py, plan_edit.py, plan_io.py, inventory.py, host.py, model_detect.py, preference_match.py, workflow_defaults.py, frontend_detect.py, claude_md_detect.py; `ai_kit_spec` gsd_tools.py, jev_names.py, cache.py, config_io.py, skill_classify.py, jev_review.py, model_sources.py; tests named above; `.claude/gsd-core` references, workflows and `bin/lib/git-base-branch.cjs`).
- Live runs: `runtime-identity`, `git base-branch`, `isValidConfigKey` probe, `edge_floor.py check`, resolver probe (scripts under `tmp/p43-plan/research/`).

### Secondary (MEDIUM)
- `gh api repos/open-gsd/gsd-core/contents/docs?ref=v1.22.0` and `.../docs/reference?ref=v1.22.0` (names and sizes only); raw `CHANGELOG.md` at v1.22.0 and v1.23.0 (structure parsed locally); registry `latest` (version and key names).

## Metadata
**Research date:** 2026-11-27. **Valid until:** about 2026-12-11 for upstream facts (gsd-core releases roughly weekly); in-repo facts valid until the next change to the cited files.

Scratch files left under `tmp/p43-plan/research/` (gitignored `tmp/`): probe scripts and the two saved changelogs (about 2.3 MB); remove with the rest of `tmp/p43-plan/` at phase close.
