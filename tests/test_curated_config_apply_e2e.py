"""E2E tier: real node apply through checkout-local gsd-core under a scratch HOME/GSD_HOME.

Skips when node or `.claude/gsd-core/bin/gsd-tools.cjs` is missing or gsd-core is not on a
release at or above the oldest verified line (`GSD_CORE_MIN_VERSION`).
"""
from __future__ import annotations

import contextlib
import hashlib
import io
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
from collections.abc import Callable
from datetime import UTC, datetime

sys.path.insert(
    0,
    os.path.join(os.path.dirname(__file__), "..", "skills", "ai-kit-gsd-curated-config"),
)
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "skills", "ai-kit-spec-review"))

from ai_kit_gsd_curated_config import apply as apply_mod
from ai_kit_gsd_curated_config import (
    cli,
    config_backup,
    cross_ai_script,
    followups,
    host,
    plan_io,
    presets,
    recommend,
    roles,
)
from ai_kit_spec import gsd_tools

from tests.test_curated_config_apply import (
    _config_set_keys,
    _decide_all_choices,
    _fixed_now,
    _scratch_env,
    _strict_encode,
    _tables_fake,
    scratch_inventory,
)
from tests.test_curated_config_e2e import REPO_ROOT, _real_node_executable, _RealGsdTestCase
from tests.test_curated_config_golden import load_fixture
from tests.test_curated_config_inventory import seed_cache
from tests.test_curated_config_plan_edit import _run_plan_set
from tests.test_curated_config_recommend import run_recommend
from tests.test_curated_config_skills import add_plugin, add_skill

# The gsd-core lines whose live behavior this repo's real-node tests verified. The checkout-local
# install is gitignored and shared by every worktree, so its version is a fact of the moment, not
# of a plan (19 SPEC R-7): 1.16.0 was verified when these tests were written, and 1.17.0 when the
# shared install moved under them - the curated-config-relevant tables (`MODEL_PROFILES`,
# `AGENT_TO_PHASE_TYPE`, `config-new-project`'s key copying) were byte-equivalent between the two
# when checked once on 2026-10-17; tests.test_ai_kit_gsd_curated_config_matrix re-checks only the
# installed tables' key parity. 1.20.0 was checked on 2026-11-06 (quick task 261106-n8k): both
# tables value-equal to the 1.16.0 fixture (35 agents), this module plus the matrix 0 skipped.
# 1.22.0 (2026-11-22) resolves a Claude agent under `omit` to its tier alias, not an empty model;
# the matrix's control 1 and `TestP2ApplyRemovesOmit` follow it.
# Rule (owner, 2026-11-06): any release at or above the oldest verified line runs, so a gsd-core
# upgrade runs the guard and a real incompatibility fails it instead of skipping it. An older or
# unparsable version still skips with a named reason.
GSD_CORE_MIN_VERSION = (1, 16, 0)
GSD_CORE_MIN_TEXT = ".".join(str(part) for part in GSD_CORE_MIN_VERSION)


def gsd_core_line_supported(version: str | None) -> bool:
    """Whether `version` (`X.Y.Z`, an optional `-pre` suffix) is at or above the oldest verified
    gsd-core line."""
    core = (version or "").split("-", 1)[0].split(".")
    if len(core) != 3 or not all(part.isdigit() for part in core):
        return False
    return tuple(int(part) for part in core) >= GSD_CORE_MIN_VERSION


def _sha256(path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        digest.update(handle.read())
    return digest.hexdigest()


def _seed_home(home: str) -> None:
    add_plugin(
        home,
        "ponytail",
        "ponytail",
        [
            "ponytail",
            "ponytail-audit",
            "ponytail-debt",
            "ponytail-review",
            "ponytail-gain",
            "ponytail-help",
        ],
    )
    # An ai-kit install tree (two marker skills) the claude link escapes into.
    ai_kit_skills = os.path.join(home, ".local", "share", "ai-kit", "skills")
    os.makedirs(ai_kit_skills, exist_ok=True)
    add_skill(ai_kit_skills, "react-dev", "React patterns")
    add_skill(ai_kit_skills, "ai-kit-gsd-curated-config")
    add_skill(ai_kit_skills, "ai-kit-spec-review")
    claude_skills = os.path.join(home, ".claude", "skills")
    os.makedirs(claude_skills, exist_ok=True)
    os.symlink(
        os.path.join(ai_kit_skills, "react-dev"),
        os.path.join(claude_skills, "react-dev"),
    )


def _real_run(child_env: dict):
    def run(cmd, **kw):
        call_env = kw.pop("env", None) or {}
        return subprocess.run(cmd, env={**child_env, **call_env}, **kw)

    return run


_AGENT_TEXT = (
    "---\nname: gsd-executor\ndescription: synthetic agent for the effort sync test\n"
    "effort: high\n---\n\nSynthetic body.\n"
)


def _git(env: dict, *args: str) -> None:
    subprocess.run(["git", *args], check=True, capture_output=True, text=True, env=env)


class _ConfigSetWrapper:
    def __init__(self, inner, *, fail_nth: int | None = None):
        self.argv_log: list[list[str]] = []
        self._inner = inner
        self._fail_nth = fail_nth
        self._set_calls = 0

    def __call__(self, cmd, **kw):
        row = [str(part) for part in cmd]
        self.argv_log.append(row)
        if (
            self._fail_nth is not None
            and len(row) >= 5
            and row[2] == "query"
            and row[3] == "config-set"
        ):
            self._set_calls += 1
            if self._set_calls == self._fail_nth:
                return subprocess.CompletedProcess(cmd, 1, "", "injected fail")
        return self._inner(cmd, **kw)


def _direct_apply(
    plan_path: str,
    inv_path: str,
    project: str,
    resolve_env: dict,
    node_bin: str,
    run_fn,
    *,
    now_fn=None,
) -> tuple[int, dict]:
    plan, _err = plan_io.load_plan(plan_path)
    inv, _inv_err = plan_io.load_inventory(inv_path)
    assert plan is not None and inv is not None
    inputs = apply_mod.Inputs(plan, plan_path, inv, inv_path, project)
    deps = apply_mod.ApplyDeps(
        lambda name: node_bin if name == "node" else None,
        run_fn,
        lambda: dict(resolve_env),
        now_fn=now_fn or (lambda: datetime.now(UTC)),
    )
    return apply_mod.run_apply(inputs, deps, _strict_encode())


def _gsd16_or_skip(test_case: unittest.TestCase) -> str:
    node_bin = _real_node_executable()
    tools = REPO_ROOT / ".claude" / "gsd-core" / "bin" / "gsd-tools.cjs"
    if node_bin is None or not tools.is_file():
        test_case.skipTest("no node or checkout-local gsd-tools.cjs")
    version = gsd_tools.gsd_core_version(str(tools))
    if not gsd_core_line_supported(version):
        test_case.skipTest(
            f"checkout-local gsd-core is {version}; need {GSD_CORE_MIN_TEXT} or newer"
        )
    return node_bin


def _golden_bundle(
    scratch: str,
    *,
    with_planning: bool = True,
    host_name: str = "claude",
    profile: str = "adaptive",
    rigor: str = "standard",
    defaults: dict | None = None,
    pre_inventory: Callable[[str, dict], None] | None = None,
) -> dict:
    """One scratch project, seeded home and cache, decided plan and the envs that apply
    against it. `profile`/`rigor` pick the combination; `defaults` is written as
    `<gsd_home>/.gsd/defaults.json` before anything else runs (the Phase 19 poison, D-08);
    `pre_inventory(project, resolve_env)` runs after the project and home exist and before
    the inventory, so a caller can create the config with the real gsd-tools (P2, D-09).
    Existing callers keep their behavior through the defaults."""
    project = os.path.join(scratch, "project")
    home = os.path.join(scratch, "home")
    gsd_home = os.path.join(scratch, "gsd_home")
    xdg = os.path.join(scratch, "xdg")
    os.makedirs(project)
    _seed_home(home)
    if defaults is not None:
        os.makedirs(os.path.join(gsd_home, ".gsd"), exist_ok=True)
        with open(os.path.join(gsd_home, ".gsd", "defaults.json"), "w", encoding="utf-8") as fh:
            json.dump(defaults, fh)
    config_path = os.path.join(project, ".planning", "config.json")
    if with_planning:
        os.makedirs(os.path.join(project, ".planning"), exist_ok=True)
        with open(config_path, "w", encoding="utf-8") as handle:
            handle.write('{\n    "model_profile": "balanced"\n}\n')
    with open(os.path.join(project, "AGENTS.md"), "w", encoding="utf-8") as handle:
        handle.write("# agents\n")
    with open(os.path.join(project, "package.json"), "w", encoding="utf-8") as handle:
        json.dump({"dependencies": {"react": "19.0.0"}}, handle)
    seed_cache(xdg, load_fixture("runtimes.json"), load_fixture("model-catalog.json"))
    env = _scratch_env(home, gsd_home, xdg)
    if host_name == "pi":
        from tests.test_curated_config_golden import SEEDED_PI_PROVIDER

        # pi exports its session provider to bash; seeded runtimes include the Sonnet model.
        env["PI_PROVIDER"] = SEEDED_PI_PROVIDER
    resolve_env = {**env, "RUNTIME_DIR": str(REPO_ROOT)}
    child_env = dict(env)
    if pre_inventory is not None:
        pre_inventory(project, resolve_env)
    fake = _tables_fake(config_path, home)
    inv_path = os.path.join(scratch, "inv.json")
    inv = scratch_inventory(project, resolve_env, fake, inv_path, host_name=host_name)
    inv["existing_config"]["path"] = config_path
    with open(inv_path, "w", encoding="utf-8") as handle:
        handle.write(plan_io.canonical_json(inv))
    plan_path = os.path.join(scratch, "plan.json")
    code, _plan, raw, err = run_recommend(inv, "--profile", profile, "--rigor", rigor)
    if code != 0 or raw is None:
        raise AssertionError(err)
    with open(plan_path, "wb") as handle:
        handle.write(raw)
    _decide_all_choices(plan_path, inv_path)
    return {
        "project": project,
        "resolve_env": resolve_env,
        "child_env": child_env,
        "config_path": config_path,
        "inv_path": inv_path,
        "plan_path": plan_path,
        "gsd_home": gsd_home,
        "home": home,
    }


def _real_apply(plan_path, inv_path, project, resolve_env, child_env, node_bin):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = cli.main(
            [
                "apply",
                "--plan",
                plan_path,
                "--inventory",
                inv_path,
                "--project-dir",
                project,
            ],
            which_fn=lambda name: node_bin if name == "node" else None,
            env_fn=lambda: dict(resolve_env),
            run_fn=_real_run(child_env),
        )
    parsed = json.loads(out.getvalue()) if out.getvalue().strip() else None
    return code, parsed, out.getvalue(), err.getvalue()


class TestRealTwoDirectoryEffortSync(_RealGsdTestCase):
    """A linked worktree whose main checkout also holds agents: the follow-up block syncs both
    with the real gsd-tools, and the stale report reads its real dry run."""

    def test_linked_worktree_syncs_both_agents_dirs_and_reports_stale(self):
        node_bin = _gsd16_or_skip(self)
        if shutil.which("git", path=self.child_env["PATH"]) is None:
            self.skipTest("no git on PATH")
        scratch = tempfile.mkdtemp(prefix="aikit-wt-")
        self.addCleanup(shutil.rmtree, scratch, ignore_errors=True)
        main = os.path.join(scratch, "main checkout")
        wt = os.path.join(scratch, "wt")
        env = dict(self.child_env)
        _git(env, "init", "-q", main)
        _git(env, "-C", main, "-c", "user.name=ai-kit-test", "-c",
             "user.email=ai-kit-test@example.invalid", "-c", "commit.gpgsign=false",
             "commit", "--allow-empty", "-q", "-m", "init")
        _git(env, "-C", main, "worktree", "add", "-q", "-b", "aikit-effort-wt", wt)
        os.makedirs(os.path.join(wt, ".planning"))
        config = os.path.join(wt, ".planning", "config.json")
        with open(config, "w", encoding="utf-8") as handle:
            json.dump({"effort": {"agent_overrides": {"gsd-executor": "medium"}}}, handle)
        os.makedirs(os.path.join(wt, ".claude"))
        os.symlink(str(REPO_ROOT / ".claude" / "gsd-core"),
                   os.path.join(wt, ".claude", "gsd-core"))
        agents = [os.path.join(root, ".claude", "agents", "gsd-executor.md")
                  for root in (wt, main)]
        home_agent = os.path.join(env["HOME"], ".claude", "agents", "gsd-executor.md")
        for path in [*agents, home_agent]:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w", encoding="utf-8") as handle:
                handle.write(_AGENT_TEXT)
        with open(home_agent, "rb") as handle:
            before = (os.stat(home_agent).st_mtime_ns, handle.read())

        def which(name, **_kw):
            return node_bin if name == "node" else None

        deps = host.InventoryDeps(which, _real_run(env), lambda: dict(env))
        ctx = followups.FollowupCtx(os.path.join(scratch, "plan.json"),
                                    os.path.join(scratch, "inventory.json"), wt, deps)
        plan = {"host": "claude", "entries": [{"key": "effort.agent_overrides.gsd-executor",
                 "op": "set", "value": "medium", "existing": "high"}]}
        inv = {"host": "claude", "existing_config": {"path": config}}
        block = followups.build_followups(plan, inv, ctx)
        rows = block["required"]
        self.assertEqual([row["id"] for row in rows], ["effort_sync", "effort_sync"])
        self.assertEqual(
            [os.path.realpath(r["argv"][r["argv"].index("--config-dir") + 1]) for r in rows],
            [os.path.realpath(os.path.join(root, ".claude")) for root in (wt, main)],
        )
        for row, agent in zip(rows, agents, strict=True):
            self.assertIn("1 change(s)", row["detail"])
            dry = ["--dry-run" if part == "--apply" else part for part in row["argv"]]
            changes = followups.effort_dry_run_changes(dry, deps.run_fn, dict(env))
            self.assertIsNotNone(changes)
            assert changes is not None
            self.assertEqual(len(changes), 1)
            self.assertEqual(os.path.realpath(changes[0]["path"]), os.path.realpath(agent))
            with open(agent, encoding="utf-8") as handle:
                self.assertIn("effort: high", handle.read())
        code, results = followups.run_followups(block, "claude", ctx)
        self.assertEqual(code, 0)
        self.assertTrue(all(result["returncode"] == 0 for result in results))
        for agent in agents:
            with open(agent, encoding="utf-8") as handle:
                text = handle.read()
            self.assertIn("effort: medium", text)
            self.assertNotIn("effort: high", text)
        report = followups.approve_output(results, ctx)
        self.assertEqual(report["stale_agents"], [])
        self.assertEqual([v["status"] for v in report["verification"]], ["ok", "ok"])
        dry = ["--dry-run" if part == "--apply" else part for part in rows[-1]["argv"]]
        proc = deps.run_fn([*dry, "--raw"], capture_output=True, text=True, check=False,
                           timeout=120, env=dict(env))
        self.assertEqual(proc.returncode, 0)
        self.assertIn(proc.stdout.strip(), ("ok", "changed"))
        with open(agents[1], "w", encoding="utf-8") as handle:
            handle.write(_AGENT_TEXT)
        report = followups.approve_output(results, ctx)
        self.assertEqual([v["status"] for v in report["verification"]], ["ok", "stale"])
        stale = report["stale_agents"]
        self.assertEqual(len(stale), 1)
        self.assertEqual(os.path.realpath(stale[0]["path"]), os.path.realpath(agents[1]))
        self.assertEqual((stale[0]["agent"], stale[0]["from"], stale[0]["to"]),
                         ("gsd-executor", "high", "medium"))
        with open(home_agent, "rb") as handle:
            self.assertEqual((os.stat(home_agent).st_mtime_ns, handle.read()), before)


_CITED_LINES = (
    ("workflows/plan-phase.md", 635, "If plans exist AND the `--reviews` flag is set"),
    ("workflows/plan-phase.md", 977,
     "If `--skip-verify` or `plan_checker_enabled` is false (from init): "
     "skip to step 13. Otherwise: step 10."),
    ("workflows/plan-phase.md", 1074, "If Mode is reviews"),
    ("workflows/plan-phase.md", 1278, "Spawn checker again (step 10)"),
    ("workflows/plan-review-convergence.md", 606, "gsd-plan-phase --reviews"),
)
_CHECKER_DEFAULT_ANCHORS = (
    ("references/planning-config.md", "| `workflow.plan_check` | boolean | `true` |"),
    ("references/planning-config.md", "`workflow.plan_check` is the canonical namespaced form"),
    ("bin/lib/config.cjs", "'plan_checker': 'workflow.plan_check'"),
)


class TestInstalledPlanCheckerAnchors(unittest.TestCase):
    """The installed workflows still hold each line the plan_check_citation note cites."""

    def test_cited_lines_hold_their_anchors(self):
        core = REPO_ROOT / ".claude" / "gsd-core"
        if not (core / "workflows" / "plan-phase.md").is_file():
            self.skipTest("no checkout-local gsd-core workflows")
        for rel, line, anchor in _CITED_LINES:
            with self.subTest(rel=rel, line=line):
                self.assertTrue(
                    (core / rel).is_file(), f"{rel} is missing from the installed gsd-core"
                )
                lines = (core / rel).read_text(encoding="utf-8").splitlines()
                self.assertGreaterEqual(len(lines), line, f"{rel} is shorter than line {line}")
                self.assertIn(anchor, lines[line - 1],
                    f"{rel}:{line} no longer holds {anchor!r}; refresh the plan_check_citation "
                    "line numbers in recommend.py and references/writes.md")
                citation = recommend.PLAN_CHECK_CITATION["text"]
                self.assertTrue(f"{rel}:{line}" in citation or f":{line}" in citation)

    def test_checker_default_and_alias_hold(self):
        core = REPO_ROOT / ".claude" / "gsd-core"
        if not (core / "workflows" / "plan-phase.md").is_file():
            self.skipTest("no checkout-local gsd-core workflows")
        for rel, anchor in _CHECKER_DEFAULT_ANCHORS:
            with self.subTest(rel=rel, anchor=anchor):
                self.assertTrue(
                    (core / rel).is_file(), f"{rel} is missing from the installed gsd-core"
                )
                self.assertIn(anchor, (core / rel).read_text(encoding="utf-8"),
                    f"{rel} no longer holds {anchor!r}; re-check that workflow.plan_check "
                    "defaults to true and is the only plan-checker key")


class TestRealApplyKeepsOwnerPlanCheck(_RealGsdTestCase):
    """A real gsd-tools apply keeps an owner workflow.plan_check false and adds no
    plan-checker key."""

    def test_owner_false_plan_check_survives_a_real_apply(self):
        node_bin = _gsd16_or_skip(self)
        scratch = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, scratch, ignore_errors=True)

        def seed(project, _resolve_env):
            planning = os.path.join(project, ".planning")
            os.makedirs(planning, exist_ok=True)
            with open(os.path.join(planning, "config.json"), "w", encoding="utf-8") as handle:
                json.dump({"model_profile": "balanced", "workflow": {"plan_check": False}}, handle)

        bundle = _golden_bundle(scratch, profile="balanced", pre_inventory=seed)
        code, _report = _direct_apply(
            bundle["plan_path"], bundle["inv_path"], bundle["project"],
            bundle["resolve_env"], node_bin, _real_run(bundle["child_env"]),
        )
        self.assertEqual(code, 0)
        with open(bundle["config_path"], encoding="utf-8") as handle:
            config = json.load(handle)
        self.assertIs(config["workflow"]["plan_check"], False)
        self.assertNotIn("plan_review", config)
        self.assertNotIn("plan_bounce", config["workflow"])

    def test_no_workflow_config_gets_only_the_preset_key_on_disk(self):
        node_bin = _gsd16_or_skip(self)
        scratch = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, scratch, ignore_errors=True)
        bundle = _golden_bundle(scratch, profile="balanced")
        spy = _ConfigSetWrapper(_real_run(bundle["child_env"]))
        code, _report = _direct_apply(bundle["plan_path"], bundle["inv_path"], bundle["project"],
                                      bundle["resolve_env"], node_bin, spy)
        self.assertEqual(code, 0)
        keys = _config_set_keys(spy.argv_log)
        self.assertEqual(keys.count("workflow.plan_check"), 1)
        self.assertFalse(any(key.startswith("plan_review.") for key in keys))
        self.assertNotIn("workflow.plan_bounce", keys)
        with open(bundle["config_path"], encoding="utf-8") as handle:
            config = json.load(handle)
        self.assertIs(config["workflow"]["plan_check"], True)
        self.assertNotIn("plan_review", config)
        self.assertNotIn("plan_bounce", config["workflow"])


class TestRealApply(_RealGsdTestCase):
    def test_standard_codex_apply_writes_tier_models(self) -> None:
        node_bin = _gsd16_or_skip(self)
        scratch = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, scratch, ignore_errors=True)
        bundle = _golden_bundle(scratch, host_name="codex", profile="balanced", rigor="standard")
        with open(bundle["plan_path"], encoding="utf-8") as handle:
            plan = json.load(handle)
        tiers = {e["key"]: e["value"] for e in plan["entries"]
                 if e["key"].startswith("dynamic_routing.tier_models.") and e["op"] == "set"}
        self.assertTrue(tiers, "the codex standard plan holds no tier model")
        code, _parsed, _out, err = _real_apply(
            bundle["plan_path"], bundle["inv_path"], bundle["project"],
            bundle["resolve_env"], bundle["child_env"], node_bin,
        )
        self.assertEqual(code, 0, err)
        with open(bundle["config_path"], encoding="utf-8") as handle:
            config = json.load(handle)
        for key, value in tiers.items():
            with self.subTest(key=key):
                self.assertEqual(presets.get_dotted(config, key), value)
        self.assertIs(presets.get_dotted(config, "dynamic_routing.enabled"), True)
        self.assertIs(presets.get_dotted(config, "dynamic_routing.escalate_on_failure"), True)
        self.assertEqual(presets.get_dotted(config, "dynamic_routing.max_escalations"), 1)

    def test_apply_golden_plan(self) -> None:
        node_bin = _gsd16_or_skip(self)
        tools = REPO_ROOT / ".claude" / "gsd-core" / "bin" / "gsd-tools.cjs"

        scratch = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, scratch, ignore_errors=True)
        # A parent project above the scratch project: its config and runner must stay byte-equal.
        parent_config = os.path.join(scratch, "parent", ".planning", "config.json")
        parent_runner = os.path.join(scratch, "parent", ".planning", "scripts", "cross-ai.mjs")
        os.makedirs(os.path.dirname(parent_runner))
        with open(parent_config, "w", encoding="utf-8") as handle:
            json.dump({"model_profile": "quality"}, handle)
        with open(os.path.join(REPO_ROOT, "skills", "ai-kit-spec-review", "references",
                               "cross-ai.mjs"), "rb") as src, open(parent_runner, "wb") as dst:
            dst.write(src.read())
        before_cfg, before_runner = _sha256(parent_config), _sha256(parent_runner)
        project = os.path.join(scratch, "parent", "project")
        home = os.path.join(scratch, "home")
        gsd_home = os.path.join(scratch, "gsd_home")
        xdg = os.path.join(scratch, "xdg")
        os.makedirs(project)
        _seed_home(home)
        os.makedirs(os.path.join(project, ".planning"), exist_ok=True)
        with open(os.path.join(project, "AGENTS.md"), "w", encoding="utf-8") as handle:
            handle.write("# agents\n")
        with open(os.path.join(project, "package.json"), "w", encoding="utf-8") as handle:
            json.dump({"dependencies": {"react": "19.0.0"}}, handle)
        config_path = os.path.join(project, ".planning", "config.json")
        with open(config_path, "w", encoding="utf-8") as handle:
            handle.write('{\n    "model_profile": "balanced"\n}\n')
        seed_cache(xdg, load_fixture("runtimes.json"), load_fixture("model-catalog.json"))
        env = _scratch_env(home, gsd_home, xdg)
        resolve_env = {**env, "RUNTIME_DIR": str(REPO_ROOT)}
        child_env = dict(env)
        fake = _tables_fake(config_path, home)
        inv_path = os.path.join(scratch, "inv.json")
        inv = scratch_inventory(project, resolve_env, fake, inv_path, host_name="claude")
        inv["existing_config"]["path"] = config_path
        with open(inv_path, "w", encoding="utf-8") as handle:
            handle.write(plan_io.canonical_json(inv))

        plan_path = os.path.join(scratch, "plan.json")
        code, _plan, raw, err = run_recommend(
            inv, "--profile", "adaptive", "--rigor", "standard"
        )
        self.assertEqual((code, err), (0, ""))
        assert raw is not None
        with open(plan_path, "wb") as handle:
            handle.write(raw)
        _decide_all_choices(plan_path, inv_path)

        code, report, _stdout, apply_err = _real_apply(
            plan_path, inv_path, project, resolve_env, child_env, node_bin
        )
        self.assertEqual((code, apply_err.strip()), (0, ""))
        assert report is not None
        self.assertTrue(report["applied"])

        got = gsd_tools.config_get(
            gsd_tools.GsdTools(node_bin, str(tools)),
            project,
            "agent_skills.gsd-executor",
            run_fn=lambda cmd, **kw: subprocess.run(cmd, env=child_env, **kw),
        )
        self.assertIsNone(got.error)
        self.assertEqual(
            got.value,
            ["global:ponytail:ponytail", "global:react-dev"],
        )

        for key, row in report["skill_check"].items():
            if key == "skipped":
                continue
            self.assertEqual(row.get("warnings"), [])

        runner = os.path.join(project, ".planning", "scripts", "cross-ai.mjs")
        self.assertTrue(os.path.isfile(runner))
        with open(runner, "rb") as handle:
            self.assertEqual(cross_ai_script.script_state(handle.read()), "pristine")

        script = report["script"]
        assert script is not None
        self.assertEqual(script["kind"], "add")
        self.assertTrue(script["active"])

        cmd = gsd_tools.config_get(
            gsd_tools.GsdTools(node_bin, str(tools)),
            project,
            "workflow.cross_ai_command",
            run_fn=lambda cmd, **kw: subprocess.run(cmd, env=child_env, **kw),
        )
        self.assertEqual(cmd.value, "node .planning/scripts/cross-ai.mjs")

        backups = config_backup.list_backups(config_path)
        self.assertEqual(len(backups), 1)
        self.assertIsNone(config_backup.read_marker(config_path))
        snap_path = config_path + config_backup.SNAPSHOT_SUFFIX
        self.assertFalse(os.path.isfile(snap_path))

        self.assertEqual(_sha256(parent_config), before_cfg)
        self.assertEqual(_sha256(parent_runner), before_runner)

    def test_skill_check_runs_under_the_inventory_home(self) -> None:
        # Apply under another HOME (as the matrix does): gsd-core still judges the skills in
        # the home the inventory scanned, so the check runs and react-dev is kept.
        node_bin = _gsd16_or_skip(self)
        scratch = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, scratch, ignore_errors=True)
        bundle = _golden_bundle(scratch)
        other_home = os.path.join(scratch, "other_home")
        os.makedirs(other_home)
        env = {**bundle["resolve_env"], "HOME": other_home}
        code, _report, _stdout, err = _real_apply(
            bundle["plan_path"], bundle["inv_path"], bundle["project"], env, env, node_bin
        )
        self.assertEqual(code, 0, err)
        self.assertNotIn("the skipped-skill check did not run", err)
        tools = REPO_ROOT / ".claude" / "gsd-core" / "bin" / "gsd-tools.cjs"
        got = gsd_tools.config_get(
            gsd_tools.GsdTools(node_bin, str(tools)), bundle["project"],
            "agent_skills.gsd-executor",
            run_fn=lambda cmd, **kw: subprocess.run(cmd, env=env, **kw),
        )
        assert isinstance(got.value, list)
        self.assertIn("global:react-dev", got.value)

    def test_nth_key_failure_restores_bytes(self) -> None:
        node_bin = _gsd16_or_skip(self)
        scratch = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, scratch, ignore_errors=True)
        bundle = _golden_bundle(scratch)
        config_path = bundle["config_path"]
        with open(config_path, "rb") as handle:
            before_bytes = handle.read()
        real = _real_run(bundle["child_env"])
        wrapper = _ConfigSetWrapper(real, fail_nth=3)
        code, report = _direct_apply(
            bundle["plan_path"],
            bundle["inv_path"],
            bundle["project"],
            bundle["resolve_env"],
            node_bin,
            wrapper,
        )
        self.assertEqual(code, 1)
        keys = _config_set_keys(wrapper.argv_log)
        self.assertGreaterEqual(len(keys), 3)
        self.assertEqual(report["failed_key"], keys[2])
        with open(config_path, "rb") as handle:
            self.assertEqual(handle.read(), before_bytes)
        self.assertIsNone(config_backup.read_marker(config_path))
        self.assertGreaterEqual(len(config_backup.list_backups(config_path)), 1)

    def test_nth_key_failure_absent_config(self) -> None:
        node_bin = _gsd16_or_skip(self)
        scratch = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, scratch, ignore_errors=True)
        bundle = _golden_bundle(scratch, with_planning=False)
        planning = os.path.join(bundle["project"], ".planning")
        self.assertFalse(os.path.exists(planning))
        real = _real_run(bundle["child_env"])
        wrapper = _ConfigSetWrapper(real, fail_nth=2)
        code, _report = _direct_apply(
            bundle["plan_path"],
            bundle["inv_path"],
            bundle["project"],
            bundle["resolve_env"],
            node_bin,
            wrapper,
        )
        self.assertEqual(code, 1)
        self.assertFalse(os.path.exists(planning))

    def test_failed_reapply_restores_runner(self) -> None:
        node_bin = _gsd16_or_skip(self)
        scratch = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, scratch, ignore_errors=True)
        bundle = _golden_bundle(scratch)
        config_path = bundle["config_path"]
        project = bundle["project"]
        real = _real_run(bundle["child_env"])
        code, report = _direct_apply(
            bundle["plan_path"],
            bundle["inv_path"],
            project,
            bundle["resolve_env"],
            node_bin,
            real,
        )
        self.assertEqual((code, report["applied"]), (0, True), report)
        runner = os.path.join(project, ".planning", "scripts", "cross-ai.mjs")
        with open(runner, "rb") as handle:
            runner_bytes = handle.read()
        runner_mode = stat.S_IMODE(os.stat(runner).st_mode)
        with open(config_path, "rb") as handle:
            config_bytes = handle.read()
        code_set, _, err_set = _run_plan_set(
            bundle["plan_path"], bundle["inv_path"], "workflow.cross_ai_timeout", "2400"
        )
        self.assertEqual((code_set, err_set), (0, ""))
        wrapper = _ConfigSetWrapper(real, fail_nth=1)
        code2, report2 = _direct_apply(
            bundle["plan_path"],
            bundle["inv_path"],
            project,
            bundle["resolve_env"],
            node_bin,
            wrapper,
        )
        self.assertEqual(code2, 1)
        self.assertEqual(report2["failed_key"], "workflow.cross_ai_timeout")
        with open(runner, "rb") as handle:
            self.assertEqual(handle.read(), runner_bytes)
        self.assertEqual(stat.S_IMODE(os.stat(runner).st_mode), runner_mode)
        with open(config_path, "rb") as handle:
            self.assertEqual(handle.read(), config_bytes)
        self.assertIsNone(config_backup.read_marker(config_path))
        snap = runner + config_backup.SNAPSHOT_SUFFIX
        self.assertFalse(os.path.isfile(snap))


    def test_fourth_apply_prunes(self) -> None:
        node_bin = _gsd16_or_skip(self)
        tools = str(REPO_ROOT / ".claude" / "gsd-core" / "bin" / "gsd-tools.cjs")
        scratch = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, scratch, ignore_errors=True)
        bundle = _golden_bundle(scratch)
        config_path = bundle["config_path"]
        planning = os.path.dirname(config_path)
        manual = os.path.join(planning, "config.json.bak-manual")
        with open(manual, "wb") as handle:
            handle.write(b"manual\n")
        real = _real_run(bundle["child_env"])
        gt = gsd_tools.GsdTools(node_bin, tools)

        def run(cmd, **kw):
            call_env = kw.pop("env", None) or {}
            return subprocess.run(cmd, env={**bundle["child_env"], **call_env}, **kw)

        for index in range(4):
            code, report = _direct_apply(
                bundle["plan_path"],
                bundle["inv_path"],
                bundle["project"],
                bundle["resolve_env"],
                node_bin,
                real,
                now_fn=_fixed_now,
            )
            self.assertEqual((code, report["applied"]), (0, True))
            if index < 3:
                gsd_tools.config_set_strict(
                    gsd_tools.ConfigCall(gt, bundle["project"], run, bundle["child_env"]),
                    "model_profile",
                    f"balanced-{index}",
                )
        rows = config_backup.list_backups(config_path)
        self.assertEqual(len(rows), 3)
        self.assertTrue(os.path.isfile(manual))

    def test_installed_gsd_accepts_the_graphify_keys(self) -> None:
        node_bin = _gsd16_or_skip(self)
        tools = str(REPO_ROOT / ".claude" / "gsd-core" / "bin" / "gsd-tools.cjs")
        scratch = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, scratch, ignore_errors=True)
        bundle = _golden_bundle(scratch)
        gt = gsd_tools.GsdTools(node_bin, tools)

        def run(cmd, **kw):
            call_env = kw.pop("env", None) or {}
            return subprocess.run(cmd, env={**bundle["child_env"], **call_env}, **kw)

        for key in ("graphify.enabled", "graphify.auto_update"):
            ok, output = gsd_tools.config_set_strict(
                gsd_tools.ConfigCall(gt, bundle["project"], run, bundle["child_env"]), key, True)
            self.assertTrue(ok, output)
        with open(bundle["config_path"], encoding="utf-8") as handle:
            graphify = json.load(handle)["graphify"]
        self.assertIs(graphify["enabled"], True)
        self.assertIs(graphify["auto_update"], True)

    def test_reapply_is_noop(self) -> None:
        node_bin = _gsd16_or_skip(self)
        scratch = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, scratch, ignore_errors=True)
        bundle = _golden_bundle(scratch)
        config_path = bundle["config_path"]
        real = _real_run(bundle["child_env"])
        code1, _report1 = _direct_apply(
            bundle["plan_path"],
            bundle["inv_path"],
            bundle["project"],
            bundle["resolve_env"],
            node_bin,
            real,
        )
        self.assertEqual(code1, 0)
        with open(config_path, "rb") as handle:
            s1 = handle.read()
        rows1 = config_backup.list_backups(config_path)
        backups_after_1 = [os.path.basename(p) for p, _s, _n in rows1]
        wrapper2 = _ConfigSetWrapper(real)
        code2, report2 = _direct_apply(
            bundle["plan_path"],
            bundle["inv_path"],
            bundle["project"],
            bundle["resolve_env"],
            node_bin,
            wrapper2,
        )
        self.assertEqual(code2, 0)
        self.assertEqual(_config_set_keys(wrapper2.argv_log), [])
        with open(config_path, "rb") as handle:
            self.assertEqual(handle.read(), s1)
        self.assertFalse(report2["backup"]["reused"])
        rows2 = config_backup.list_backups(config_path)
        backups_after_2 = [os.path.basename(p) for p, _s, _n in rows2]
        self.assertEqual(len(backups_after_2), len(backups_after_1) + 1)
        wrapper3 = _ConfigSetWrapper(real)
        code3, report3 = _direct_apply(
            bundle["plan_path"],
            bundle["inv_path"],
            bundle["project"],
            bundle["resolve_env"],
            node_bin,
            wrapper3,
        )
        self.assertEqual(code3, 0)
        self.assertTrue(report3["backup"]["reused"])
        rows3 = config_backup.list_backups(config_path)
        backups_after_3 = [os.path.basename(p) for p, _s, _n in rows3]
        self.assertEqual(backups_after_3, backups_after_2)

    def test_absent_config_reconciles(self) -> None:
        node_bin = _gsd16_or_skip(self)
        scratch = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, scratch, ignore_errors=True)
        bundle = _golden_bundle(scratch, with_planning=False)
        gsd_dir = os.path.join(bundle["child_env"]["GSD_HOME"], ".gsd")
        os.makedirs(gsd_dir, exist_ok=True)
        defaults = {
            "resolve_model_ids": "omit",
            "model_policy": {"provider": "cursor", "budget": "low"},
            "custom_unrelated": "keepme",
        }
        with open(os.path.join(gsd_dir, "defaults.json"), "w", encoding="utf-8") as handle:
            json.dump(defaults, handle)
        real = _real_run(bundle["child_env"])
        code, report = _direct_apply(
            bundle["plan_path"],
            bundle["inv_path"],
            bundle["project"],
            bundle["resolve_env"],
            node_bin,
            real,
        )
        self.assertEqual((code, report["applied"]), (0, True))
        self.assertTrue(report["created_config"])
        live, warn = plan_io.read_json_object(bundle["config_path"])
        assert live is not None and warn is None
        self.assertNotIn("resolve_model_ids", live)
        flat = presets.flatten_config(live)
        self.assertFalse(any(key.startswith("model_policy.") for key in flat))
        self.assertEqual(live.get("custom_unrelated"), "keepme")
        reconciled = report["reconciled"]
        self.assertIn("resolve_model_ids", reconciled)
        self.assertTrue(any(k.startswith("model_policy.") for k in reconciled))


RESOLVER = REPO_ROOT / ".claude" / "gsd-core" / "bin" / "lib" / "model-resolver.cjs"
CATALOG = REPO_ROOT / ".claude" / "gsd-core" / "bin" / "lib" / "model-catalog.cjs"


class TestEffortTablesDrift(unittest.TestCase):
    def test_gsd_efforts_match_the_installed_resolver(self):
        if not RESOLVER.is_file():
            self.skipTest("no checkout-local gsd-core model-resolver.cjs")
        text = RESOLVER.read_text(encoding="utf-8")
        match = re.search(r"const VALID_EFFORTS = \[([^\]]*)\];", text)
        self.assertIsNotNone(match)
        assert match is not None
        self.assertEqual(re.findall(r"'([a-z]+)'", match.group(1)), list(roles.GSD_EFFORTS[:-1]))
        self.assertEqual(roles.GSD_EFFORTS[-1], "inherit")
        self.assertIn("new Set([...VALID_EFFORTS, 'inherit'])", text)

    def test_clamp_table_matches_the_installed_effort_argv(self):
        if not CATALOG.is_file():
            self.skipTest("no checkout-local gsd-core model-catalog.cjs")
        text = CATALOG.read_text(encoding="utf-8")
        section = text.split("exports.EFFORT_ARGV = {", 1)[1].split("\n};", 1)[0]
        blocks = re.findall(r"^    (\w+): \{\n(.*?)^    \},", section, re.S | re.M)
        for host_name, body in blocks:
            with self.subTest(host=host_name):
                clamp = re.search(r"clamp: \(level\) => (.*?),\n", body)
                self.assertIsNotNone(clamp)
                assert clamp is not None
                expr = clamp.group(1)
                if expr == "(level === 'minimal' ? 'low' : level)":
                    expected = {"minimal": "low"}
                elif expr == "level":
                    expected = {}
                else:
                    self.fail(f"{host_name}: unrecognized clamp {expr}")
                self.assertEqual(roles.HOST_EFFORT_CLAMP.get(host_name, {}), expected)
        hosts = {host_name for host_name, _ in blocks}
        self.assertGreaterEqual(hosts, {"claude", "codex", "opencode", "pi"})
        self.assertLessEqual(set(roles.HOST_EFFORT_CLAMP), hosts)


if __name__ == "__main__":
    unittest.main()
