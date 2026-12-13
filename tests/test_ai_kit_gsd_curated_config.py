import contextlib
import importlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
import unittest.mock

sys.path.insert(
    0,
    os.path.join(os.path.dirname(__file__), "..", "skills", "ai-kit-gsd-curated-config"),
)

from ai_kit_gsd_curated_config import (
    claude_md_detect,
    cli,
    critical_agents,
    cross_ai_build,
    cross_ai_script,
    frontend_detect,
    gsd_catalog,
    model_detect,
    preference_match,
    workflow_defaults,
)


def _shipped_template_version() -> bytes:
    """The version the shipped runner template header carries."""
    here = os.path.dirname(os.path.abspath(__file__))
    template = os.path.join(
        here, "..", "skills", "ai-kit-spec-review", "references", "cross-ai.mjs"
    )
    with open(template, "rb") as handle:
        return str(cross_ai_script.template_version(handle.read())).encode()


def make_fake_run(results):
    """Returns a callable matching `subprocess.run`'s signature, consuming `results` (a list
    of `(returncode, stdout, stderr)` tuples) in order -- repeating the last one once
    exhausted -- and recording every invoked argv on `.calls` so assertions can inspect
    exactly what was shelled out."""
    pending = list(results)

    def _fake_run(argv, **_kwargs):
        _fake_run.calls.append(list(argv))
        if pending:
            returncode, stdout, stderr = pending.pop(0)
        else:
            returncode, stdout, stderr = 0, "", ""
        return subprocess.CompletedProcess(argv, returncode, stdout=stdout, stderr=stderr)

    _fake_run.calls = []
    return _fake_run


def fake_run(returncode, stdout="", stderr=""):
    """Single-result convenience wrapper over `make_fake_run`, matching `subprocess.run`'s
    signature for injection as `run_fn`."""
    return make_fake_run([(returncode, stdout, stderr)])


FAKE_NODE_BIN = "/usr/bin/node"


def _which_stub(path=FAKE_NODE_BIN):
    return lambda name: path if name == "node" else None


def _make_fake_install(root, include_model_catalog=True):
    """Builds a scratch fake-install tree `<root>/gsd-core/bin/gsd-tools.cjs` (and optionally
    its `lib/model-catalog.cjs` sibling) so `resolve_gsd_tools_path`/
    `resolve_model_catalog_cjs_path` resolve against REAL files on disk, never a mocked
    function -- only the eventual `node`/gsd-tools subprocess call is faked via `run_fn`."""
    bin_dir = os.path.join(root, "gsd-core", "bin")
    os.makedirs(bin_dir, exist_ok=True)
    gsd_tools_path = os.path.join(bin_dir, "gsd-tools.cjs")
    with open(gsd_tools_path, "w", encoding="utf-8") as f:
        f.write("// fake gsd-tools.cjs for hermetic tests\n")
    if include_model_catalog:
        lib_dir = os.path.join(bin_dir, "lib")
        os.makedirs(lib_dir, exist_ok=True)
        with open(os.path.join(lib_dir, "model-catalog.cjs"), "w", encoding="utf-8") as f:
            f.write("// fake model-catalog.cjs for hermetic tests\n")
    return gsd_tools_path


class TestTracerEnsureProjectAndApplyProfile(unittest.TestCase):
    """Task 1 tracer: one model_profile answer travels from the CLI entrypoint through
    gsd-tools to a schema-validated config.json -- proven here via the exact argv shape
    shelled out, with no real subprocess/filesystem dependency."""

    def setUp(self):
        self.scratch = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.scratch, ignore_errors=True)
        self.fake_install_root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.fake_install_root, ignore_errors=True)
        self.fake_gsd_tools_path = _make_fake_install(self.fake_install_root)

    def test_ensure_project_then_apply_profile_argv_shapes(self):
        run = make_fake_run([(0, "", ""), (0, "model_profile=budget", "")])
        env_fn = lambda: {"CLAUDE_CONFIG_DIR": self.fake_install_root}

        exit1 = cli.main(
            ["ensure-project", "--project-dir", self.scratch],
            which_fn=_which_stub(),
            run_fn=run,
            env_fn=env_fn,
        )
        exit2 = cli.main(
            ["apply-profile", "--project-dir", self.scratch, "--profile", "budget"],
            which_fn=_which_stub(),
            run_fn=run,
            env_fn=env_fn,
        )

        self.assertEqual(exit1, 0)
        self.assertEqual(exit2, 0)
        self.assertEqual(
            run.calls[0],
            [
                FAKE_NODE_BIN,
                self.fake_gsd_tools_path,
                "config-new-project",
                "--cwd",
                self.scratch,
                "--raw",
            ],
        )
        self.assertEqual(
            run.calls[1],
            [
                FAKE_NODE_BIN,
                self.fake_gsd_tools_path,
                "config-set",
                "model_profile",
                "budget",
                "--project-dir",
                self.scratch,
            ],
        )


    def test_ensure_project_refuses_legacy_user_defaults_before_creating(self):
        """Loop 44.2 r3 referee-one D8-1: ensure-project shares apply's user-defaults preflight, so
        config-new-project never runs while ~/.gsd/defaults.json holds depth without granularity."""
        gsd_home = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, gsd_home, ignore_errors=True)
        defaults = os.path.join(gsd_home, ".gsd", "defaults.json")
        os.makedirs(os.path.dirname(defaults))
        with open(defaults, "w", encoding="utf-8") as handle:
            json.dump({"depth": "quick"}, handle)
        run = make_fake_run([])
        buf = io.StringIO()
        with contextlib.redirect_stderr(buf):
            code = cli.main(
                ["ensure-project", "--project-dir", self.scratch],
                which_fn=_which_stub(),
                run_fn=run,
                env_fn=lambda: {"CLAUDE_CONFIG_DIR": self.fake_install_root,
                                "GSD_HOME": gsd_home},
            )
        self.assertEqual(code, 2)
        self.assertEqual(run.calls, [])
        self.assertIn("ensure-project refused:", buf.getvalue())
        self.assertIn("holds the legacy depth key without granularity", buf.getvalue())


class TestApplyProfileValidation(unittest.TestCase):
    def test_unknown_profile_rejected_before_any_subprocess_call(self):
        run = make_fake_run([])
        with self.assertRaises(SystemExit) as ctx:
            cli.main(
                ["apply-profile", "--project-dir", "/fake/project", "--profile", "bogus"],
                which_fn=_which_stub(),
                run_fn=run,
                env_fn=lambda: {},
            )
        self.assertNotEqual(ctx.exception.code, 0)
        self.assertEqual(run.calls, [])


class TestResolveMissing(unittest.TestCase):
    def test_missing_node_binary_exits_2(self):
        run = make_fake_run([])
        exit_code = cli.main(
            ["ensure-project", "--project-dir", "/fake/project"],
            which_fn=lambda name: None,
            run_fn=run,
            env_fn=lambda: {},
        )
        self.assertEqual(exit_code, 2)
        self.assertEqual(run.calls, [])

    def test_missing_gsd_tools_path_exits_2(self):
        # Override HOME (not just one host's own env var) to a nonexistent directory so
        # every candidate in gsd_catalog.GSD_CORE_ROOT_CANDIDATES' default-path fallback
        # also misses -- otherwise this dev machine's own real installs (e.g. ~/.claude,
        # ~/.cursor) would still resolve via the unoverridden candidates' HOME-relative
        # defaults, masking the "nothing found" path this test exists to cover.
        run = make_fake_run([])
        exit_code = cli.main(
            ["ensure-project", "--project-dir", "/fake/project"],
            which_fn=_which_stub(),
            run_fn=run,
            env_fn=lambda: {"HOME": "/definitely/nonexistent/home"},
        )
        self.assertEqual(exit_code, 2)
        self.assertEqual(run.calls, [])

    def test_missing_ai_kit_spec_sibling_exits_2_before_any_subprocess_call(self):
        """D-18: when the ai-kit-spec-review sibling (ai_kit_spec) cannot be imported, every
        subcommand that writes reports the miss on stderr and exits 2 -- never raising at
        import time, never shelling out."""
        run = make_fake_run([])
        buf = io.StringIO()
        with unittest.mock.patch.object(gsd_catalog, "load_gsd_tools", return_value=None), \
                contextlib.redirect_stderr(buf):
            exit_code = cli.main(
                ["apply-profile", "--project-dir", "/fake/project", "--profile", "budget"],
                which_fn=_which_stub(),
                run_fn=run,
                env_fn=lambda: {},
            )
        self.assertEqual(exit_code, 2)
        self.assertIn("ai-kit-spec-review", buf.getvalue())
        self.assertEqual(run.calls, [])


class TestApplyExecutionLocalFirst(unittest.TestCase):
    """D-18/R17 tracer: with both a project-local and a global fake gsd-core present,
    `apply-execution`'s every recorded argv names the PROJECT-LOCAL gsd-tools.cjs."""

    def test_apply_execution_writes_through_project_local_gsd_tools(self):
        project = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, project, ignore_errors=True)
        home = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, home, ignore_errors=True)
        local = _make_fake_install(os.path.join(project, ".claude"))
        # a global candidate under the host home (<home>/.claude/gsd-core) too
        _make_fake_install(os.path.join(home, ".claude"))
        run = make_fake_run([(0, "{}", ""), (0, "{}", ""), (0, "{}", "")])

        exit_code = cli.main(
            ["apply-execution", "--project-dir", project, "--cli", "opencode",
             "--model", "m"],
            which_fn=_which_stub(),
            run_fn=run,
            env_fn=lambda: {"HOME": home, "PATH": ""},
        )

        self.assertEqual(exit_code, 0)
        self.assertTrue(run.calls)
        for call in run.calls:
            self.assertEqual(call[1], local)


class TestGsdCatalogResolution(unittest.TestCase):
    def test_resolve_gsd_tools_path_returns_first_existing_candidate(self):
        def isfile_fn(path):
            return path == os.path.join("CURSOR_ROOT", "gsd-core", "bin", "gsd-tools.cjs")

        env = {"CLAUDE_CONFIG_DIR": "/nope", "CURSOR_CONFIG_DIR": "CURSOR_ROOT"}
        result = gsd_catalog.resolve_gsd_tools_path(env, isfile_fn)
        self.assertEqual(result, os.path.join("CURSOR_ROOT", "gsd-core", "bin", "gsd-tools.cjs"))

    def test_resolve_gsd_tools_path_returns_none_when_nothing_found(self):
        self.assertIsNone(gsd_catalog.resolve_gsd_tools_path({}, lambda path: False))

    def test_resolve_model_catalog_cjs_path_present(self):
        result = gsd_catalog.resolve_model_catalog_cjs_path(
            "/root/gsd-core/bin/gsd-tools.cjs", lambda path: True
        )
        self.assertEqual(result, "/root/gsd-core/bin/lib/model-catalog.cjs")

    def test_resolve_model_catalog_cjs_path_absent(self):
        result = gsd_catalog.resolve_model_catalog_cjs_path(
            "/root/gsd-core/bin/gsd-tools.cjs", lambda path: False
        )
        self.assertIsNone(result)

    def test_resolve_model_catalog_cjs_path_none_when_gsd_tools_path_is_none(self):
        self.assertIsNone(gsd_catalog.resolve_model_catalog_cjs_path(None))

    def test_resolve_node_binary_delegates_to_which_fn(self):
        resolved = gsd_catalog.resolve_node_binary(lambda name: "/usr/bin/node")
        self.assertEqual(resolved, "/usr/bin/node")
        self.assertIsNone(gsd_catalog.resolve_node_binary(lambda name: None))


FAKE_CATALOG_PATH = "/fake/model-catalog.cjs"


class TestQueryAgentCatalog(unittest.TestCase):
    def test_non_zero_exit_returns_none(self):
        run = fake_run(1, stdout="", stderr="boom")
        self.assertIsNone(gsd_catalog.query_agent_catalog(FAKE_NODE_BIN, FAKE_CATALOG_PATH, run))

    def test_stdout_null_returns_none(self):
        run = fake_run(0, stdout="null")
        self.assertIsNone(gsd_catalog.query_agent_catalog(FAKE_NODE_BIN, FAKE_CATALOG_PATH, run))

    def test_missing_key_returns_none(self):
        run = fake_run(0, stdout=json.dumps({"tiers": {"a": "heavy"}}))
        self.assertIsNone(gsd_catalog.query_agent_catalog(FAKE_NODE_BIN, FAKE_CATALOG_PATH, run))

    def test_malformed_json_returns_none(self):
        run = fake_run(0, stdout="{not json")
        self.assertIsNone(gsd_catalog.query_agent_catalog(FAKE_NODE_BIN, FAKE_CATALOG_PATH, run))

    def test_empty_dict_values_return_none(self):
        run = fake_run(0, stdout=json.dumps({"tiers": {}, "phaseTypes": {}}))
        self.assertIsNone(gsd_catalog.query_agent_catalog(FAKE_NODE_BIN, FAKE_CATALOG_PATH, run))

    def test_well_formed_payload_round_trips_unchanged(self):
        payload = {"tiers": {"a": "heavy"}, "phaseTypes": {"a": "execution"}}
        run = fake_run(0, stdout=json.dumps(payload))
        result = gsd_catalog.query_agent_catalog(FAKE_NODE_BIN, FAKE_CATALOG_PATH, run)
        self.assertEqual(result, payload)

    def test_timeout_returns_none(self):
        def timeout_run(argv, **_kwargs):
            raise subprocess.TimeoutExpired(cmd=argv, timeout=10)

        self.assertIsNone(
            gsd_catalog.query_agent_catalog(FAKE_NODE_BIN, FAKE_CATALOG_PATH, timeout_run)
        )


class TestComputeOverrides(unittest.TestCase):
    def test_none_returns_only_unconditional_pairs(self):
        result = critical_agents.compute_overrides(None)
        self.assertEqual(len(result), 5)
        self.assertEqual(result["model_overrides.gsd-code-reviewer"], "opus")
        self.assertEqual(result["effort.agent_overrides.gsd-code-reviewer"], "high")
        self.assertEqual(result["model_overrides.gsd-executor"], "haiku")
        self.assertEqual(result["models.research"], "haiku")
        self.assertEqual(result["models.execution"], "haiku")

    def test_empty_dict_same_as_none(self):
        self.assertEqual(
            critical_agents.compute_overrides({}), critical_agents.compute_overrides(None)
        )

    def test_heavy_agent_gets_opus_high(self):
        tiers = {
            "fake-heavy-agent": "heavy",
            "fake-standard-agent": "standard",
            "gsd-code-reviewer": "standard",
            "gsd-executor": "standard",
        }
        result = critical_agents.compute_overrides(tiers)
        self.assertEqual(result["model_overrides.fake-heavy-agent"], "opus")
        self.assertEqual(result["effort.agent_overrides.fake-heavy-agent"], "high")

    def test_standard_and_light_agents_write_nothing(self):
        tiers = {"fake-standard-agent": "standard", "fake-light-agent": "light"}
        result = critical_agents.compute_overrides(tiers)
        self.assertNotIn("model_overrides.fake-standard-agent", result)
        self.assertNotIn("model_overrides.fake-light-agent", result)
        self.assertNotIn("effort.agent_overrides.fake-standard-agent", result)
        self.assertNotIn("effort.agent_overrides.fake-light-agent", result)

    def test_unconditional_pairs_always_present_alongside_sweep(self):
        tiers = {"fake-heavy-agent": "heavy"}
        result = critical_agents.compute_overrides(tiers)
        self.assertEqual(result["model_overrides.gsd-executor"], "haiku")
        self.assertEqual(result["models.research"], "haiku")
        self.assertEqual(result["models.execution"], "haiku")

    def test_executor_tier_drift_never_gets_a_conflicting_effort_override(self):
        """07-REVIEWS.md Cycle 2 self-verification finding: a future gsd-core reclassifying
        gsd-executor as "heavy" must never add effort.agent_overrides.gsd-executor, which
        would contradict the unconditional haiku floor for that agent."""
        tiers = {"gsd-executor": "heavy"}
        result = critical_agents.compute_overrides(tiers)
        self.assertEqual(result["model_overrides.gsd-executor"], "haiku")
        self.assertNotIn("effort.agent_overrides.gsd-executor", result)

    def test_code_reviewer_reclassified_heavy_is_harmless_overlap(self):
        tiers = {"gsd-code-reviewer": "heavy"}
        result = critical_agents.compute_overrides(tiers)
        self.assertEqual(result["model_overrides.gsd-code-reviewer"], "opus")
        self.assertEqual(result["effort.agent_overrides.gsd-code-reviewer"], "high")


class TestApplyCriticalAgentsCli(unittest.TestCase):
    def setUp(self):
        self.fake_install_root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.fake_install_root, ignore_errors=True)

    def test_heavy_sweep_succeeds_and_writes_unconditional_plus_heavy_keys(self):
        _make_fake_install(self.fake_install_root, include_model_catalog=True)
        env_fn = lambda: {"CLAUDE_CONFIG_DIR": self.fake_install_root}

        query_payload_json = json.dumps(
            {
                "tiers": {"fake-heavy-agent": "heavy", "fake-standard-agent": "standard"},
                "phaseTypes": {"fake-heavy-agent": "planning", "fake-standard-agent": "execution"},
            }
        )
        # 5 unconditional config-set calls, then the node -e query call, then 2 sweep
        # config-set calls for the one synthetic heavy agent's two keys.
        results = [(0, "ok", "")] * 5 + [(0, query_payload_json, "")] + [(0, "ok", "")] * 2
        run = make_fake_run(results)

        import contextlib
        import io

        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            exit_code = cli.main(
                ["apply-critical-agents", "--project-dir", "/fake/project"],
                which_fn=_which_stub(),
                run_fn=run,
                env_fn=env_fn,
            )
        self.assertEqual(exit_code, 0)

        written_keys = {call[3] for call in run.calls if "config-set" in call}
        for key in critical_agents.compute_overrides(None):
            self.assertIn(key, written_keys)
        self.assertIn("model_overrides.fake-heavy-agent", written_keys)
        self.assertIn("effort.agent_overrides.fake-heavy-agent", written_keys)
        self.assertNotIn("model_overrides.fake-standard-agent", written_keys)

        summary = json.loads(buf.getvalue())
        self.assertTrue(summary["heavy_sweep_applied"])
        self.assertEqual(summary["unconditional_written"], 5)
        self.assertEqual(summary["heavy_agents_written"], 2)
        self.assertIsNone(summary["degraded_reason"])

    def test_model_catalog_not_found_degrades_but_still_writes_unconditional_keys(self):
        _make_fake_install(self.fake_install_root, include_model_catalog=False)
        env_fn = lambda: {"CLAUDE_CONFIG_DIR": self.fake_install_root}

        run = make_fake_run([(0, "ok", "")] * 5)

        import contextlib
        import io

        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            exit_code = cli.main(
                ["apply-critical-agents", "--project-dir", "/fake/project"],
                which_fn=_which_stub(),
                run_fn=run,
                env_fn=env_fn,
            )
        self.assertEqual(exit_code, 0)

        written_keys = {call[3] for call in run.calls if "config-set" in call}
        for key in critical_agents.compute_overrides(None):
            self.assertIn(key, written_keys)

        summary = json.loads(buf.getvalue())
        self.assertFalse(summary["heavy_sweep_applied"])
        self.assertEqual(summary["unconditional_written"], 5)
        self.assertEqual(summary["heavy_agents_written"], 0)
        self.assertEqual(summary["degraded_reason"], "model_catalog_not_found")

    def test_live_query_failed_degrades_but_still_writes_unconditional_keys(self):
        _make_fake_install(self.fake_install_root, include_model_catalog=True)
        env_fn = lambda: {"CLAUDE_CONFIG_DIR": self.fake_install_root}

        # 5 unconditional config-set calls succeed, then the node -e query call fails
        # (non-zero exit) -- the dynamic sweep must degrade, not crash or under-write.
        results = [(0, "ok", "")] * 5 + [(1, "", "node: boom")]
        run = make_fake_run(results)

        import contextlib
        import io

        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            exit_code = cli.main(
                ["apply-critical-agents", "--project-dir", "/fake/project"],
                which_fn=_which_stub(),
                run_fn=run,
                env_fn=env_fn,
            )
        self.assertEqual(exit_code, 0)

        written_keys = {call[3] for call in run.calls if "config-set" in call}
        for key in critical_agents.compute_overrides(None):
            self.assertIn(key, written_keys)

        summary = json.loads(buf.getvalue())
        self.assertFalse(summary["heavy_sweep_applied"])
        self.assertEqual(summary["unconditional_written"], 5)
        self.assertEqual(summary["degraded_reason"], "live_query_failed")


class TestResolveAiKitSpecPath(unittest.TestCase):
    """model_detect.resolve_ai_kit_spec_path -- mirrors the GSD execute flow's own
    Step 0 multi-candidate resolution pattern for the SAME sibling skill."""

    def test_plugin_root_candidate_wins_when_present(self):
        def isdir_fn(path):
            return path == os.path.join("/plugin/root", "skills", "ai-kit-spec-review")

        result = model_detect.resolve_ai_kit_spec_path(
            os.path.join("/somewhere", "skills", "ai-kit-gsd-curated-config"),
            env={"CLAUDE_PLUGIN_ROOT": "/plugin/root", "HOME": "/home/nope"},
            isdir_fn=isdir_fn,
        )
        self.assertEqual(
            result, os.path.join("/plugin/root", "skills", "ai-kit-spec-review", "ai-kit-spec.py")
        )

    def test_home_claude_skills_candidate_when_no_plugin_root(self):
        def isdir_fn(path):
            return path == os.path.join("/home/user", ".claude", "skills", "ai-kit-spec-review")

        result = model_detect.resolve_ai_kit_spec_path(
            os.path.join("/somewhere", "skills", "ai-kit-gsd-curated-config"),
            env={"HOME": "/home/user"},
            isdir_fn=isdir_fn,
        )
        self.assertEqual(
            result,
            os.path.join("/home/user", ".claude", "skills", "ai-kit-spec-review", "ai-kit-spec.py"),
        )

    def test_sibling_of_this_skill_fallback(self):
        def isdir_fn(path):
            return path == os.path.join("/somewhere", "skills", "ai-kit-spec-review")

        result = model_detect.resolve_ai_kit_spec_path(
            os.path.join("/somewhere", "skills", "ai-kit-gsd-curated-config"),
            env={"HOME": "/nonexistent"},
            isdir_fn=isdir_fn,
        )
        self.assertEqual(
            result, os.path.join("/somewhere", "skills", "ai-kit-spec-review", "ai-kit-spec.py")
        )

    def test_none_when_nothing_found(self):
        result = model_detect.resolve_ai_kit_spec_path(
            os.path.join("/somewhere", "skills", "ai-kit-gsd-curated-config"),
            env={"HOME": "/nonexistent"},
            isdir_fn=lambda path: False,
        )
        self.assertIsNone(result)


class TestAiKitSpecImportGracefulDegradation(unittest.TestCase):
    """CRITICAL #1 regression (Phase 7 code review): `preference_match.py` and
    `cross_ai_build.py` import from the sibling `ai_kit_spec` skill at module scope.
    `ai_kit_spec` is a best-effort dependency, not a declared one (both modules' own
    docstrings) -- if it can't be located/imported, these modules must degrade, never raise
    at import time and take the whole CLI down with them (cli.py imports both unconditionally)."""

    def _reimport_with_ai_kit_spec_blocked(self, module_name):
        real_import = __import__

        def _blocking_import(name, *args, **kwargs):
            if name == "ai_kit_spec" or name.startswith("ai_kit_spec."):
                raise ModuleNotFoundError(f"No module named {name!r}")
            return real_import(name, *args, **kwargs)

        for mod in ("ai_kit_gsd_curated_config." + module_name, "ai_kit_spec"):
            sys.modules.pop(mod, None)
        with unittest.mock.patch("builtins.__import__", side_effect=_blocking_import):
            module = importlib.import_module("ai_kit_gsd_curated_config." + module_name)
        self.addCleanup(sys.modules.pop, "ai_kit_gsd_curated_config." + module_name, None)
        return module

    def test_preference_match_imports_without_crashing_and_hint_match_still_works(self):
        reimported = self._reimport_with_ai_kit_spec_blocked("preference_match")
        self.assertTrue(reimported._hint_matches("coding", "some-coding-model"))
        self.assertFalse(reimported._hint_matches("coding", "some-encoding-model"))

    def test_cross_ai_build_imports_without_crashing_and_degrades_to_none(self):
        reimported = self._reimport_with_ai_kit_spec_blocked("cross_ai_build")
        self.assertIsNone(reimported.execute_cli_error)
        result = reimported.build_execution_command("opencode", "some-model", "/fake/project")
        self.assertIsNone(result)


class TestBuildCandidatePool(unittest.TestCase):
    def test_opencode_only(self):
        snapshot = {
            "clis": {
                "opencode": {"installed": True, "models": ["a", "b"]},
                "cursor": {"installed": False},
                "claude": {"installed": True},
            }
        }
        self.assertEqual(model_detect.build_candidate_pool(snapshot), {"opencode": ["a", "b"]})

    def test_cursor_only(self):
        snapshot = {
            "clis": {
                "opencode": {"installed": False},
                "cursor": {"installed": True, "models": ["x"]},
            }
        }
        self.assertEqual(model_detect.build_candidate_pool(snapshot), {"cursor": ["x"]})

    def test_neither_installed(self):
        snapshot = {
            "clis": {
                "opencode": {"installed": False},
                "cursor": {"installed": False},
            }
        }
        self.assertEqual(model_detect.build_candidate_pool(snapshot), {})

    def test_installed_but_models_absent_cli_omitted(self):
        snapshot = {"clis": {"claude": {"installed": True, "path": "/usr/bin/claude"}}}
        self.assertEqual(model_detect.build_candidate_pool(snapshot), {})

    def test_none_snapshot_returns_empty_pool(self):
        self.assertEqual(model_detect.build_candidate_pool(None), {})


class TestVersionAtLeast(unittest.TestCase):
    def test_composer_below_threshold_fails(self):
        self.assertFalse(preference_match._version_at_least("composer-2.4", "composer", "2.5"))

    def test_composer_equal_and_above_pass(self):
        self.assertTrue(preference_match._version_at_least("composer-2.5", "composer", "2.5"))
        self.assertTrue(preference_match._version_at_least("composer-2.6", "composer", "2.5"))

    def test_composer_patch_version_passes(self):
        self.assertTrue(preference_match._version_at_least("composer-2.5.1", "composer", "2.5"))

    def test_grok_below_threshold_fails(self):
        self.assertFalse(preference_match._version_at_least("grok-4.5", "grok", "4.6"))

    def test_no_trailing_version_segment_returns_false_never_raises(self):
        self.assertFalse(preference_match._version_at_least("composer", "composer", "2.5"))


class TestBestExecutionCandidate(unittest.TestCase):
    def test_coding_or_executor_rule(self):
        pool = {"opencode": ["router-env/my-coding"]}
        self.assertEqual(
            preference_match.best_execution_candidate(pool),
            ("opencode", "router-env/my-coding", "coding-or-executor"),
        )

    def test_composer_rule(self):
        pool = {"opencode": ["composer-2.5"]}
        self.assertEqual(
            preference_match.best_execution_candidate(pool),
            ("opencode", "composer-2.5", "composer>=2.5"),
        )

    def test_grok_rule(self):
        pool = {"opencode": ["grok-4.6"]}
        self.assertEqual(
            preference_match.best_execution_candidate(pool), ("opencode", "grok-4.6", "grok>=4.6")
        )

    def test_deepseek_flash_rule(self):
        pool = {"opencode": ["deepseek-flash"]}
        self.assertEqual(
            preference_match.best_execution_candidate(pool),
            ("opencode", "deepseek-flash", "deepseek-flash"),
        )

    def test_luna_rule(self):
        pool = {"opencode": ["luna"]}
        self.assertEqual(
            preference_match.best_execution_candidate(pool), ("opencode", "luna", "luna")
        )

    def test_priority_order_earlier_rule_wins_even_when_listed_later(self):
        # "luna" (a later rule) sits ahead of "router-env/my-coding" (an earlier rule) in the
        # opencode list -- the earlier rule (coding-or-executor) must still win.
        pool = {"opencode": ["luna", "router-env/my-coding"]}
        self.assertEqual(
            preference_match.best_execution_candidate(pool),
            ("opencode", "router-env/my-coding", "coding-or-executor"),
        )

    def test_cursor_agent_only_fallback_when_opencode_has_no_match(self):
        pool = {"opencode": ["unrelated-model"], "cursor": ["router-env/my-executor"]}
        self.assertEqual(
            preference_match.best_execution_candidate(pool),
            ("cursor", "router-env/my-executor", "coding-or-executor"),
        )

    def test_no_match_returns_none(self):
        pool = {"opencode": ["unrelated-model"], "cursor": ["also-unrelated"]}
        self.assertIsNone(preference_match.best_execution_candidate(pool))


class TestBestReviewCandidate(unittest.TestCase):
    def test_plan_review_rule(self):
        pool = {"opencode": ["router-env/my-plan-review"]}
        self.assertEqual(
            preference_match.best_review_candidate(pool),
            ("opencode", "router-env/my-plan-review", "plan-review"),
        )

    def test_gpt_sol_rule(self):
        pool = {"opencode": ["gpt-5.6-sol"]}
        self.assertEqual(
            preference_match.best_review_candidate(pool), ("opencode", "gpt-5.6-sol", "gpt-sol")
        )

    def test_glm_rule(self):
        pool = {"opencode": ["glm-5.2"]}
        self.assertEqual(
            preference_match.best_review_candidate(pool),
            ("opencode", "glm-5.2", "glm-5.2-or-5.3"),
        )

    def test_priority_order_earlier_rule_wins(self):
        pool = {"opencode": ["glm-5.2", "router-env/my-plan-review"]}
        self.assertEqual(
            preference_match.best_review_candidate(pool),
            ("opencode", "router-env/my-plan-review", "plan-review"),
        )

    def test_cursor_agent_only_fallback(self):
        pool = {"opencode": ["unrelated"], "cursor": ["router-env/my-plan-review"]}
        self.assertEqual(
            preference_match.best_review_candidate(pool),
            ("cursor", "router-env/my-plan-review", "plan-review"),
        )

    def test_empty_pool_returns_native_last_resort(self):
        self.assertEqual(
            preference_match.best_review_candidate({}), ("claude", "opus", "native-last-resort")
        )


class TestBuildExecutionCommand(unittest.TestCase):
    def test_fake_builder_fills_model_placeholder(self):
        def fake_execute_command_fn(cli, **params):
            return "opencode run -m {model} --dir " + params["target_dir"] + " --auto"

        result = cross_ai_build.build_execution_command(
            "opencode",
            "router-env/my-coding",
            "/fake/project",
            execute_command_fn=fake_execute_command_fn,
        )
        assert result is not None
        self.assertNotIn("{model}", result)
        self.assertIn("router-env/my-coding", result)

    def test_unknown_cli_returns_none_never_raises(self):
        def fake_execute_command_fn(cli, **params):
            raise ValueError(f"no builder for {cli}")

        result = cross_ai_build.build_execution_command(
            "unknown-cli",
            "some-model",
            "/fake/project",
            execute_command_fn=fake_execute_command_fn,
        )
        self.assertIsNone(result)


class TestBuildExecutionCommandRunner(unittest.TestCase):
    def test_cursor_agent_maps_to_the_runner_command(self):
        with tempfile.TemporaryDirectory() as tmp:
            command = cross_ai_build.build_execution_command("cursor-agent", "auto", tmp)
        self.assertEqual(
            command,
            "node .planning/scripts/cross-ai.mjs --runtime cursor "
            "--model auto --role execute --host auto",
        )

    def test_codex_ends_with_the_sandbox_flag(self):
        with tempfile.TemporaryDirectory() as tmp:
            command = cross_ai_build.build_execution_command("codex", "m", tmp)
        assert command is not None
        self.assertTrue(command.endswith("--codex-sandbox workspace-write"))

    def test_claude_maps_to_the_runner_command(self):
        with tempfile.TemporaryDirectory() as tmp:
            command = cross_ai_build.build_execution_command("claude", "placeholder-model-1", tmp)
        self.assertEqual(command, "node .planning/scripts/cross-ai.mjs --runtime claude "
                         "--model placeholder-model-1 --role execute --host auto")


class TestReviewerSlug(unittest.TestCase):
    def test_cursor_agent_maps_to_cursor_not_itself(self):
        self.assertEqual(cross_ai_build.reviewer_slug("cursor-agent"), "cursor")
        self.assertNotEqual(cross_ai_build.reviewer_slug("cursor-agent"), "cursor-agent")

    def test_opencode_and_claude_map_to_themselves(self):
        self.assertEqual(cross_ai_build.reviewer_slug("opencode"), "opencode")
        self.assertEqual(cross_ai_build.reviewer_slug("claude"), "claude")

    def test_id_matches_the_legacy_name_and_unknown_names_are_none(self):
        self.assertEqual(cross_ai_build.reviewer_slug("cursor"), "cursor")
        self.assertIsNone(cross_ai_build.reviewer_slug("placeholder-cli-1"))
        self.assertIsNone(cross_ai_build.reviewer_slug("codex"))


class TestRejectExecuteCli(unittest.TestCase):
    def test_removed_runtime_is_refused_with_the_shared_removal_message(self):
        detection = importlib.import_module("ai_kit_spec.detection")
        message = detection.removed_runtime_message("grok")
        assert message is not None
        self.assertTrue(message.startswith("runtime 'grok' was removed from ai-kit"))
        self.assertEqual(cross_ai_build.reject_execute_cli("grok"), message)

    def test_supported_runtime_is_not_refused(self):
        self.assertIsNone(cross_ai_build.reject_execute_cli("pi"))


class TestApplyExecutionCli(unittest.TestCase):
    def setUp(self):
        self.fake_install_root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.fake_install_root, ignore_errors=True)
        _make_fake_install(self.fake_install_root)
        self.env_fn = lambda: {"CLAUDE_CONFIG_DIR": self.fake_install_root}

    def _scratch_project(self):
        project = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, project, ignore_errors=True)
        return project

    def test_real_candidate_writes_both_keys(self):
        project = self._scratch_project()
        run = make_fake_run([(0, "ok", ""), (0, "ok", "")])
        buf = io.StringIO()
        with (
            unittest.mock.patch.object(
                cross_ai_build,
                "build_execution_command",
                return_value="opencode run -m router-env/my-coding --dir /fake/project --auto",
            ),
            contextlib.redirect_stdout(buf),
        ):
            exit_code = cli.main(
                [
                    "apply-execution",
                    "--project-dir",
                    project,
                    "--cli",
                    "opencode",
                    "--model",
                    "router-env/my-coding",
                ],
                which_fn=_which_stub(),
                run_fn=run,
                env_fn=self.env_fn,
            )
        self.assertEqual(exit_code, 0)
        written_keys = [call[3] for call in run.calls if "config-set" in call]
        self.assertEqual(written_keys, ["workflow.cross_ai_execution", "workflow.cross_ai_command"])
        summary = json.loads(buf.getvalue())
        self.assertTrue(summary["cross_ai_execution_written"])
        self.assertTrue(summary["cross_ai_command_written"])
        self.assertIsNone(summary["degraded_reason"])

    def test_no_candidate_writes_only_execution_flag(self):
        run = make_fake_run([(0, "ok", "")])
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            exit_code = cli.main(
                ["apply-execution", "--project-dir", "/fake/project"],
                which_fn=_which_stub(),
                run_fn=run,
                env_fn=self.env_fn,
            )
        self.assertEqual(exit_code, 0)
        written_keys = [call[3] for call in run.calls if "config-set" in call]
        self.assertEqual(written_keys, ["workflow.cross_ai_execution"])
        summary = json.loads(buf.getvalue())
        self.assertTrue(summary["cross_ai_execution_written"])
        self.assertFalse(summary["cross_ai_command_written"])
        self.assertEqual(summary["degraded_reason"], "no_candidate")

    def test_cli_without_model_degrades_never_writes_literal_none(self):
        run = make_fake_run([(0, "ok", "")])
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            exit_code = cli.main(
                ["apply-execution", "--project-dir", "/fake/project", "--cli", "opencode"],
                which_fn=_which_stub(),
                run_fn=run,
                env_fn=self.env_fn,
            )
        self.assertEqual(exit_code, 0)
        written_keys = [call[3] for call in run.calls if "config-set" in call]
        self.assertEqual(written_keys, ["workflow.cross_ai_execution"])
        summary = json.loads(buf.getvalue())
        self.assertTrue(summary["cross_ai_execution_written"])
        self.assertFalse(summary["cross_ai_command_written"])
        self.assertEqual(summary["degraded_reason"], "no_model")
        self.assertNotIn("None", buf.getvalue())

    def test_unimplemented_builder_degrades_to_no_builder(self):
        """Phase 7 code review WR-04: the no_builder degrade branch had zero test coverage."""
        project = self._scratch_project()
        run = make_fake_run([(0, "ok", "")])
        buf = io.StringIO()
        with (
            unittest.mock.patch.object(
                cross_ai_build, "build_execution_command", return_value=None
            ),
            contextlib.redirect_stdout(buf),
        ):
            exit_code = cli.main(
                [
                    "apply-execution", "--project-dir", project,
                    "--cli", "opencode", "--model", "p/some-model",
                ],
                which_fn=_which_stub(),
                run_fn=run,
                env_fn=self.env_fn,
            )
        self.assertEqual(exit_code, 0)
        written_keys = [call[3] for call in run.calls if "config-set" in call]
        self.assertEqual(written_keys, ["workflow.cross_ai_execution"])
        summary = json.loads(buf.getvalue())
        self.assertFalse(summary["cross_ai_command_written"])
        self.assertEqual(summary["degraded_reason"], "no_builder")

    def _apply(self, project, cli_name, model, results):
        run = make_fake_run(results)
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = cli.main(
                ["apply-execution", "--project-dir", project,
                 "--cli", cli_name, "--model", model],
                which_fn=_which_stub(), run_fn=run, env_fn=self.env_fn,
            )
        return code, run, json.loads(buf.getvalue())

    def test_scratch_project_writes_the_runner_command(self):
        project = self._scratch_project()
        code, run, summary = self._apply(project, "codex", "m", [(0, "ok", "")] * 2)
        self.assertEqual(code, 0)
        command_writes = [
            call for call in run.calls
            if "config-set" in call and call[3] == "workflow.cross_ai_command"
        ]
        self.assertEqual(len(command_writes), 1)
        self.assertTrue(
            command_writes[0][4].startswith("node .planning/scripts/cross-ai.mjs ")
        )
        runner = os.path.join(project, ".planning", "scripts", "cross-ai.mjs")
        with open(runner, "rb") as handle:
            header = handle.read().split(b"\n", 2)[1]
            self.assertIn(b"template=" + _shipped_template_version(), header)
        self.assertEqual(summary["runner"], "add")
        self.assertEqual(summary["notes"], [])
        for key in ("cross_ai_execution_written", "cross_ai_command_written", "degraded_reason"):
            self.assertIn(key, summary)

    def test_edited_template_2_degrades_without_a_command_write(self):
        project = self._scratch_project()
        self._apply(project, "codex", "m", [(0, "ok", "")] * 2)
        runner = os.path.join(project, ".planning", "scripts", "cross-ai.mjs")
        with open(runner, "rb") as handle:
            current = handle.read()
        shipped = b"template=" + _shipped_template_version()
        edited = current.replace(shipped, b"template=2", 1) + b"\n"
        with open(runner, "wb") as handle:
            handle.write(edited)
        code, run, summary = self._apply(project, "codex", "m", [(0, "ok", "")])
        self.assertEqual(code, 0)
        self.assertEqual(summary["degraded_reason"], "runner_not_ready")
        self.assertFalse(summary["cross_ai_command_written"])
        command_writes = [
            call for call in run.calls if "config-set" in call and "command" in call[3]
        ]
        self.assertEqual(command_writes, [])
        with open(runner, "rb") as handle:
            self.assertEqual(handle.read(), edited)
        self.assertTrue(os.path.isfile(runner + ".new"))

    def test_unreadable_runner_degrades_with_the_read_error_in_notes(self):
        project = self._scratch_project()
        os.makedirs(os.path.join(project, ".planning", "scripts", "cross-ai.mjs"))
        code, run, summary = self._apply(project, "codex", "m", [(0, "ok", "")])
        self.assertEqual(code, 0)
        self.assertEqual(summary["degraded_reason"], "runner_not_ready")
        self.assertFalse(summary["cross_ai_command_written"])
        self.assertTrue(any("cannot read" in note for note in summary["notes"]))
        command_writes = [
            call for call in run.calls if "config-set" in call and "command" in call[3]
        ]
        self.assertEqual(command_writes, [])

    def test_pi_exec_note_in_json_and_stderr_absent_for_codex(self):
        from ai_kit_spec.runner_dispatch import PI_EXEC_NOTE

        project = self._scratch_project()
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            code, _run, summary = self._apply(project, "pi", "p/m", [(0, "ok", "")] * 2)
        self.assertEqual(code, 0)
        self.assertIn(PI_EXEC_NOTE, summary["notes"])
        self.assertIn(PI_EXEC_NOTE, err.getvalue())
        project = self._scratch_project()
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            _code, _run, summary = self._apply(project, "codex", "m", [(0, "ok", "")] * 2)
        self.assertNotIn(PI_EXEC_NOTE, summary["notes"])
        self.assertNotIn(PI_EXEC_NOTE, err.getvalue())

    def test_copilot_exec_note_in_json_and_stderr(self):
        # 25.1 WR-04: the copilot hook is enabled only with its unverified caveat.
        from ai_kit_spec.runner_dispatch import COPILOT_EXEC_NOTE

        project = self._scratch_project()
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            code, _run, summary = self._apply(project, "copilot", "gpt-5", [(0, "ok", "")] * 2)
        self.assertEqual(code, 0)
        self.assertTrue(summary["cross_ai_command_written"])
        self.assertIn(COPILOT_EXEC_NOTE, summary["notes"])
        self.assertIn(COPILOT_EXEC_NOTE, err.getvalue())

    def test_executor_without_fact_is_not_rejected(self):
        run = make_fake_run([])
        with contextlib.redirect_stderr(io.StringIO()), contextlib.redirect_stdout(io.StringIO()):
            exit_code = cli.main(
                ["apply-execution", "--project-dir", "/fake/project",
                 "--cli", "claude", "--model", "placeholder-model-1"],
                which_fn=_which_stub(), run_fn=run, env_fn=self.env_fn,
            )
        self.assertEqual(exit_code, 0)


class TestApplyReviewCli(unittest.TestCase):
    def setUp(self):
        self.fake_install_root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.fake_install_root, ignore_errors=True)
        _make_fake_install(self.fake_install_root)
        self.env_fn = lambda: {"CLAUDE_CONFIG_DIR": self.fake_install_root}

    def _run_apply_review(
        self, config_get_stdout, config_get_returncode=0, config_get_stderr="", cli_name="opencode"
    ):
        results = [
            # config-get review.default_reviewers, read before any write
            (config_get_returncode, config_get_stdout, config_get_stderr),
            (0, "ok", ""),  # workflow.plan_review_convergence
            (0, "ok", ""),  # review.default_reviewers write
            (0, "ok", ""),  # review.models.<slug> write
        ]
        run = make_fake_run(results)
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            exit_code = cli.main(
                [
                    "apply-review",
                    "--project-dir",
                    "/fake/project",
                    "--cli",
                    cli_name,
                    "--model",
                    "router-env/my-plan-review",
                ],
                which_fn=_which_stub(),
                run_fn=run,
                env_fn=self.env_fn,
            )
        return exit_code, run, json.loads(buf.getvalue())

    def test_existing_list_with_different_slug_merges_both(self):
        exit_code, run, summary = self._run_apply_review(json.dumps(["claude"]))
        self.assertEqual(exit_code, 0)
        self.assertEqual(summary["default_reviewers"], ["claude", "opencode"])
        review_writes = [
            call for call in run.calls
            if "config-set" in call and call[3] == "review.default_reviewers"
        ]
        self.assertEqual(len(review_writes), 1)
        self.assertEqual(json.loads(review_writes[0][4]), ["claude", "opencode"])

    def test_absent_key_writes_fresh_one_element_list(self):
        exit_code, _run, summary = self._run_apply_review(
            "", config_get_returncode=1,
            config_get_stderr="Error: Key not found: review.default_reviewers",
        )
        self.assertEqual(exit_code, 0)
        self.assertEqual(summary["default_reviewers"], ["opencode"])

    def test_failed_read_writes_nothing_and_exits_1(self):
        run = make_fake_run([(1, "", "Error: config.json is locked")])
        err = io.StringIO()
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(err):
            exit_code = cli.main(
                ["apply-review", "--project-dir", "/fake/project",
                 "--cli", "opencode", "--model", "m"],
                which_fn=_which_stub(),
                run_fn=run,
                env_fn=self.env_fn,
            )
        self.assertEqual(exit_code, 1)
        self.assertIn("config.json is locked", err.getvalue())
        self.assertEqual([call for call in run.calls if "config-set" in call], [])

    def test_already_contains_resolved_slug_dedupes(self):
        """07-REVIEWS.md Cycle 2 MEDIUM: the realistic fresh-project -> apply-review path, where
        a global ~/.gsd/defaults.json has already pre-seeded review.default_reviewers with the
        same slug this run resolves to -- the dedupe must leave the list unchanged, and
        review.models.<slug> must still be written/confirmed with THIS run's resolved value,
        never silently skipped because the slug was already present."""
        exit_code, run, summary = self._run_apply_review(json.dumps(["opencode"]))
        self.assertEqual(exit_code, 0)
        self.assertEqual(summary["default_reviewers"], ["opencode"])
        review_writes = [
            call for call in run.calls
            if "config-set" in call and call[3] == "review.default_reviewers"
        ]
        self.assertEqual(json.loads(review_writes[0][4]), ["opencode"])
        model_writes = [
            call for call in run.calls
            if "config-set" in call and call[3] == "review.models.opencode"
        ]
        self.assertEqual(len(model_writes), 1)
        self.assertEqual(model_writes[0][4], "router-env/my-plan-review")
        effort_writes = [
            call for call in run.calls
            if "config-set" in call and call[3] == "review.effort.opencode"
        ]
        self.assertEqual(effort_writes, [])
        self.assertNotIn("review_effort_opencode_written", summary)
        self.assertTrue(summary["plan_review_convergence_written"])

    def test_apply_review_writes_no_effort_key_and_repeats_identically(self):
        key_lists = []
        for _ in range(2):
            exit_code, run, _summary = self._run_apply_review(json.dumps(["claude"]))
            self.assertEqual(exit_code, 0)
            key_lists.append([call[3] for call in run.calls if "config-set" in call])
        self.assertEqual(
            key_lists[0],
            [
                "workflow.plan_review_convergence",
                "review.default_reviewers",
                "review.models.opencode",
            ],
        )
        self.assertFalse(any(key.startswith("review.effort.") for key in key_lists[0]))
        self.assertEqual(key_lists[0], key_lists[1])

    def test_unrecognized_cli_exits_cleanly_never_a_raw_keyerror_traceback(self):
        """Phase 7 code review WR-01: an unrecognized --cli must fail with a documented exit
        code and a clean stderr message, not an unhandled KeyError."""
        run = make_fake_run([(0, "ok", ""), (0, "ok", "")])
        buf_out, buf_err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(buf_out), contextlib.redirect_stderr(buf_err):
            exit_code = cli.main(
                [
                    "apply-review", "--project-dir", "/fake/project",
                    "--cli", "not-a-real-cli", "--model", "some-model",
                ],
                which_fn=_which_stub(),
                run_fn=run,
                env_fn=self.env_fn,
            )
        self.assertEqual(exit_code, 2)
        self.assertIn("not-a-real-cli", buf_err.getvalue())
        review_writes = [call for call in run.calls if "config-set" in call
                          and call[3] == "review.default_reviewers"]
        self.assertEqual(review_writes, [])

    def test_malformed_existing_reviewers_string_never_exploded_into_chars(self):
        """Phase 7 code review WR-03: a pre-existing review.default_reviewers value that
        decodes to a bare string (malformed/legacy config) must reset to a fresh list, never
        get exploded character-by-character via list("opencode")."""
        exit_code, run, summary = self._run_apply_review(json.dumps("opencode"))
        self.assertEqual(exit_code, 0)
        self.assertEqual(summary["default_reviewers"], ["opencode"])
        review_writes = [
            call for call in run.calls
            if "config-set" in call and call[3] == "review.default_reviewers"
        ]
        self.assertEqual(json.loads(review_writes[0][4]), ["opencode"])

    def test_cursor_and_legacy_name_both_write_cursor(self):
        for cli_name in ("cursor", "cursor-agent"):
            with self.subTest(cli=cli_name):
                exit_code, run, summary = self._run_apply_review("[]", cli_name=cli_name)
                self.assertEqual(exit_code, 0)
                self.assertIn("cursor", summary["default_reviewers"])
                review_writes = [
                    call for call in run.calls
                    if "config-set" in call and call[3] == "review.default_reviewers"
                ]
                self.assertEqual(json.loads(review_writes[0][4]), ["cursor"])

    def test_unknown_cli_exits_2_and_lists_reviewer_slugs(self):
        run = make_fake_run([])
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            exit_code = cli.main(
                ["apply-review", "--project-dir", "/fake/project",
                 "--cli", "placeholder-cli-1", "--model", "m"],
                which_fn=_which_stub(),
                run_fn=run,
                env_fn=self.env_fn,
            )
        self.assertEqual(exit_code, 2)
        self.assertIn("claude, cursor, opencode", err.getvalue())
        self.assertEqual([call for call in run.calls if "config-set" in call], [])


class TestV1CursorSnapshot(unittest.TestCase):
    def _snapshot(self, models):
        return json.dumps({
            "schema_version": 5,
            "clis": {
                "opencode": {"installed": True, "models": ["unrelated-model"]},
                "cursor": {"installed": True, "models": models},
            },
            "node": {"installed": True},
        })

    def test_execution_candidate_prints_the_cursor_id(self):
        run = make_fake_run([(0, self._snapshot(["router-env/my-executor"]), "")])
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = cli.main(
                ["detect-execution-candidate"],
                which_fn=_which_stub(),
                run_fn=run,
                env_fn=lambda: {},
            )
        self.assertEqual(code, 0)
        payload = json.loads(buf.getvalue())
        self.assertEqual(payload["cli"], "cursor")
        self.assertEqual(payload["model"], "router-env/my-executor")

    def test_review_candidate_uses_the_cursor_model(self):
        run = make_fake_run([(0, self._snapshot(["router-env/my-plan-review"]), "")])
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = cli.main(
                ["detect-review-candidate"],
                which_fn=_which_stub(),
                run_fn=run,
                env_fn=lambda: {},
            )
        self.assertEqual(code, 0)
        payload = json.loads(buf.getvalue())
        self.assertEqual(payload["cli"], "cursor")
        self.assertEqual(payload["model"], "router-env/my-plan-review")


class TestDetectClaudeMdPath(unittest.TestCase):
    def test_agents_md_only(self):
        def isfile_fn(path):
            return path == os.path.join("/proj", "AGENTS.md")

        result = claude_md_detect.detect_claude_md_path("/proj", isfile_fn)
        self.assertEqual(result, "./AGENTS.md")

    def test_claude_local_md_wins_over_lower_priority_claude_md(self):
        present = {
            os.path.join("/proj", "CLAUDE.local.md"),
            os.path.join("/proj", "CLAUDE.md"),
        }

        def isfile_fn(path):
            return path in present

        result = claude_md_detect.detect_claude_md_path("/proj", isfile_fn)
        self.assertEqual(result, "./CLAUDE.local.md")

    def test_none_when_all_absent(self):
        result = claude_md_detect.detect_claude_md_path("/proj", lambda path: False)
        self.assertIsNone(result)


def _make_fake_reader(files):
    """`files` maps a bare filename ("package.json"/"README.md") to its fixture text.
    Returns `(isfile_fn, read_fn)` -- both operate purely on the trailing basename, so the
    caller never needs to know `project_dir`'s exact join shape."""

    def isfile_fn(path):
        return os.path.basename(path) in files

    def read_fn(path):
        return files[os.path.basename(path)]

    return isfile_fn, read_fn


class TestDetectFrontendPresent(unittest.TestCase):
    def test_package_json_with_react_dependency(self):
        isfile_fn, read_fn = _make_fake_reader(
            {"package.json": json.dumps({"dependencies": {"react": "^18.0.0"}})}
        )
        self.assertTrue(frontend_detect.detect_frontend_present("/proj", isfile_fn, read_fn))

    def test_readme_mentions_next_js_case_insensitively(self):
        isfile_fn, read_fn = _make_fake_reader(
            {"README.md": "This project is built with Next.js and TypeScript."}
        )
        self.assertTrue(frontend_detect.detect_frontend_present("/proj", isfile_fn, read_fn))

    def test_package_json_reactive_substring_does_not_false_positive(self):
        isfile_fn, read_fn = _make_fake_reader(
            {"package.json": json.dumps({"dependencies": {"my-reactive-thing": "1.0.0"}})}
        )
        self.assertFalse(frontend_detect.detect_frontend_present("/proj", isfile_fn, read_fn))

    def test_malformed_package_json_with_clean_readme_still_matches(self):
        isfile_fn, read_fn = _make_fake_reader(
            {
                "package.json": "{not valid json",
                "README.md": "Built using React for the UI layer.",
            }
        )
        self.assertTrue(frontend_detect.detect_frontend_present("/proj", isfile_fn, read_fn))

    def test_neither_file_present_returns_false_no_exception(self):
        isfile_fn, read_fn = _make_fake_reader({})
        self.assertFalse(frontend_detect.detect_frontend_present("/proj", isfile_fn, read_fn))

    def test_dependencies_as_a_list_never_raises_value_error(self):
        """Phase 7 code review WR-02: a syntactically-valid package.json whose "dependencies"
        is a list (not an object) must degrade to no-signal, never raise ValueError out of
        dict.update()."""
        isfile_fn, read_fn = _make_fake_reader(
            {"package.json": json.dumps({"dependencies": ["react"]})}
        )
        self.assertFalse(frontend_detect.detect_frontend_present("/proj", isfile_fn, read_fn))

    def test_next_js_dot_is_literal_not_a_wildcard(self):
        """07-REVIEWS.md Cycle 2 LOW: an unescaped literal `.` in "next.js" would act as a
        regex wildcard, letting "nextzjs" false-positive. re.escape must be applied to every
        hint, closing this for good."""
        isfile_fn, read_fn = _make_fake_reader(
            {"README.md": "A project called nextzjs, unrelated to any real framework."}
        )
        self.assertFalse(frontend_detect.detect_frontend_present("/proj", isfile_fn, read_fn))

    def test_default_isfile_fn_on_nonexistent_directory_returns_false(self):
        self.assertFalse(frontend_detect.detect_frontend_present("/nonexistent-dir-xyz"))


class TestWorkflowDefaults(unittest.TestCase):
    def test_bundle_has_exactly_27_keys(self):
        self.assertEqual(len(workflow_defaults.WORKFLOW_DEFAULTS), 27)

    def test_no_excluded_keys_present(self):
        overlap = workflow_defaults.EXCLUDED_KEYS & set(workflow_defaults.WORKFLOW_DEFAULTS)
        self.assertEqual(overlap, set())


class TestApplyWorkflowDefaultsCli(unittest.TestCase):
    def setUp(self):
        self.fake_install_root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.fake_install_root, ignore_errors=True)
        _make_fake_install(self.fake_install_root)
        self.env_fn = lambda: {"CLAUDE_CONFIG_DIR": self.fake_install_root}

    def test_writes_all_bundle_keys_plus_ui_phase_and_ui_review_independently(self):
        bundle_size = len(workflow_defaults.WORKFLOW_DEFAULTS)
        run = make_fake_run([(0, "ok", "")] * (bundle_size + 2))
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            exit_code = cli.main(
                [
                    "apply-workflow-defaults",
                    "--project-dir",
                    "/fake/project",
                    "--ui-phase",
                    "true",
                    "--ui-review",
                    "false",
                ],
                which_fn=_which_stub(),
                run_fn=run,
                env_fn=self.env_fn,
            )
        self.assertEqual(exit_code, 0)

        set_calls = [call for call in run.calls if "config-set" in call]
        written_keys = {call[3] for call in set_calls}
        for key in workflow_defaults.WORKFLOW_DEFAULTS:
            self.assertIn(f"workflow.{key}", written_keys)
        self.assertIn("workflow.ui_phase", written_keys)
        self.assertIn("workflow.ui_review", written_keys)

        ui_phase_call = next(c for c in set_calls if c[3] == "workflow.ui_phase")
        ui_review_call = next(c for c in set_calls if c[3] == "workflow.ui_review")
        self.assertEqual(ui_phase_call[4], "true")
        self.assertEqual(ui_review_call[4], "false")

        summary = json.loads(buf.getvalue())
        self.assertEqual(summary["bundle_written"], bundle_size)
        self.assertTrue(summary["ui_phase"])
        self.assertFalse(summary["ui_review"])


class TestApplyClaudeMdPathCli(unittest.TestCase):
    def setUp(self):
        self.fake_install_root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.fake_install_root, ignore_errors=True)
        _make_fake_install(self.fake_install_root)
        self.env_fn = lambda: {"CLAUDE_CONFIG_DIR": self.fake_install_root}

    def test_real_path_writes_key(self):
        run = make_fake_run([(0, "ok", "")])
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            exit_code = cli.main(
                [
                    "apply-claude-md-path",
                    "--project-dir",
                    "/fake/project",
                    "--path",
                    "./AGENTS.md",
                ],
                which_fn=_which_stub(),
                run_fn=run,
                env_fn=self.env_fn,
            )
        self.assertEqual(exit_code, 0)
        self.assertEqual(len(run.calls), 1)
        self.assertEqual(run.calls[0][3], "claude_md_path")
        self.assertEqual(run.calls[0][4], "./AGENTS.md")
        summary = json.loads(buf.getvalue())
        self.assertTrue(summary["applied"])

    def test_empty_path_issues_zero_config_set_calls(self):
        run = make_fake_run([])
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            exit_code = cli.main(
                ["apply-claude-md-path", "--project-dir", "/fake/project", "--path", ""],
                which_fn=_which_stub(),
                run_fn=run,
                env_fn=self.env_fn,
            )
        self.assertEqual(exit_code, 0)
        self.assertEqual(run.calls, [])
        summary = json.loads(buf.getvalue())
        self.assertFalse(summary["applied"])


if __name__ == "__main__":
    unittest.main()
