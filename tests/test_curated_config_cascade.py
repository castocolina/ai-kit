"""cascade: MVP mapping, runtime question, base branch and key sources, with fake gsd-tools runs."""
import contextlib
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(
    0,
    os.path.join(os.path.dirname(__file__), "..", "skills", "ai-kit-gsd-curated-config"),
)
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "skills", "ai-kit-spec-review"))

from ai_kit_gsd_curated_config import cascade, cli, gsd_docs, host, plan_io, presets

from tests.test_curated_config_inventory import FakeRun, make_gsd_install
from tests.test_curated_config_recommend import make_inventory

TICK = "`"


class BranchRun(FakeRun):
    def __init__(self, stdout="main\n", stderr="", returncode=0, raise_exc=None):
        super().__init__()
        self.stdout = stdout
        self.stderr = stderr
        self.returncode = returncode
        self.raise_exc = raise_exc

    def __call__(self, cmd, **kw):
        if len(cmd) >= 4 and list(cmd[2:4]) == ["git", "base-branch"]:
            self.argv_log.append(list(cmd))
            self.kw_log.append(dict(kw))
            if self.raise_exc:
                raise self.raise_exc
            return subprocess.CompletedProcess(cmd, self.returncode, self.stdout, self.stderr)
        return super().__call__(cmd, **kw)


def make_project(tmp, with_core=True) -> tuple[str, str | None, dict]:
    project = os.path.join(tmp, "project")
    os.makedirs(project, exist_ok=True)
    tools = (make_gsd_install(os.path.join(project, ".claude", "gsd-core"), version="1.22.0")
             if with_core else None)
    return (project, tools, {"HOME": os.path.join(tmp, "home"),
                             "GSD_HOME": os.path.join(tmp, "gsd_home"),
                             "XDG_CACHE_HOME": os.path.join(tmp, "xdg"), "PATH": ""})


def write_fallback(project) -> str:
    root = os.path.join(project, ".claude", "gsd-core")
    os.makedirs(os.path.join(root, "references"), exist_ok=True)
    os.makedirs(os.path.join(root, "workflows"), exist_ok=True)
    with open(os.path.join(root, "references", "planning-config.md"), "w", encoding="utf-8") as fh:
        fh.write("| " + TICK + "workflow.mvp_mode" + TICK + " | boolean |\n| "
                 + TICK + "granularity" + TICK + " | string |\n| "
                 + TICK + "workflow.ui_phase" + TICK + " | boolean |\n")
    with open(os.path.join(root, "workflows", "settings.md"), "w", encoding="utf-8") as fh:
        fh.write(TICK + "workflow.ui_review" + TICK + ": visual audit (default: true)\n")
    return root


def inventory(installed, host_name="claude", version: str | None = "1.22.0", path=None) -> dict:
    inv = make_inventory(host=host_name)
    inv["installed_runtimes"] = list(installed)
    inv["gsd_core"]["version"] = version
    inv["gsd_core"]["path"] = path
    return inv


def write_inventory(tmp, inv) -> str:
    path = os.path.join(tmp, "inventory.json")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(plan_io.canonical_json(inv))
    return path


def run_cascade(argv, env, run):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = cli.main(["cascade", *argv],
                        which_fn=lambda name, **_kw: "node" if name == "node" else None,
                        env_fn=lambda: dict(env), run_fn=run)
    raw = out.getvalue().strip()
    return code, json.loads(raw) if raw else None, err.getvalue()


class TestCascadeTracer(unittest.TestCase):
    def test_cascade_prints_runtime_branch_mapping_and_sources(self):
        with tempfile.TemporaryDirectory() as tmp:
            project, tools, env = make_project(tmp)
            root = write_fallback(project)
            inv_path = write_inventory(tmp, inventory(["claude", "codex"], path=root))
            run = BranchRun()
            code, out, err = run_cascade(
                ["--inventory", inv_path, "--project-dir", project], env, run
            )
            self.assertEqual(code, 0, err)
            assert out is not None
            self.assertEqual(out["runtime"], {"ask": True, "host": "claude",
                             "runtimes": ["claude", "codex"], "not_selectable": [],
                             "recommended": "claude"})
            self.assertEqual(out["base_branch"],
                             {"branch": "main", "verified": True, "reason": None})
            indices = [i for i, argv in enumerate(run.argv_log) if "base-branch" in argv]
            self.assertEqual(len(indices), 1)
            argv = run.argv_log[indices[0]]
            assert tools is not None
            self.assertEqual(argv[0], "node")
            self.assertTrue(os.path.samefile(argv[1], tools))
            self.assertEqual(argv[2:], ["git", "base-branch", "--cwd", project])
            kw = run.kw_log[indices[0]]
            self.assertEqual(kw["timeout"], 30)
            self.assertIs(kw["capture_output"], True)
            self.assertEqual(kw["env"], env)
            self.assertEqual(out["mvp_rigor"], {"yes": "mvp", "no": "standard"})
            self.assertEqual(out["keys"]["mvp"],
                             [{"key": "workflow.mvp_mode", "source": gsd_docs.SOURCE_INSTALLED}])
            self.assertEqual([r["key"] for r in out["keys"]["ui"]],
                             ["workflow.ui_phase", "workflow.ui_review"])
            self.assertTrue(all(r["source"] == gsd_docs.SOURCE_INSTALLED
                                for r in out["keys"]["ui"]))
            self.assertEqual(out["keys"]["granularity"],
                             [{"key": "granularity", "source": gsd_docs.SOURCE_INSTALLED,
                               "values": ["coarse", "standard", "fine"]}])

    def test_global_gsd_core_is_not_run(self):
        with tempfile.TemporaryDirectory() as tmp:
            project, _tools, env = make_project(tmp, with_core=False)
            global_root = os.path.join(tmp, "home", ".claude", "gsd-core")
            make_gsd_install(global_root, version="1.22.0")
            inv_path = write_inventory(tmp, inventory(["claude"], path=global_root))
            run = BranchRun()
            code, out, err = run_cascade(
                ["--inventory", inv_path, "--project-dir", project], env, run
            )
            self.assertEqual(code, 0, err)
            assert out is not None
            self.assertEqual(out["base_branch"], {"branch": None, "verified": False,
                                                   "reason": "gsd-tools not project-local"})
            self.assertFalse(any("base-branch" in argv for argv in run.argv_log))
            self.assertFalse(any(argv and argv[0] == "node" for argv in run.argv_log))

    def test_mvp_mapping_is_pinned(self):
        self.assertEqual(cascade.MVP_RIGOR, {"yes": "mvp", "no": "standard"})
        self.assertTrue(all(value in presets.RIGORS for value in cascade.MVP_RIGOR.values()))
        self.assertEqual(cascade.GRANULARITIES, ("coarse", "standard", "fine"))
        self.assertEqual(cascade.CASCADE_KEYS, {"mvp": ("workflow.mvp_mode",),
                         "ui": ("workflow.ui_phase", "workflow.ui_review"),
                         "granularity": ("granularity",)})


class TestRuntimeQuestion(unittest.TestCase):
    def test_runtime_question_cases(self):
        cases = [
            ("claude", ["claude"], False, ["claude"], [], "claude"),
            ("claude", ["claude", "codex"], True, ["claude", "codex"], [], "claude"),
            ("codex", ["codex"], False, ["codex"], [], "codex"),
            ("codex", ["claude", "codex"], True, ["claude", "codex"], [], "claude"),
            ("claude", [], False, ["claude"], [], "claude"),
            ("opencode", ["pi"], True, ["opencode", "pi"], [], "opencode"),
            ("claude", ["claude", "copilot"], False, ["claude"], ["copilot"], "claude"),
            ("codex", ["copilot", "opencode"], True, ["codex", "opencode"], ["copilot"], "codex"),
        ]
        for host_name, installed, ask, runtimes, not_selectable, recommended in cases:
            with self.subTest(host=host_name, installed=installed):
                self.assertEqual(cascade.runtime_question({"host": host_name,
                                 "installed_runtimes": installed}),
                                 {"ask": ask, "host": host_name, "runtimes": runtimes,
                                  "not_selectable": not_selectable, "recommended": recommended})


class TestBaseBranch(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.project = os.path.join(tmp.name, "project")
        os.mkdir(self.project)
        self.tools = os.path.join(tmp.name, "gsd-tools.cjs")
        with open(self.tools, "w", encoding="utf-8") as fh:
            fh.write("")

    def call(self, run, node: str | None = "node", tools: str | None = "default"):
        deps = host.InventoryDeps(lambda name, **_kw: node if name == "node" else None,
                                  run, lambda: {"HOME": self.project, "PATH": ""})
        return cascade.base_branch(self.project, self.tools if tools == "default" else tools, deps)

    def test_verified_branch(self):
        run = BranchRun()
        self.assertEqual(self.call(run), {"branch": "main", "verified": True, "reason": None})
        self.assertEqual(run.kw_log[0]["env"], {"HOME": self.project, "PATH": ""})

    def test_unverified_marker(self):
        run = BranchRun(stderr="git-base-branch: defaulted to 'main' WITHOUT verifying "
                               "against this repository\n")
        self.assertEqual(self.call(run), {"branch": "main", "verified": False,
                                         "reason": "defaulted without verifying"})

    def test_last_line_wins(self):
        self.assertEqual(self.call(BranchRun(stdout="notice\nfeature/x\n")),
                         {"branch": "feature/x", "verified": True, "reason": None})

    def test_unreadable_output(self):
        self.assertEqual(self.call(BranchRun(stdout="not a branch name!\n")),
                         {"branch": None, "verified": False, "reason": "unreadable output"})

    def test_undecodable_output(self):
        exc = UnicodeDecodeError("utf-8", b"\xff", 0, 1, "invalid start byte")
        self.assertEqual(self.call(BranchRun(raise_exc=exc)),
                         {"branch": None, "verified": False, "reason": "unreadable output"})

    def test_non_zero_exit(self):
        self.assertEqual(self.call(BranchRun(returncode=1)),
                         {"branch": "main", "verified": False, "reason": "gsd-tools exited 1"})

    def test_timeout(self):
        run = BranchRun(raise_exc=subprocess.TimeoutExpired(cmd="node", timeout=30))
        self.assertEqual(self.call(run), {"branch": None, "verified": False, "reason": "timeout"})

    def test_os_error(self):
        self.assertEqual(self.call(BranchRun(raise_exc=OSError("exec failed"))),
                         {"branch": None, "verified": False, "reason": "gsd-tools unavailable"})

    def test_missing_node_or_tools(self):
        for kwargs in ({"node": None}, {"tools": None}):
            with self.subTest(kwargs=kwargs):
                run = BranchRun()
                self.assertEqual(self.call(run, **kwargs),
                                 {"branch": None, "verified": False,
                                  "reason": "gsd-tools unavailable"})
                self.assertEqual(run.argv_log, [])


class TestCascadeCli(unittest.TestCase):
    def test_offline_spawns_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            project, _, env = make_project(tmp)
            root = write_fallback(project)
            inv = write_inventory(tmp, inventory(["claude", "codex"], path=root))
            run = BranchRun()
            code, out, err = run_cascade(["--inventory", inv, "--project-dir", project,
                                           "--offline"], env, run)
            self.assertEqual(code, 0, err)
            assert out is not None
            self.assertEqual(out["base_branch"], {"branch": None, "verified": False,
                                                   "reason": "offline"})
            self.assertEqual(run.argv_log, [])

    def test_claude_only_project_gets_no_runtime_question(self):
        with tempfile.TemporaryDirectory() as tmp:
            project, _, env = make_project(tmp)
            inv = write_inventory(tmp, inventory(["claude"], path=write_fallback(project)))
            code, out, err = run_cascade(["--inventory", inv, "--project-dir", project],
                                         env, BranchRun())
            self.assertEqual(code, 0, err)
            assert out is not None
            self.assertIs(out["runtime"]["ask"], False)

    def test_unsupported_runtime_is_shown_not_offered(self):
        with tempfile.TemporaryDirectory() as tmp:
            project, _, env = make_project(tmp)
            inv = write_inventory(tmp, inventory(["claude", "copilot"],
                                                  path=write_fallback(project)))
            code, out, err = run_cascade(["--inventory", inv, "--project-dir", project],
                                         env, BranchRun())
            self.assertEqual(code, 0, err)
            assert out is not None
            self.assertEqual(out["runtime"], {"ask": False, "host": "claude",
                                              "runtimes": ["claude"],
                                              "not_selectable": ["copilot"],
                                              "recommended": "claude"})

    def test_gsd_core_other_than_the_inventory_is_not_run(self):
        with tempfile.TemporaryDirectory() as tmp:
            project, _, env = make_project(tmp)
            inv = write_inventory(tmp, inventory(["claude"],
                                                  path=os.path.join(tmp, "other", "gsd-core")))
            run = BranchRun()
            code, out, err = run_cascade(["--inventory", inv, "--project-dir", project], env, run)
            self.assertEqual(code, 0, err)
            assert out is not None
            self.assertEqual(out["base_branch"], {"branch": None, "verified": False,
                "reason": "gsd-core differs from the inventory; re-run inventory"})
            self.assertFalse(any("base-branch" in argv for argv in run.argv_log))

    def test_no_gsd_core_means_unavailable(self):
        with tempfile.TemporaryDirectory() as tmp:
            project, _, env = make_project(tmp, with_core=False)
            inv = write_inventory(tmp, inventory(["claude"]))
            code, out, err = run_cascade(["--inventory", inv, "--project-dir", project],
                                         env, BranchRun())
            self.assertEqual(code, 0, err)
            assert out is not None
            self.assertEqual(out["base_branch"]["reason"], "gsd-tools unavailable")

    def test_unreadable_inventory_exits_2(self):
        with tempfile.TemporaryDirectory() as tmp:
            project, _, env = make_project(tmp)
            inv = os.path.join(tmp, "inventory.json")
            with open(inv, "w", encoding="utf-8") as fh:
                fh.write("{not json")
            code, out, err = run_cascade(["--inventory", inv, "--project-dir", project],
                                         env, BranchRun())
            self.assertEqual(code, 2)
            self.assertIsNone(out)
            self.assertTrue(err.startswith("ai-kit-gsd-curated-config: "))

    def test_missing_project_dir_exits_2(self):
        with tempfile.TemporaryDirectory() as tmp:
            project, _, env = make_project(tmp)
            inv = write_inventory(tmp, inventory(["claude"]))
            code, out, err = run_cascade(["--inventory", inv, "--project-dir",
                                           os.path.join(project, "missing")], env, BranchRun())
            self.assertEqual(code, 2)
            self.assertIsNone(out)
            self.assertIn("is not a directory", err)


class TestKeySources(unittest.TestCase):
    def test_cached_tagged_docs_label_every_key(self):
        with tempfile.TemporaryDirectory() as tmp:
            project, _, env = make_project(tmp)
            body = "\n".join(TICK + key + TICK for key in
                             ("workflow.mvp_mode", "workflow.ui_phase", "workflow.ui_review",
                              "granularity")).encode("utf-8")
            rows = gsd_docs.read_docs(gsd_docs.DocsRequest(project, "1.22.0", None, False,
                                                           lambda url: body),
                                      ("docs/CONFIGURATION.md",))
            self.assertEqual(rows[0]["status"], "fetched")
            inv = write_inventory(tmp, inventory(["claude"], version="1.22.0", path=None))
            code, out, err = run_cascade(["--inventory", inv, "--project-dir", project,
                                           "--offline"], env, BranchRun())
            self.assertEqual(code, 0, err)
            assert out is not None
            for group in ("mvp", "ui", "granularity"):
                for row in out["keys"][group]:
                    self.assertEqual(row["source"], gsd_docs.SOURCE_CACHED)

    def test_nothing_known_is_unverified(self):
        with tempfile.TemporaryDirectory() as tmp:
            project, _, env = make_project(tmp)
            inv = write_inventory(tmp, inventory(["claude"], path=None))
            code, out, err = run_cascade(["--inventory", inv, "--project-dir", project,
                                           "--offline"], env, BranchRun())
            self.assertEqual(code, 0, err)
            assert out is not None
            for group in ("mvp", "ui", "granularity"):
                for row in out["keys"][group]:
                    self.assertEqual(row["source"], gsd_docs.SOURCE_UNVERIFIED)

    def test_missing_version_still_reports(self):
        with tempfile.TemporaryDirectory() as tmp:
            project, _, env = make_project(tmp)
            inv = write_inventory(tmp, inventory(["claude"], version=None,
                                                  path=write_fallback(project)))
            code, out, err = run_cascade(["--inventory", inv, "--project-dir", project,
                                           "--offline"], env, BranchRun())
            self.assertEqual(code, 0, err)
            assert out is not None
            self.assertEqual(out["keys"]["mvp"][0]["source"], gsd_docs.SOURCE_INSTALLED)


if __name__ == "__main__":
    unittest.main()
