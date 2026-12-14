import contextlib
import importlib.util
import io
import json
import os
import py_compile
import shutil
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

SETUP = Path(__file__).resolve().parents[1] / "tools" / "setup.py"
spec = importlib.util.spec_from_file_location("setup_dist_sync", SETUP)
assert spec is not None and spec.loader is not None
setup = importlib.util.module_from_spec(spec)
spec.loader.exec_module(setup)


def _skill(root, name, body="body\n", mode=0o644):
    folder = root / name
    folder.mkdir()
    text = f"---\nname: {name}\ndescription: demo\n---\n{body}"
    (folder / "SKILL.md").write_text(text)
    (folder / "SKILL.md").chmod(mode)
    return folder


def _record(skills):
    snap = setup.dist_snapshot(skills)
    (skills / ".dist-manifest.json").write_text(json.dumps(snap, indent=2, sort_keys=True) + "\n")
    (skills / ".dist-manifest.json").chmod(0o644)


class DistSyncTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.install = Path(self.tmp.name) / "install"
        self.skills = self.install / "dist" / "skills"
        self.skills.mkdir(parents=True)
        _skill(self.skills, "alpha")
        _skill(self.skills, "beta", mode=0o755)
        _record(self.skills)

    def test_snapshot_matches_phase52_and_rejects_links(self):
        snap = setup.dist_snapshot(self.skills)
        self.assertEqual(snap["alpha"]["type"], "directory")
        self.assertIn("mode", snap["alpha"])
        self.assertEqual(set(snap["alpha/SKILL.md"]), {"type", "mode", "sha256"})
        link = self.skills / "alpha" / "link"
        link.symlink_to("SKILL.md")
        with self.assertRaises(ValueError):
            setup.dist_snapshot(self.skills)
        link.unlink()
        special = self.skills / "fifo"
        os.mkfifo(special)
        with self.assertRaises(ValueError):
            setup.dist_snapshot(self.skills)

    def test_inventory_requires_exact_record_and_canonical_name(self):
        inventory, dist = setup.dist_inventory(self.install)
        self.assertEqual(set(inventory), {"alpha", "beta"})
        self.assertEqual(dist, self.skills.resolve())
        self.assertNotIn(".dist-manifest.json", inventory["alpha"])
        self.assertEqual(inventory["beta"]["SKILL.md"]["mode"] & 0o777, 0o755)
        (self.skills / "alpha" / "extra").write_text("x")
        with self.assertRaises(ValueError):
            setup.dist_inventory(self.install)
        (self.skills / "alpha" / "extra").unlink()
        bad = self.skills / "Alpha"
        shutil.copytree(self.skills / "alpha", bad)
        _record(self.skills)
        with self.assertRaises(ValueError):
            setup.dist_inventory(self.install)
        shutil.rmtree(bad)
        (self.skills / "alpha" / "SKILL.md").write_text("---\nname: other\n---\n")
        _record(self.skills)
        with self.assertRaises(ValueError):
            setup.dist_inventory(self.install)

    def _fake_run(self, calls):
        def run(argv, **kwargs):
            calls.append((argv, kwargs))
            home = Path(kwargs["env"]["HOME"])
            agent = argv[argv.index("--agent") + 1]
            dest = home / (".claude/skills" if agent == "claude-code" else ".agents/skills")
            dest.mkdir(parents=True)
            for name in argv[argv.index("--skill") + 1:]:
                shutil.copytree(self.skills / name, dest / name, symlinks=False)
            return subprocess_result()
        return run

    def test_stage_verifies_and_cleans(self):
        calls = []
        env = {"TMPDIR": self.tmp.name, "SECRET_TOKEN": "nope", "HOME": "/should-not-leak",
               "PATH": "/custom/bin:/usr/bin", "NPM_CONFIG_OFFLINE": "true"}
        selected = {"claude": ["beta", "alpha"], "opencode": ["alpha"], "codex": []}
        with mock.patch.dict(os.environ, env, clear=True), \
                mock.patch.object(setup.subprocess, "run", self._fake_run(calls)), \
                setup.stage_dist_install(self.install, selected) as produced:
            self.assertEqual(set(produced), {"claude", "opencode"})
            self.assertTrue((produced["claude"] / "alpha" / "SKILL.md").is_file())
            staging = produced["claude"].parents[2]
            self.assertTrue(staging.is_dir())
        self.assertFalse(staging.exists())
        self.assertEqual(len(calls), 2)
        argv, kwargs = calls[0]
        expected = ["npx", "--yes", "skills@1.9.0", "add", str(self.skills.resolve()),
                    "--agent", "claude-code", "--global", "--copy"]
        self.assertEqual(argv[:9], expected)
        self.assertEqual(argv[argv.index("--skill") + 1:], ["alpha", "beta"])
        self.assertEqual(kwargs["umask"], 0o022)
        self.assertTrue(kwargs["check"])
        self.assertNotIn("SECRET_TOKEN", kwargs["env"])
        leaked = [key for key, value in kwargs["env"].items() if value == "/should-not-leak"]
        self.assertNotIn("HOME", leaked)
        self.assertEqual(kwargs["env"]["GIT_CONFIG_NOSYSTEM"], "1")
        self.assertEqual(kwargs["env"]["DO_NOT_TRACK"], "1")
        self.assertEqual(kwargs["env"]["PATH"], env["PATH"])
        self.assertNotIn("NPM_CONFIG_OFFLINE", kwargs["env"])
        self.assertNotEqual(kwargs["env"]["npm_config_globalconfig"],
                            kwargs["env"]["npm_config_userconfig"])
        self.assertTrue(str(kwargs["cwd"]).startswith(self.tmp.name))

    def test_stage_capture_relays_and_failure_cleans(self):
        stdout, stderr = io.StringIO(), io.StringIO()
        calls = []
        with mock.patch.dict(os.environ, {"TMPDIR": self.tmp.name}, clear=True), \
                mock.patch.object(setup.subprocess, "run", self._fake_run(calls)), \
                contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr), \
                setup.stage_dist_install(self.install, {"pi": ["alpha"]}, capture=True):
            pass
        self.assertEqual((stdout.getvalue(), stderr.getvalue()), ("out", "err"))
        self.assertTrue(calls[0][1]["text"])
        self.assertEqual(calls[0][1]["errors"], "replace")
        stdout, stderr = io.StringIO(), io.StringIO()
        def boom(argv, **kwargs):
            raise setup.subprocess.CalledProcessError(
                1, argv, output="failed out", stderr="failed err")
        with mock.patch.dict(os.environ, {"TMPDIR": self.tmp.name}, clear=True), \
                mock.patch.object(setup.subprocess, "run", boom), \
                contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr), \
                self.assertRaises(setup.subprocess.CalledProcessError), \
                setup.stage_dist_install(self.install, {"pi": ["alpha"]}, capture=True):
            pass
        self.assertEqual((stdout.getvalue(), stderr.getvalue()), ("failed out", "failed err"))
        leftovers = [p for p in Path(self.tmp.name).iterdir() if p.name != "install"]
        self.assertEqual(leftovers, [])

    def test_inventory_accepts_checkout_alias_but_rejects_symlinked_skills(self):
        alias = Path(self.tmp.name) / "alias"
        alias.symlink_to(self.install, target_is_directory=True)
        self.assertEqual(set(setup.dist_inventory(alias)[0]), {"alpha", "beta"})
        target = self.install / "dist" / "real-skills"
        self.skills.rename(target)
        self.skills.symlink_to(target, target_is_directory=True)
        with self.assertRaises(ValueError):
            setup.dist_inventory(self.install)

    def test_stage_rejects_extra_entries(self):
        for kind in ("file", "symlink", "fifo"):
            with self.subTest(kind=kind):
                fake = self._fake_run([])
                def run(argv, *, fake=fake, kind=kind, **kwargs):
                    result = fake(argv, **kwargs)
                    extra = Path(kwargs["env"]["HOME"]) / ".agents/skills/extra"
                    if kind == "file":
                        extra.write_text("unexpected")
                    elif kind == "symlink":
                        extra.symlink_to("alpha")
                    else:
                        os.mkfifo(extra)
                    return result
                with mock.patch.object(setup.subprocess, "run", run), \
                        self.assertRaises(ValueError), \
                        setup.stage_dist_install(self.install, {"pi": ["alpha"]}):
                    pass

    def test_stage_explicit_offline(self):
        calls = []
        with mock.patch.object(setup.subprocess, "run", self._fake_run(calls)), \
                setup.stage_dist_install(self.install, {"pi": ["alpha"]}, offline=True):
            pass
        self.assertEqual(calls[0][1]["env"]["NPM_CONFIG_OFFLINE"], "true")


class DistTransactionTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        root = Path(self.tmp.name)
        self.home = root / "home"
        self.paths = SimpleNamespace(
            home=self.home, install_dir=root / "install", claude_dir=self.home / ".claude",
            pi_dir=self.home / ".pi" / "agent", config_dir=self.home / ".config" / "ai-kit",
        )
        self.skills = self.paths.install_dir / "dist" / "skills"
        self.skills.mkdir(parents=True)
        _skill(self.skills, "alpha")
        _skill(self.skills, "beta")
        _record(self.skills)
        self.inventory = set(setup.dist_inventory(self.paths.install_dir)[0])
        self.calls = []
        self.engine = setup._sibling("dist_skill_sync")
        self.ctx = self.engine.SyncContext(
            self.paths, self.home, lambda host: self.inventory, self.stage,
            setup._atomic_write_json,
        )
        self.cli = mock.patch.object(
            setup.subprocess, "run", side_effect=AssertionError("CLI called"))
        self.cli.start()
        self.addCleanup(self.cli.stop)

    def stage(self, host, names, destination):
        self.calls.append((host, tuple(names)))
        self.assertLessEqual(set(names), self.inventory)
        for name in names:
            shutil.copytree(self.skills / name, destination / name)

    def sync(self, selected, **kwargs):
        return self.engine.sync(self.ctx, selected, **kwargs)

    def groups(self, value):
        manifest = self.paths.install_dir / "tools" / "dist_manifest.json"
        manifest.parent.mkdir(exist_ok=True)
        manifest.write_text(json.dumps({"groups": value}))

    def test_executor_upgrade_replays_old_selection_and_dependencies(self):
        old = "ai-kit-spec-execute-superpowers"
        new = "ai-kit-spec-execute"
        for name in (old, new, "provider"):
            _skill(self.skills, name)
        self.inventory.update((old, new, "provider"))
        for names in ([old], [new], [old, new]):
            with self.subTest(names=names):
                shutil.rmtree(self.home, ignore_errors=True)
                if not (self.skills / old).exists():
                    _skill(self.skills, old)
                    self.inventory.add(old)
                self.sync({"claude": names})
                shutil.rmtree(self.skills / old)
                self.inventory.remove(old)
                (self.skills / ".dist-manifest.json").unlink()
                _record(self.skills)
                self.groups({new: ["provider"]})
                env = {"HOME": str(self.home), "AI_KIT_DIR": str(self.paths.install_dir)}
                @contextlib.contextmanager
                def stage(_install_dir, selected, capture=False):
                    yield {host: self.skills for host in selected}
                with mock.patch.dict(os.environ, env, clear=True), \
                        mock.patch.object(setup, "stage_dist_install", stage), \
                        contextlib.redirect_stdout(io.StringIO()):
                    self.assertEqual(setup.main(["--headless"]), 0)
                    self.assertEqual(setup.main(["--headless"]), 0)
                root = self.paths.claude_dir / "skills"
                self.assertTrue((root / new / "SKILL.md").is_file())
                self.assertTrue((root / "provider" / "SKILL.md").is_file())
                self.assertFalse(os.path.lexists(root / old))
                self.assertEqual(self.engine.recorded_selection(self.paths)["claude"],
                                 ["ai-kit-spec-execute", "provider"])
                shutil.rmtree(self.home)
                _skill(self.skills, old)
                self.inventory.add(old)
                (self.skills / ".dist-manifest.json").unlink()
                _record(self.skills)

    def test_executor_bare_legacy_link_and_explicit_alias(self):
        old, new = "ai-kit-spec-execute-superpowers", "ai-kit-spec-execute"
        _skill(self.skills, new)
        (self.skills / ".dist-manifest.json").unlink()
        _record(self.skills)
        self.groups({new: ["alpha"]})
        root = self.paths.claude_dir / "skills"
        root.mkdir(parents=True)
        (root / old).symlink_to(self.paths.install_dir / "skills" / old)
        env = {"HOME": str(self.home), "AI_KIT_DIR": str(self.paths.install_dir)}
        work = Path(self.tmp.name) / "work"
        work.mkdir()
        @contextlib.contextmanager
        def stage(_install_dir, selected, capture=False):
            yield {host: self.skills for host in selected}
        previous = Path.cwd()
        try:
            os.chdir(work)
            with mock.patch.dict(os.environ, env, clear=True), \
                    mock.patch.object(setup, "stage_dist_install", stage), \
                    contextlib.redirect_stdout(io.StringIO()), \
                    contextlib.redirect_stderr(io.StringIO()):
                self.assertIn(new, setup._recorded_wizard_skills(self.paths))
                self.assertEqual(setup.main(["--headless"]), 0)
                self.assertEqual(setup.main(["--headless", "--skills", old]), 0)
        finally:
            os.chdir(previous)
        self.assertFalse(os.path.lexists(root / old))
        self.assertTrue((root / new / "SKILL.md").is_file())
        self.assertTrue((root / "alpha" / "SKILL.md").is_file())
        self.assertEqual(list(work.iterdir()), [])

    def test_wizard_preserves_requested_host_executor_across_migration(self):
        old, new = "ai-kit-spec-execute-superpowers", "ai-kit-spec-execute"
        for name in (old, new):
            _skill(self.skills, name)
            self.inventory.add(name)
        work = Path(self.tmp.name) / "work"
        work.mkdir()
        previous = Path.cwd()
        try:
            os.chdir(work)
            for host in ("codex", "opencode", "cursor"):
                for kind in ("owned", "link"):
                    with self.subTest(host=host, kind=kind):
                        shutil.rmtree(self.home, ignore_errors=True)
                        if not (self.skills / old).exists():
                            _skill(self.skills, old)
                        self.inventory.add(old)
                        host_skills = ["beta", old] if kind == "owned" else ["beta"]
                        self.sync({"claude": ["alpha"], host: host_skills})
                        root = self.home / ".agents/skills"
                        if kind == "link":
                            root.mkdir(parents=True, exist_ok=True)
                            (root / old).symlink_to(self.paths.install_dir / "skills" / old)
                        shutil.rmtree(self.skills / old)
                        self.inventory.remove(old)
                        (self.skills / ".dist-manifest.json").unlink()
                        _record(self.skills)
                        env = {"HOME": str(self.home), "AI_KIT_SKILL_HOSTS": host}
                        entries = {cat: [] for cat in setup.CATEGORIES}
                        entries["skills"] = [(name, "") for name in ("alpha", new, "beta")]
                        installed = {cat: set() for cat in setup.CATEGORIES}
                        with mock.patch.dict(os.environ, env, clear=True):
                            installed["skills"] = setup._recorded_wizard_skills(
                                self.paths, env, {"alpha"})
                        selected = setup._default_selection(entries, installed)["skills"]
                        self.assertEqual(selected, {"beta", new})
                        @contextlib.contextmanager
                        def stage(_install_dir, requested, capture=False):
                            yield {key: self.skills for key in requested}
                        with mock.patch.object(setup, "stage_dist_install", stage), \
                                contextlib.redirect_stdout(io.StringIO()):
                            setup._dist_sync(self.paths, env, {host: sorted(selected)}, False,
                                             reconcile=True)
                            self.assertFalse(os.path.lexists(root / old))
                            self.assertTrue((root / new / "SKILL.md").is_file())
                            reopened = setup._recorded_wizard_skills(self.paths, env)
                            self.assertEqual(reopened, {"beta", new})
                            setup._dist_sync(self.paths, env, {host: ["beta"]}, False,
                                             reconcile=True)
                        self.assertTrue((root / "beta" / "SKILL.md").is_file())
                        self.assertFalse(os.path.lexists(root / new))
                        self.assertNotIn(new, self.engine.recorded_selection(self.paths)[host])
            self.assertEqual(list(work.iterdir()), [])
        finally:
            os.chdir(previous)

    def test_wizard_ignores_unrequested_and_pi_executor_selections(self):
        old = self.engine.OLD_EXECUTOR
        _skill(self.skills, old)
        self.inventory.add(old)
        self.sync({"claude": ["alpha"], "pi": [old], "codex": [old]})
        for hosts in ("claude", "pi", "claude,pi"):
            with self.subTest(hosts=hosts):
                env = {"HOME": str(self.home), "AI_KIT_SKILL_HOSTS": hosts}
                expected = {"alpha"} if "claude" in hosts else set()
                self.assertEqual(setup._recorded_wizard_skills(self.paths, env), expected)

    def test_wizard_shared_root_legacy_does_not_import_other_selections(self):
        old, new = self.engine.OLD_EXECUTOR, self.engine.EXECUTOR
        _skill(self.skills, old)
        self.inventory.add(old)
        self.sync({"claude": ["alpha"], "codex": [old, "alpha"], "opencode": ["beta"]})
        env = {"HOME": str(self.home), "AI_KIT_SKILL_HOSTS": "opencode"}
        self.assertEqual(setup._recorded_wizard_skills(self.paths, env, {"alpha"}),
                         {"beta", new})

    def test_reconcile_shared_root_migrates_old_and_preserves_other_selection(self):
        old, new = self.engine.OLD_EXECUTOR, self.engine.EXECUTOR
        for name in (old, new):
            _skill(self.skills, name)
            self.inventory.add(name)
        self.sync({"codex": [old, "beta"]})
        shutil.rmtree(self.skills / old)
        (self.skills / ".dist-manifest.json").unlink()
        _record(self.skills)
        @contextlib.contextmanager
        def stage(_install_dir, selected, capture=False):
            yield {host: self.skills for host in selected}
        with mock.patch.object(setup, "stage_dist_install", stage), \
                contextlib.redirect_stdout(io.StringIO()):
            setup._dist_sync(self.paths, {"HOME": str(self.home)},
                             {"opencode": [new]}, False, reconcile=True)
        root = self.home / ".agents/skills"
        self.assertFalse(os.path.lexists(root / old))
        self.assertTrue((root / "beta" / "SKILL.md").is_file())
        self.assertTrue((root / new / "SKILL.md").is_file())
        self.assertEqual(self.engine.recorded_selection(self.paths)["codex"], [new, "beta"])
        self.assertEqual(sum(p.name == new for p in root.iterdir()), 1)

    def test_reconcile_uninstalls_owned_skill_beside_foreign_old_directory(self):
        old = self.engine.OLD_EXECUTOR
        self.sync({"codex": ["beta"]})
        root = self.home / ".agents/skills"
        foreign = _skill(root, old, body="foreign\n")
        self.sync({"codex": []}, reconcile=True)
        self.assertFalse(os.path.lexists(root / "beta"))
        self.assertIn("foreign", (foreign / "SKILL.md").read_text())

    def test_executor_migration_refuses_foreign_and_modified_content(self):
        old, new = "ai-kit-spec-execute-superpowers", "ai-kit-spec-execute"
        for name in (old, new):
            _skill(self.skills, name)
            self.inventory.add(name)
        self.sync({"claude": [old]})
        self.inventory.remove(old)
        target = self.paths.claude_dir / "skills" / old
        ledger = self.paths.config_dir / "skills-sync.json"
        before = ledger.read_bytes()
        (target / "SKILL.md").write_text("user edit")
        with self.assertRaisesRegex(ValueError, "modified owned skill"):
            self.sync({"codex": ["alpha"]})
        self.assertEqual((target / "SKILL.md").read_text(), "user edit")
        self.assertEqual(ledger.read_bytes(), before)
        shutil.rmtree(target)
        for kind in ("file", "symlink"):
            if kind == "file":
                target.write_text("foreign")
            else:
                target.symlink_to(Path(self.tmp.name) / "foreign")
            with self.assertRaisesRegex(ValueError, "modified owned skill"):
                self.sync({"codex": ["alpha"]})
            self.assertTrue(os.path.lexists(target))
            self.assertEqual(ledger.read_bytes(), before)
            target.unlink()

    def test_reconcile_removes_legacy_without_readding_executor(self):
        old, new = "ai-kit-spec-execute-superpowers", "ai-kit-spec-execute"
        for name in (old, new):
            _skill(self.skills, name)
            self.inventory.add(name)
        self.sync({"claude": [old]})
        shutil.rmtree(self.skills / old)
        (self.skills / ".dist-manifest.json").unlink()
        _record(self.skills)
        with contextlib.redirect_stdout(io.StringIO()):
            setup._dist_sync(self.paths, {"HOME": str(self.home)}, {"claude": []},
                             False, reconcile=True)
        root = self.paths.claude_dir / "skills"
        self.assertFalse(os.path.lexists(root / old))
        self.assertFalse(os.path.lexists(root / new))
        self.assertEqual(self.engine.recorded_selection(self.paths)["claude"], [])

    def test_additive_other_host_migrates_but_unrelated_reconcile_preserves_intent(self):
        old, new = "ai-kit-spec-execute-superpowers", "ai-kit-spec-execute"
        for name in (old, new):
            _skill(self.skills, name)
            self.inventory.add(name)
        self.sync({"claude": [old]})
        shutil.rmtree(self.skills / old)
        (self.skills / ".dist-manifest.json").unlink()
        _record(self.skills)
        env = {"HOME": str(self.home)}
        @contextlib.contextmanager
        def stage(_install_dir, selected, capture=False):
            yield {host: self.skills for host in selected}
        with mock.patch.object(setup, "stage_dist_install", stage), \
                contextlib.redirect_stdout(io.StringIO()):
            setup._dist_sync(self.paths, env, {"codex": []}, False, reconcile=True)
            self.assertIn(old, self.engine.recorded_selection(self.paths)["claude"])
            self.assertTrue((self.paths.claude_dir / "skills" / old).is_dir())
            setup._dist_sync(self.paths, env, {"codex": ["alpha"]}, False)
        self.assertIn(new, self.engine.recorded_selection(self.paths)["claude"])
        self.assertTrue((self.paths.claude_dir / "skills" / new).is_dir())
        self.assertFalse(os.path.lexists(self.paths.claude_dir / "skills" / old))

    def test_pi_recorded_executor_refuses_migration_and_stays_bounded(self):
        old, new = "ai-kit-spec-execute-superpowers", "ai-kit-spec-execute"
        for name in (old, new):
            _skill(self.skills, name)
            self.inventory.add(name)
        self.sync({"pi": [old]})
        shutil.rmtree(self.skills / old)
        (self.skills / ".dist-manifest.json").unlink()
        _record(self.skills)
        self.groups({new: ["alpha"]})
        env = {"HOME": str(self.home)}
        @contextlib.contextmanager
        def stage(_install_dir, selected, capture=False):
            yield {host: self.skills for host in selected}
        ledger = self.paths.config_dir / "skills-sync.json"
        before = ledger.read_bytes()
        target = self.paths.pi_dir / "skills" / old / "SKILL.md"
        content = target.read_bytes()
        with mock.patch.object(setup, "stage_dist_install", stage), \
                contextlib.redirect_stdout(io.StringIO()), \
                self.assertRaisesRegex(ValueError, "not eligible"):
            setup._dist_sync(self.paths, env, {"codex": ["beta"]}, False)
        self.assertEqual(ledger.read_bytes(), before)
        self.assertEqual(target.read_bytes(), content)
        self.assertEqual(setup._dist_selection([new, "beta"], ["pi"]), {"pi": []})

    def test_missing_canonical_does_not_erase_recorded_executor(self):
        old = "ai-kit-spec-execute-superpowers"
        _skill(self.skills, old)
        self.inventory.add(old)
        self.sync({"claude": [old]})
        shutil.rmtree(self.skills / old)
        (self.skills / ".dist-manifest.json").unlink()
        _record(self.skills)
        ledger = self.paths.config_dir / "skills-sync.json"
        before = ledger.read_bytes()
        with self.assertRaisesRegex(ValueError, "canonical executor missing"):
            setup._dist_sync(self.paths, {"HOME": str(self.home)}, {"codex": ["alpha"]}, False)
        self.assertEqual(ledger.read_bytes(), before)
        self.assertTrue((self.paths.claude_dir / "skills" / old).is_dir())

    def test_bare_replay_includes_link_on_another_host(self):
        old, new = "ai-kit-spec-execute-superpowers", "ai-kit-spec-execute"
        _skill(self.skills, new)
        (self.skills / ".dist-manifest.json").unlink()
        _record(self.skills)
        self.sync({"codex": ["alpha"]})
        root = self.paths.claude_dir / "skills"
        root.mkdir(parents=True)
        (root / old).symlink_to(self.paths.install_dir / "dist" / "skills" / old)
        @contextlib.contextmanager
        def stage(_install_dir, selected, capture=False):
            yield {host: self.skills for host in selected}
        with mock.patch.object(setup, "stage_dist_install", stage), \
                contextlib.redirect_stdout(io.StringIO()):
            ok, chosen = setup._headless_dist_skills(
                self.paths, {"HOME": str(self.home)}, None, False, True)
        self.assertTrue(ok)
        self.assertIn(new, chosen)
        self.assertFalse(os.path.lexists(root / old))
        self.assertTrue((root / new / "SKILL.md").is_file())
        self.assertTrue((self.home / ".agents/skills/alpha/SKILL.md").is_file())

    def test_generated_bytecode_does_not_modify_owned_skill(self):
        (self.skills / "alpha" / "module.py").write_text("value = 1\n")
        self.sync({"claude": ["alpha"]})
        root = self.paths.claude_dir / "skills" / "alpha"
        py_compile.compile(str(root / "module.py"), doraise=True)
        self.sync({"claude": ["alpha"]})
        py_compile.compile(str(root / "module.py"), doraise=True)
        extra = root / "__pycache__" / "unrelated.txt"
        extra.write_text("keep")
        with self.assertRaisesRegex(ValueError, "modified owned skill"):
            self.sync({"claude": ["alpha"]})
        self.assertEqual(extra.read_text(), "keep")
        extra.unlink()
        extra.symlink_to(root / "module.py")
        with self.assertRaises(ValueError):
            self.sync({"claude": ["alpha"]})
        self.assertTrue(extra.is_symlink())
        extra.unlink()
        (root / "module.py").write_text("value = 2\n")
        with self.assertRaisesRegex(ValueError, "modified owned skill"):
            self.sync({"claude": ["alpha"]})

    def test_component_only_does_not_replay_legacy_link(self):
        old = "ai-kit-spec-execute-superpowers"
        root = self.paths.claude_dir / "skills"
        root.mkdir(parents=True)
        link = root / old
        link.symlink_to(self.paths.install_dir / "skills" / old)
        ok, chosen = setup._headless_dist_skills(
            self.paths, {"HOME": str(self.home)}, None, False, False)
        self.assertTrue(ok)
        self.assertIsNone(chosen)
        self.assertTrue(link.is_symlink())
        self.assertFalse(self.paths.config_dir.exists())

    def test_dependency_chain_preview_and_no_stage(self):
        _skill(self.skills, "gamma")
        (self.skills / ".dist-manifest.json").unlink()
        _record(self.skills)
        self.groups({"alpha": ["beta"], "beta": ["gamma"], "gamma": ["alpha"]})
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertTrue(setup._dist_sync(self.paths, {"HOME": str(self.home)},
                                             {"claude": ["alpha"]}, True))
        self.assertIn("claude add provider beta required by alpha", out.getvalue())
        self.assertIn("claude add provider gamma required by beta", out.getvalue())
        self.assertEqual(out.getvalue().count("add provider"), 2)
        self.assertFalse(self.home.exists())

    def test_shared_provider_is_deduplicated_per_host(self):
        _skill(self.skills, "gamma")
        (self.skills / ".dist-manifest.json").unlink()
        _record(self.skills)
        self.groups({"alpha": ["gamma"], "beta": ["gamma"]})
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            setup._dist_sync(self.paths, {"HOME": str(self.home)},
                             {"claude": ["alpha", "beta"], "codex": ["beta"]}, True)
        additions = [line for line in out.getvalue().splitlines() if "add provider" in line]
        self.assertEqual(len(additions), 2)
        self.assertTrue(any("claude" in line and "gamma" in line and "alpha" in line
                            for line in additions))
        self.assertTrue(any("codex" in line and "gamma" in line and "beta" in line
                            for line in additions))

    def test_pi_provider_outside_allowlist_is_eligible_but_not_a_default_root(self):
        _skill(self.skills, "ai-kit-session-wake")
        (self.skills / ".dist-manifest.json").unlink()
        _record(self.skills)
        self.groups({"ai-kit-session-wake": ["alpha"]})
        selected = setup._dist_selection(["ai-kit-session-wake", "beta"], ["pi"])
        self.assertEqual(selected, {"pi": ["ai-kit-session-wake"]})
        ctx = setup._dist_sync_context(self.paths, {"HOME": str(self.home)})
        self.assertEqual(ctx.inventory("pi"), {"ai-kit-session-wake", "alpha"})
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            setup._dist_sync(self.paths, {"HOME": str(self.home)}, selected, True)
        self.assertIn("pi add provider alpha required by ai-kit-session-wake", out.getvalue())
        self.assertNotIn("beta", out.getvalue())
        self.assertFalse(self.home.exists())

    def test_sync_stages_expanded_selection_only_for_requested_hosts(self):
        self.groups({"alpha": ["beta"]})
        calls = []

        @contextlib.contextmanager
        def stage(install_dir, selected, capture=False):
            self.assertEqual(install_dir, self.paths.install_dir)
            calls.append(selected)
            yield {host: self.skills for host in selected}

        with mock.patch.object(setup, "stage_dist_install", stage), \
                contextlib.redirect_stdout(io.StringIO()):
            setup._dist_sync(self.paths, {"HOME": str(self.home)},
                             {"claude": ["alpha"]}, False)
        self.assertEqual(calls, [{"claude": ["alpha", "beta"]}])
        self.assertTrue((self.paths.claude_dir / "skills" / "beta" / "SKILL.md").is_file())
        self.assertFalse((self.home / ".agents" / "skills").exists())

    def test_invalid_groups_fail_before_writes_or_staging(self):
        for groups in ([], {"alpha": "beta"}, {"alpha": ["missing"]},
                       {"missing": ["alpha"]}, {"alpha": ["../beta"]},
                       {"alpha": [None]}, {"Alpha": []}):
            with self.subTest(groups=groups):
                self.groups(groups)
                with self.assertRaises(ValueError):
                    setup._dist_sync(self.paths, {"HOME": str(self.home)},
                                     {"claude": ["alpha"]}, False)
                self.assertFalse(self.home.exists())

    def test_default_hosts_only_include_existing_pi(self):
        env = {"HOME": str(self.home)}
        self.assertEqual(setup._skill_hosts(env), ["claude"])
        self.paths.pi_dir.mkdir(parents=True)
        self.assertEqual(setup._skill_hosts(env), ["claude", "pi"])
        self.assertEqual(setup._skill_hosts({**env, "AI_KIT_SKILL_HOSTS": "pi"}), ["pi"])

    def test_modern_wizard_failure_returns_nonzero_without_success(self):
        env = {"HOME": str(self.home), "AI_KIT_DIR": str(self.paths.install_dir)}
        result = SimpleNamespace(state={}, ok=False, log="stage failed")
        out = io.StringIO()
        with mock.patch.object(setup, "launch_wizard", return_value=result), \
                contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            code = setup.cmd_install(env, None, False)
        self.assertEqual(code, 1)
        self.assertNotIn("ai-kit installed at", out.getvalue())

    def test_headless_replays_only_without_explicit_actions(self):
        self.sync({"claude": ["alpha"]})
        target = self.paths.claude_dir / "skills" / "alpha" / "SKILL.md"
        shutil.rmtree(target.parent)
        env = {"HOME": str(self.home), "AI_KIT_DIR": str(self.paths.install_dir)}
        rules = self.home / ".claude" / "CLAUDE.md"
        rules.write_text("# Instructions\n")
        with mock.patch.dict(os.environ, env, clear=True), \
                contextlib.redirect_stdout(io.StringIO()), \
                contextlib.redirect_stderr(io.StringIO()):
            for action in ("--with-global-rules", "--with-hooks=", "--examples=none"):
                with self.subTest(action=action):
                    self.assertEqual(setup.main(["--headless", action]), 0)
                    self.assertFalse(target.exists())
            @contextlib.contextmanager
            def stage(_install_dir, selected, capture=False):
                yield {host: self.skills for host in selected}

            with mock.patch.object(setup, "stage_dist_install", stage):
                self.assertEqual(setup.main(["--headless"]), 0)
            self.assertTrue(target.is_file())

    def test_modern_replace_refused_without_changes(self):
        env = {"HOME": str(self.home), "AI_KIT_DIR": str(self.paths.install_dir)}
        with contextlib.redirect_stderr(io.StringIO()), contextlib.redirect_stdout(io.StringIO()):
            result = setup.cmd_install_headless(env, False, "alpha", None, False,
                                                replace_existing=True)
        self.assertNotEqual(result, 0)
        self.assertFalse(self.home.exists())

    def test_dry_run_does_not_write_or_stage(self):
        def snapshot():
            return {p.relative_to(self.tmp.name): p.read_bytes() if p.is_file() else None
                    for p in Path(self.tmp.name).rglob("*")}
        before = snapshot()
        self.assertTrue(self.sync({"claude": ["alpha"], "codex": ["beta"]}, dry=True))
        self.assertEqual(before, snapshot())
        self.assertFalse(self.home.exists())
        self.assertEqual(self.calls, [])

    def test_foreign_claude_directory_and_symlink_block_before_stage(self):
        root = self.paths.claude_dir / "skills"
        root.mkdir(parents=True)
        adjacent = root / "unrelated.txt"
        adjacent.write_text("keep")
        foreign = Path(self.tmp.name) / "foreign"
        foreign.mkdir()
        (foreign / "SKILL.md").write_text("foreign")
        target = root / "alpha"
        for kind in ("directory", "symlink"):
            with self.subTest(kind=kind):
                if kind == "directory":
                    shutil.copytree(foreign, target)
                else:
                    target.symlink_to(foreign, target_is_directory=True)
                with self.assertRaisesRegex(ValueError, "foreign skill blocks sync"):
                    self.sync({"claude": ["alpha"]})
                self.assertEqual((target / "SKILL.md").read_text(), "foreign")
                self.assertEqual(target.is_symlink(), kind == "symlink")
                if kind == "symlink":
                    self.assertEqual(os.readlink(target), str(foreign))
                    target.unlink()
                else:
                    shutil.rmtree(target)
                self.assertEqual(adjacent.read_text(), "keep")
                self.assertEqual(self.calls, [])
                self.assertFalse(self.paths.config_dir.exists())

    def test_retired_fold_links_removed_only_from_selected_roots(self):
        name = "ai-kit-commit-fold"
        roots = [self.paths.claude_dir / "skills", self.paths.pi_dir / "skills",
                 self.home / ".agents" / "skills"]
        for root in roots:
            root.mkdir(parents=True)
            (root / name).symlink_to(self.paths.install_dir / "skills" / name)
        self.sync({"claude": [], "pi": []})
        for root in roots[:2]:
            self.assertFalse(os.path.lexists(root / name))
        self.assertTrue((roots[2] / name).is_symlink())

    def test_retired_fold_foreign_links_are_preserved(self):
        name = "ai-kit-commit-fold"
        foreign = Path(self.tmp.name) / "foreign" / name
        roots = [self.paths.claude_dir / "skills", self.paths.pi_dir / "skills"]
        for root in roots:
            root.mkdir(parents=True)
            (root / name).symlink_to(foreign)
        self.sync({"claude": [], "pi": []})
        for root in roots:
            self.assertTrue((root / name).is_symlink())
            self.assertEqual(os.readlink(root / name), str(foreign))

    def test_fresh_explicit_pi_directory_gets_shared_skill_exclusion(self):
        self.paths.pi_dir = Path(self.tmp.name) / "custom" / "pi-agent"
        settings = self.paths.pi_dir / "settings.json"
        shared = self.home / ".agents" / "skills" / "beta" / "SKILL.md"
        pi_copy = self.paths.pi_dir / "skills" / "alpha" / "SKILL.md"
        ledger = self.paths.config_dir / "skills-sync.json"
        exclusion = f"-{shared}"
        selection = {"pi": ["alpha"], "codex": ["beta"]}
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertTrue(self.sync(selection, dry=True))
        self.assertIn(f"Pi exclude add {exclusion}", out.getvalue())
        self.assertFalse(self.paths.pi_dir.exists())
        self.assertFalse(self.home.exists())
        self.assertEqual(self.calls, [])

        self.sync(selection)
        self.assertEqual(pi_copy.read_bytes(), (self.skills / "alpha" / "SKILL.md").read_bytes())
        self.assertEqual(shared.read_bytes(), (self.skills / "beta" / "SKILL.md").read_bytes())
        self.assertEqual(json.loads(settings.read_text()), {"skills": [exclusion]})
        data = json.loads(ledger.read_text())
        self.assertEqual(data["pi_exclusions"], {"path": str(settings), "entries": [exclusion]})
        self.assertIn("alpha", data["entries"][str(pi_copy.parent.parent)])
        self.assertIn("beta", data["entries"][str(shared.parent.parent)])
        before = settings.read_bytes(), ledger.read_bytes()
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.sync(selection)
        self.assertNotIn("Pi exclude add", out.getvalue())
        self.assertEqual((settings.read_bytes(), ledger.read_bytes()), before)

    def test_fresh_pi_settings_and_copies_roll_back_on_ledger_failure(self):
        self.paths.pi_dir = Path(self.tmp.name) / "custom" / "pi-agent"
        settings = self.paths.pi_dir / "settings.json"
        ledger = self.paths.config_dir / "skills-sync.json"
        pi_copy = self.paths.pi_dir / "skills" / "alpha"
        shared_copy = self.home / ".agents" / "skills" / "beta"
        def fail_ledger(path, data):
            if path == ledger:
                self.assertTrue(settings.is_file())
                self.assertTrue(pi_copy.is_dir())
                self.assertTrue(shared_copy.is_dir())
                raise OSError("forced ledger failure")
            setup._atomic_write_json(path, data)
        self.ctx = self.engine.SyncContext(
            self.paths, self.home, lambda host: self.inventory, self.stage, fail_ledger)
        with self.assertRaisesRegex(OSError, "forced ledger failure"):
            self.sync({"pi": ["alpha"], "codex": ["beta"]})
        for path in (settings, ledger, pi_copy, shared_copy,
                     self.paths.config_dir / "skills-sync.recovery"):
            self.assertFalse(path.exists(), str(path))
        self.assertFalse(self.paths.pi_dir.parent.exists())
        self.assertEqual(list(Path(self.tmp.name).rglob(".skills-sync-*")), [])

    def test_fresh_pi_empty_selection_and_unselected_pi(self):
        self.paths.pi_dir = Path(self.tmp.name) / "custom" / "pi-agent"
        settings = self.paths.pi_dir / "settings.json"
        shared = self.home / ".agents" / "skills" / "beta" / "SKILL.md"
        selection = setup._dist_selection(["beta"], ["pi", "codex"])
        self.assertEqual(selection, {"pi": [], "codex": ["beta"]})
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertTrue(self.sync(selection, dry=True))
        self.assertIn(f"Pi exclude add -{shared}", out.getvalue())
        self.assertFalse(self.paths.pi_dir.parent.exists())
        self.assertFalse(self.home.exists())
        self.assertEqual(self.calls, [])

        self.sync({"codex": ["beta"]})
        self.assertFalse(self.paths.pi_dir.parent.exists())
        self.sync(selection)
        self.assertEqual(json.loads(settings.read_text()), {"skills": [f"-{shared}"]})
        self.assertEqual(shared.read_bytes(), (self.skills / "beta" / "SKILL.md").read_bytes())
        self.assertFalse((self.paths.pi_dir / "skills").exists())
        ledger = json.loads((self.paths.config_dir / "skills-sync.json").read_text())
        self.assertEqual(
            ledger["pi_exclusions"], {"path": str(settings), "entries": [f"-{shared}"]}
        )

    def test_fresh_empty_pi_settings_roll_back_on_ledger_failure(self):
        self.paths.pi_dir = Path(self.tmp.name) / "custom" / "pi-agent"
        settings = self.paths.pi_dir / "settings.json"
        ledger = self.paths.config_dir / "skills-sync.json"
        shared = self.home / ".agents" / "skills" / "beta"
        def fail_ledger(path, data):
            if path == ledger:
                self.assertTrue(settings.is_file())
                self.assertTrue(shared.is_dir())
                raise OSError("forced ledger failure")
            setup._atomic_write_json(path, data)
        self.ctx = self.engine.SyncContext(
            self.paths, self.home, lambda host: self.inventory, self.stage, fail_ledger)
        with self.assertRaisesRegex(OSError, "forced ledger failure"):
            self.sync({"pi": [], "codex": ["beta"]})
        self.assertFalse(self.paths.pi_dir.parent.exists())
        self.assertFalse(shared.exists())
        self.assertFalse(ledger.exists())
        self.assertFalse((self.paths.config_dir / "skills-sync.recovery").exists())
        self.assertEqual(list(Path(self.tmp.name).rglob(".skills-sync-*")), [])

    def test_missing_pi_directory_with_owned_exclusions_is_an_error(self):
        self.paths.pi_dir = Path(self.tmp.name) / "custom" / "pi-agent"
        self.sync({"pi": [], "codex": ["beta"]})
        shutil.rmtree(self.paths.pi_dir)
        with self.assertRaisesRegex(ValueError, "previous Pi settings directory missing"):
            self.sync({"pi": [], "codex": ["beta"]}, dry=True)
        self.assertFalse(self.paths.pi_dir.exists())

    def test_pi_preserves_foreign_exact_exclusion_and_settings(self):
        self.paths.pi_dir.mkdir(parents=True)
        settings = self.paths.pi_dir / "settings.json"
        exclusion = f"-{self.home / '.agents' / 'skills' / 'alpha' / 'SKILL.md'}"
        settings.write_text(json.dumps({"theme": "dark", "skills": [exclusion, "custom"]}))
        self.sync({"pi": [], "codex": ["alpha", "beta"]})
        data = json.loads(settings.read_text())
        self.assertEqual(data["theme"], "dark")
        self.assertIn(exclusion, data["skills"])
        beta = f"-{self.home / '.agents' / 'skills' / 'beta' / 'SKILL.md'}"
        self.assertIn(beta, data["skills"])
        self.sync({"pi": [], "codex": []}, reconcile=True)
        self.assertEqual(json.loads(settings.read_text()),
                         {"theme": "dark", "skills": [exclusion, "custom"]})

    def test_shared_root_stages_both_hosts_once_and_records_choices(self):
        self.assertTrue(self.sync({"opencode": ["alpha"], "codex": ["alpha"]}))
        root = self.home / ".agents" / "skills"
        self.assertEqual(self.calls, [("opencode", ("alpha",)), ("codex", ("alpha",))])
        self.assertEqual([p.name for p in root.iterdir()], ["alpha"])
        self.assertFalse((root / "alpha").is_symlink())
        self.assertEqual((root / "alpha" / "SKILL.md").read_bytes(),
                         (self.skills / "alpha" / "SKILL.md").read_bytes())
        choices = self.engine.recorded_selection(self.paths)
        self.assertEqual(choices["opencode"], ["alpha"])
        self.assertEqual(choices["codex"], ["alpha"])

    def test_target_drift_during_staging_blocks_all_publication(self):
        self.sync({"claude": ["alpha", "beta"]})
        root = self.paths.claude_dir / "skills"
        ledger = self.paths.config_dir / "skills-sync.json"
        ledger_before = ledger.read_bytes()
        def drift(host, names, destination):
            self.stage(host, names, destination)
            for name in names:
                (root / name / "SKILL.md").write_text(f"external {name}")
        self.ctx = self.engine.SyncContext(self.paths, self.home, lambda host: self.inventory,
                                           drift, setup._atomic_write_json)
        with self.assertRaises((OSError, ValueError)):
            self.sync({"claude": ["alpha", "beta"]})
        for name in ("alpha", "beta"):
            self.assertEqual((root / name / "SKILL.md").read_text(), f"external {name}")
        self.assertEqual(ledger.read_bytes(), ledger_before)

    def test_ledger_failure_restores_owned_copy_and_legacy_link(self):
        for kind in ("copy", "legacy"):
            with self.subTest(kind=kind):
                root = self.paths.claude_dir / "skills"
                target = root / "alpha"
                if kind == "copy":
                    self.sync({"claude": ["alpha"]})
                else:
                    root.mkdir(parents=True, exist_ok=True)
                    target.symlink_to(os.path.relpath(self.skills / "alpha", root),
                                      target_is_directory=True)
                old_link = os.readlink(target) if target.is_symlink() else None
                old_content = (target / "SKILL.md").read_bytes()
                ledger = self.paths.config_dir / "skills-sync.json"
                ledger_before = ledger.read_bytes() if ledger.exists() else None
                (self.skills / "alpha" / "SKILL.md").write_text("new content")
                def fail(path, data):
                    raise OSError("forced ledger failure")
                self.ctx = self.engine.SyncContext(
                    self.paths, self.home, lambda host: self.inventory, self.stage, fail)
                with self.assertRaisesRegex(OSError, "forced ledger failure"):
                    self.sync({"claude": ["alpha"]})
                self.assertEqual(target.is_symlink(), kind == "legacy")
                if old_link is not None:
                    self.assertEqual(os.readlink(target), old_link)
                else:
                    self.assertEqual((target / "SKILL.md").read_bytes(), old_content)
                self.assertEqual(ledger.read_bytes() if ledger.exists() else None, ledger_before)
                if target.is_symlink():
                    target.unlink()
                else:
                    shutil.rmtree(target)
                if ledger.exists():
                    ledger.unlink()
                (self.skills / "alpha" / "SKILL.md").write_bytes(old_content)
                self.ctx = self.engine.SyncContext(
                    self.paths, self.home, lambda host: self.inventory, self.stage,
                    setup._atomic_write_json)

    def test_edited_owned_and_stale_copies_are_preserved(self):
        self.sync({"claude": ["alpha", "beta"]})
        root = self.paths.claude_dir / "skills"
        ledger = self.paths.config_dir / "skills-sync.json"
        before = ledger.read_bytes()
        for name, selection in (("alpha", ["alpha", "beta"]), ("beta", ["alpha"])):
            with self.subTest(name=name):
                target = root / name / "SKILL.md"
                original = target.read_bytes()
                target.write_text("user edit")
                with self.assertRaisesRegex(ValueError, "modified owned skill blocks sync"):
                    self.sync({"claude": selection}, reconcile=True)
                self.assertEqual(target.read_text(), "user edit")
                self.assertEqual(ledger.read_bytes(), before)
                target.write_bytes(original)


def subprocess_result():
    done = mock.Mock()
    done.stdout = "out"
    done.stderr = "err"
    return done


if __name__ == "__main__":
    unittest.main()
