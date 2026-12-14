"""Integration safety and generated fixture smoke tests."""

import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "skills/ai-kit-project-rules/scripts"
sys.path.insert(0, str(SCRIPTS))
spec = importlib.util.spec_from_file_location("areas", SCRIPTS / "areas.py")
assert spec is not None and spec.loader is not None
areas = importlib.util.module_from_spec(spec)
spec.loader.exec_module(areas)


class AreasTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="areas-")
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.bin = tempfile.TemporaryDirectory(prefix="areas-bin-")
        self.addCleanup(self.bin.cleanup)
        false = shutil.which("false")
        if false is None:
            self.fail("POSIX false executable is required")
        for name in ("docker", "podman", "container"):
            (Path(self.bin.name) / name).symlink_to(Path(false).resolve())
        path = self.bin.name + os.pathsep + os.environ.get("PATH", "")
        path_patch = patch.dict(os.environ, {"PATH": path})
        path_patch.start()
        self.addCleanup(path_patch.stop)

    def test_ci_selects_push_ranges_and_falls_back_safely(self):
        def git(*args):
            return subprocess.check_output(
                ["git", "-C", str(self.root), "-c", "user.name=Test",
                 "-c", "user.email=test@example.com", *args], text=True
            ).strip()

        git("init", "-q")
        (self.root / "tests").mkdir()
        (self.root / "app.py").write_text("VALUE = 1\n")
        (self.root / "other.py").write_text("VALUE = 1\n")
        for name in ("app", "other"):
            (self.root / f"tests/test_{name}.py").write_text(
                f"import unittest\nimport {name}\nclass Test(unittest.TestCase):\n"
                " def test_value(self): self.assertEqual(1, 1)\n"
            )
        areas.apply(self.root, areas.propose(self.root))
        git("add", ".")
        git("commit", "-qm", "base")
        base = git("rev-parse", "HEAD")
        (self.root / "app.py").write_text("VALUE = 2\n")
        git("add", "app.py")
        git("commit", "-qm", "source")
        source = git("rev-parse", "HEAD")
        (self.root / "README.md").write_text("Documentation\n")
        git("add", "README.md")
        git("commit", "-qm", "docs")
        tip = git("rev-parse", "HEAD")
        event = Path(self.bin.name) / "event.json"
        runner = ["make", "test-ci"]
        clean_env = {key: value for key, value in os.environ.items()
                     if not key.startswith(("GITHUB_", "GITLAB_", "CI_"))}

        def run(provider, before, after, **changes):
            env = clean_env.copy()
            if provider == "github":
                event.write_text(json.dumps({"before": before, "after": after}))
                env.update(GITHUB_EVENT_NAME="push", GITHUB_REF="refs/heads/main",
                           GITHUB_EVENT_PATH=str(event))
            else:
                env.update(CI_PIPELINE_SOURCE="push", CI_COMMIT_BRANCH="main",
                           CI_COMMIT_BEFORE_SHA=before, CI_COMMIT_SHA=after)
            env.update(changes)
            return subprocess.run(runner, cwd=self.root, env=env, capture_output=True, text=True)

        for provider in ("github", "gitlab"):
            with self.subTest(provider=provider):
                result = run(provider, base, tip)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertIn("ci wiring present", result.stdout)
                self.assertIn("selected 1/2", result.stdout)
                docs = run(provider, source, tip)
                self.assertEqual(docs.returncode, 0, docs.stdout + docs.stderr)
                self.assertIn("selected 0/2", docs.stdout)
                override = ({"GITHUB_EVENT_NAME": "pull_request"} if provider == "github"
                            else {"CI_PIPELINE_SOURCE": "schedule"})
                result = run(provider, base, tip, **override)
                self.assertIn("selected 2/2", result.stdout)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                for before, after in (("0" * len(base), tip), (tip, base), (base[:8], tip)):
                    result = run(provider, before, after)
                    self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                    self.assertIn("selected 2/2", result.stdout)
                (self.root / "scripts/check-arch.py").write_text(
                    "import sys\nprint('architecture command failed', file=sys.stderr)\n"
                    "raise SystemExit(7)\n"
                )
                result = run(provider, base, tip)
                git("checkout", "--", "scripts/check-arch.py")
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("architecture command failed", result.stderr)
                self.assertIn("Error 7", result.stderr)

        (self.root / "tests/test_other.py").write_text(
            "import unittest\nimport other\nclass Test(unittest.TestCase):\n"
            " def test_value(self): self.fail('unrelated failure')\n"
        )
        git("add", "tests/test_other.py")
        git("commit", "-qm", "unrelated failure")
        failing_base = git("rev-parse", "HEAD")
        (self.root / "app.py").write_text("VALUE = 3\n")
        git("add", "app.py")
        git("commit", "-qm", "source again")
        failing_source = git("rev-parse", "HEAD")
        (self.root / "README.md").write_text("More documentation\n")
        git("add", "README.md")
        git("commit", "-qm", "docs again")
        failing_tip = git("rev-parse", "HEAD")
        for provider in ("github", "gitlab"):
            with self.subTest(provider=provider, scenario="unrelated and docs"):
                result = run(provider, failing_base, failing_tip)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertIn("selected 1/2", result.stdout)
                self.assertEqual(run(provider, failing_source, failing_tip).returncode, 0)
                result = run(provider, "0" * len(base), failing_tip)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("unrelated failure", result.stderr)
                self.assertIn("selected 2/2", result.stdout)

        (self.root / "tests/test_app.py").write_text(
            "import unittest\nimport app\nclass Test(unittest.TestCase):\n"
            " def test_value(self): self.fail('selected failure')\n"
        )
        git("add", "tests/test_app.py")
        git("commit", "-qm", "selected failure")
        selected_tip = git("rev-parse", "HEAD")
        for provider in ("github", "gitlab"):
            result = run(provider, failing_tip, selected_tip)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("selected failure", result.stderr)
            self.assertIn("selected 1/2", result.stdout)

        for test in (self.root / "tests").glob("test_*.py"):
            test.unlink()
        result = run("github", "0" * len(base), selected_tip)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("no tests discovered", result.stderr)

    def test_container_backends_use_unavailable_fakes(self):
        for name in ("docker", "podman", "container"):
            with self.subTest(name=name):
                self.assertEqual(shutil.which(name), str(Path(self.bin.name) / name))
                result = subprocess.run([name, "info"], capture_output=True)
                self.assertNotEqual(result.returncode, 0)
        self.assertIsNone(areas.area_container._select(None, [], []))

    def test_preview_apply_and_drift(self):
        (self.root / "pyproject.toml").write_text('[project]\nname="fixture"\n')
        result = areas.propose(self.root)
        self.assertFalse((self.root / "Makefile").exists())
        areas.apply(self.root, result)
        self.assertTrue((self.root / "Makefile").exists())
        second = areas.propose(self.root)
        areas.apply(self.root, second)
        (self.root / ".aikit/testing.mk").write_text("user edit\n")
        with self.assertRaises(ValueError):
            areas.propose(self.root)
        self.assertEqual((self.root / ".aikit/testing.mk").read_text(), "user edit\n")

    def test_reapply_refreshes_intact_managed_selector(self):
        areas.apply(self.root, areas.propose(self.root))
        selector = self.root / ".aikit/testing/selector.py"
        updated = self.root / "updated-selector.py"
        updated.write_text("# updated selector\n")
        with patch.object(areas.area_testing, "_ASSET", updated):
            areas.apply(self.root, areas.propose(self.root))
        self.assertEqual(selector.read_text(), "# updated selector\n")
        manifest = json.loads((self.root / ".aikit/areas.json").read_text())
        self.assertEqual(
            manifest[".aikit/testing/selector.py"], areas.digest(selector.read_bytes())
        )

    def test_concurrency_starter_is_user_owned_and_legacy_edits_migrate(self):
        areas.apply(self.root, areas.propose(self.root, "api"))
        starter = self.root / ".aikit/testing/test_concurrency.py"
        manifest_path = self.root / ".aikit/areas.json"
        manifest = json.loads(manifest_path.read_text())
        self.assertNotIn(".aikit/testing/test_concurrency.py", manifest)
        manifest[".aikit/testing/test_concurrency.py"] = areas.digest(starter.read_bytes())
        manifest_path.write_text(json.dumps(manifest))
        starter.write_text("# user implemented concurrency\n")
        updated = self.root / "updated-selector.py"
        updated.write_text("# refreshed selector\n")
        with patch.object(areas.area_testing, "_ASSET", updated):
            areas.apply(self.root, areas.propose(self.root, "api"))
        self.assertEqual(starter.read_text(), "# user implemented concurrency\n")
        self.assertNotIn(
            ".aikit/testing/test_concurrency.py", json.loads(manifest_path.read_text())
        )
        self.assertEqual((self.root / ".aikit/testing/selector.py").read_text(),
                         "# refreshed selector\n")
        areas.apply(self.root, areas.propose(self.root, "cli"))
        self.assertEqual(starter.read_text(), "# user implemented concurrency\n")

    def test_legacy_missing_starter_is_not_recreated_during_migration(self):
        areas.apply(self.root, areas.propose(self.root))
        starter = self.root / ".aikit/testing/test_concurrency.py"
        manifest_path = self.root / ".aikit/areas.json"
        manifest = json.loads(manifest_path.read_text())
        manifest[".aikit/testing/test_concurrency.py"] = areas.digest(starter.read_bytes())
        manifest_path.write_text(json.dumps(manifest))
        starter.unlink()
        areas.apply(self.root, areas.propose(self.root))
        self.assertFalse(starter.exists())
        self.assertNotIn(
            ".aikit/testing/test_concurrency.py", json.loads(manifest_path.read_text())
        )

    def test_edited_managed_selector_refuses_refresh(self):
        areas.apply(self.root, areas.propose(self.root))
        selector = self.root / ".aikit/testing/selector.py"
        selector.write_text("# user edit\n")
        updated = self.root / "updated-selector.py"
        updated.write_text("# newer selector\n")
        with patch.object(areas.area_testing, "_ASSET", updated), \
             self.assertRaisesRegex(ValueError, "managed file edited"):
            areas.propose(self.root)
        self.assertEqual(selector.read_text(), "# user edit\n")

    def test_cli_consent_binds_the_reviewed_preview(self):
        entry = ROOT / "skills/ai-kit-project-rules/ai-kit-project-rules.py"
        command = [sys.executable, str(entry), "areas", "--project", str(self.root)]

        def run(*args):
            return subprocess.run([*command, *args], capture_output=True, text=True)

        preview = run()
        self.assertEqual(preview.returncode, 0, preview.stderr)
        approved = json.loads(preview.stdout)["sha256"]
        self.assertRegex(approved, r"^[0-9a-f]{64}$")
        self.assertEqual(json.loads(run().stdout)["sha256"], approved)
        missing = run("--consent")
        self.assertNotEqual(missing.returncode, 0)
        self.assertEqual(list(self.root.iterdir()), [])
        marker = self.root / "pyproject.toml"
        marker.write_text('[project]\nname="fixture"\n')
        stale = run("--consent", "--approved-sha256", approved)
        self.assertNotEqual(stale.returncode, 0)
        self.assertIn("preview", stale.stderr.lower())
        self.assertEqual(list(self.root.iterdir()), [marker])
        fresh = json.loads(run().stdout)["sha256"]
        self.assertNotEqual(fresh, approved)
        applied = run("--consent", "--approved-sha256", fresh)
        self.assertEqual(applied.returncode, 0, applied.stderr)
        self.assertTrue((self.root / "Makefile").exists())

    def test_manifest_drift_is_refused_before_any_write(self):
        areas.apply(self.root, areas.propose(self.root))
        result = areas.propose(self.root)
        manifest = self.root / ".aikit/areas.json"
        manifest.write_text(manifest.read_text() + " ")
        before = (self.root / "Makefile").read_bytes()
        with self.assertRaisesRegex(ValueError, "manifest changed"):
            areas.apply(self.root, result)
        self.assertEqual((self.root / "Makefile").read_bytes(), before)

    def test_stale_preview_and_symlink_are_refused_before_any_write(self):
        result = areas.propose(self.root)
        (self.root / "Makefile").write_text("user\n")
        with self.assertRaises(ValueError):
            areas.apply(self.root, result)
        self.assertFalse((self.root / ".aikit").exists())
        (self.root / "Makefile").unlink()
        (self.root / ".aikit").symlink_to(self.root.parent, target_is_directory=True)
        with self.assertRaises(ValueError):
            areas.apply(self.root, result)

    def test_scanner_dependencies_are_installed_and_foreign_files_preserved(self):
        testing = self.root / ".aikit/testing"
        areas.apply(self.root, areas.propose(self.root))
        for name in ("playbooks_lifecycle.py", "secret_shapes.py"):
            self.assertEqual((testing / name).read_bytes(), (SCRIPTS / name).read_bytes())
        other = self.root / "other"
        (other / ".aikit/testing").mkdir(parents=True)
        foreign = other / ".aikit/testing/playbooks_lifecycle.py"
        foreign.write_text("foreign\n")
        result = areas.propose(other)
        areas.apply(other, result)
        self.assertEqual(foreign.read_text(), "foreign\n")
        self.assertTrue(any("playbooks_lifecycle.py" in item for item in result["unresolved"]))
        subprocess.run(["git", "init", "-q", str(other)], check=True)
        with self.assertRaises(ValueError):
            areas.install_hooks(other)
        self.assertFalse((other / ".git/hooks/pre-push").exists())

    def test_malformed_refs_fail_closed_without_running_tests(self):
        subprocess.run(["git", "init", "-q", str(self.root)], check=True)
        areas.apply(self.root, areas.propose(self.root))
        areas.install_hooks(self.root)
        runner = self.root / ".aikit/testing/check-tests"
        runner.write_text("from pathlib import Path\nPath('ran').touch()\n")
        hook = self.root / ".git/hooks/pre-push"
        for refs in ("invalid\n", f"refs/heads/a {'0' * 40} extra\n"):
            result = subprocess.run([str(hook), "origin", "unused"], cwd=self.root,
                                    input=refs, text=True, capture_output=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertFalse((self.root / "ran").exists())

    def test_installed_hooks_execute_and_propagate_failure(self):
        subprocess.run(["git", "init", "-q", str(self.root)], check=True)
        areas.apply(self.root, areas.propose(self.root))
        self.assertTrue((self.root / ".aikit/testing/pre-commit").stat().st_mode & 0o111)
        self.assertTrue((self.root / ".aikit/testing/pre-push").stat().st_mode & 0o111)
        areas.install_hooks(self.root)
        runner = self.root / ".aikit/testing/check-tests"
        runner.write_text(
            "import sys\nfrom pathlib import Path\n"
            "Path('args').write_text(' '.join(sys.argv[1:]))\nsys.exit(7)\n"
        )
        hook = self.root / ".git/hooks/pre-commit"
        result = subprocess.run([str(hook)], cwd=self.root)
        self.assertEqual(result.returncode, 7)
        self.assertEqual((self.root / "args").read_text(), "--staged")
        hook = self.root / ".git/hooks/pre-push"
        subprocess.run(
            [
                "git",
                "-C",
                str(self.root),
                "-c",
                "core.hooksPath=/dev/null",
                "-c",
                "user.name=Test",
                "-c",
                "user.email=test@example.com",
                "commit",
                "--allow-empty",
                "-qm",
                "base",
            ],
            check=True,
        )
        base = subprocess.check_output(
            ["git", "-C", str(self.root), "rev-parse", "HEAD"], text=True
        ).strip()
        subprocess.run(
            [
                "git",
                "-C",
                str(self.root),
                "-c",
                "core.hooksPath=/dev/null",
                "-c",
                "user.name=Test",
                "-c",
                "user.email=test@example.com",
                "commit",
                "--allow-empty",
                "-qm",
                "tip",
            ],
            check=True,
        )
        tip = subprocess.check_output(
            ["git", "-C", str(self.root), "rev-parse", "HEAD"], text=True
        ).strip()
        branch = subprocess.check_output(
            ["git", "-C", str(self.root), "symbolic-ref", "HEAD"], text=True
        ).strip()
        result = subprocess.run(
            [str(hook)], cwd=self.root, input=f"{branch} {tip} {branch} {base}\n", text=True
        )
        self.assertEqual(result.returncode, 7)
        self.assertEqual((self.root / "args").read_text(), f"--push {base} {tip}")
        for refs in (
            "",
            f"refs/heads/a {tip} refs/heads/a {base}\nrefs/heads/b {tip} refs/heads/b {base}\n",
            f"(delete) {'0' * 40} refs/heads/a {base}\n",
        ):
            result = subprocess.run([str(hook)], cwd=self.root, input=refs, text=True)
            self.assertEqual(result.returncode, 7)
            self.assertEqual((self.root / "args").read_text(), "")
        result = subprocess.run([str(hook)], cwd=self.root, input="invalid\n", text=True)
        self.assertNotEqual(result.returncode, 0)
        new_ref = f"{branch} {tip} refs/heads/new {'0' * len(tip)}\n"
        result = subprocess.run([str(hook), "origin", "unused"], cwd=self.root,
                                input=new_ref, text=True, capture_output=True)
        self.assertEqual(result.returncode, 7, result.stderr)
        self.assertEqual((self.root / "args").read_text(), "")
        result = subprocess.run([str(hook), "../bad", "unused"], cwd=self.root,
                                input=new_ref, text=True, capture_output=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertNotEqual(result.returncode, 7)
        result = subprocess.run([str(hook)], cwd=self.root,
                                input=f"{branch} {'f' * len(tip)} {branch} {base}\n",
                                text=True, capture_output=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertNotEqual(result.returncode, 7)
        scanner = self.root / ".aikit/testing/playbooks_lifecycle.py"
        scanner.write_text("raise RuntimeError('sensitive fixture')\n")
        result = subprocess.run([str(hook), "origin", "unused"], cwd=self.root,
                                input=new_ref, text=True, capture_output=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertNotIn("sensitive fixture", result.stdout + result.stderr)

    def test_hook_install_refuses_foreign_and_custom_paths(self):
        subprocess.run(["git", "init", "-q", str(self.root)], check=True)
        areas.apply(self.root, areas.propose(self.root))
        hook = self.root / ".git/hooks/pre-commit"
        hook.write_text("foreign")
        with self.assertRaises(ValueError):
            areas.install_hooks(self.root)
        self.assertEqual(hook.read_text(), "foreign")
        self.assertFalse((self.root / ".git/hooks/pre-push").exists())
        hook.unlink()
        subprocess.run(
            ["git", "-C", str(self.root), "config", "core.hooksPath", "other"], check=True
        )
        with self.assertRaises(ValueError):
            areas.install_hooks(self.root)

    def test_optional_playbooks_are_collected_and_overlap_rejected(self):
        original = areas.importlib.import_module

        def load(name):
            if name == "playbooks_lifecycle":
                self.fail("lifecycle proposals are already included in playbooks")
            if name == "playbooks":
                return SimpleNamespace(
                    propose=lambda root, kind: {
                        "proposals": [
                            {
                                "path": f"{name}.md",
                                "original_sha256": None,
                                "content": kind,
                                "owned": True,
                            }
                        ],
                        "checks": [name],
                        "unresolved": [],
                    }
                )
            return original(name)

        with patch.object(areas.importlib, "import_module", side_effect=load):
            result = areas.propose(self.root, "api")
        self.assertIn("playbooks", result["checks"])
        areas.apply(self.root, result)
        self.assertEqual((self.root / "playbooks.md").read_text(), "api")

    def test_install_refuses_edited_managed_hook(self):
        subprocess.run(["git", "init", "-q", str(self.root)], check=True)
        areas.apply(self.root, areas.propose(self.root))
        (self.root / ".aikit/testing/pre-commit").write_text("foreign hook\n")
        with self.assertRaises(ValueError):
            areas.install_hooks(self.root)
        self.assertFalse((self.root / ".git/hooks/pre-commit").exists())

    def test_install_requires_consent_and_rejects_symlink_hooks(self):
        subprocess.run(["git", "init", "-q", str(self.root)], check=True)
        areas.apply(self.root, areas.propose(self.root))
        result = subprocess.run(
            [sys.executable, str(SCRIPTS / "areas.py"), "--project", str(self.root),
             "--install-hooks"], capture_output=True, text=True
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse((self.root / ".git/hooks/pre-commit").exists())
        (self.root / ".git/hooks/pre-commit").symlink_to(self.root / "outside")
        with self.assertRaises(ValueError):
            areas.install_hooks(self.root)
        self.assertFalse((self.root / ".git/hooks/pre-push").exists())

    def test_no_container_backend_runs_make_on_repeated_apply(self):
        (self.root / "pyproject.toml").write_text('[project]\nname="fixture"\n')
        tests = self.root / "tests"
        tests.mkdir()
        (tests / "test_sample.py").write_text(
            "import unittest\nclass Sample(unittest.TestCase):\n"
            " def test_value(self): self.assertEqual(1 + 1, 2)\n"
            "if __name__ == '__main__': unittest.main()\n"
        )
        with patch.object(areas.area_container, "_select", return_value=None):
            for _ in range(2):
                areas.apply(self.root, areas.propose(self.root))
                self.assertFalse((self.root / ".aikit/container.mk").exists())
                for target in ("validate", "test"):
                    result = subprocess.run(["make", target], cwd=self.root,
                                            capture_output=True, text=True)
                    self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_previously_managed_container_fragment_survives_backend_loss(self):
        selected = ("docker", "docker")
        with patch.object(areas.area_container, "_select", return_value=selected), \
             patch.object(areas.area_container, "_capabilities", return_value={}):
            areas.apply(self.root, areas.propose(self.root))
        fragment = self.root / ".aikit/container.mk"
        self.assertTrue(fragment.exists())
        with patch.object(areas.area_container, "_select", return_value=None):
            areas.apply(self.root, areas.propose(self.root))
            self.assertIn("include .aikit/container.mk\n", (self.root / "Makefile").read_text())
            fragment.write_text("foreign modification\n")
            with self.assertRaisesRegex(ValueError, "managed file edited"):
                areas.propose(self.root)

    def test_foreign_optional_fragment_is_not_executed(self):
        directory = self.root / ".aikit"
        directory.mkdir()
        foreign = directory / "container.mk"
        foreign.write_text("$(shell touch foreign-executed)\n")
        with patch.object(areas.area_container, "_select", return_value=None):
            areas.apply(self.root, areas.propose(self.root))
        run = subprocess.run(["make", "validate"], cwd=self.root, capture_output=True, text=True)
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
        self.assertFalse((self.root / "foreign-executed").exists())
        self.assertEqual(foreign.read_text(), "$(shell touch foreign-executed)\n")

    def test_foreign_fragments_are_not_executed_and_required_fragment_fails_closed(self):
        directory = self.root / ".aikit"
        directory.mkdir()
        foreign = directory / "testing.mk"
        foreign.write_text("$(shell touch foreign-executed)\n")
        with patch.object(areas.area_container, "_select", return_value=None):
            (directory / "container.mk").write_text("$(shell touch foreign-executed)\n")
            result = areas.propose(self.root)
            areas.apply(self.root, result)
        run = subprocess.run(["make", "validate"], cwd=self.root, capture_output=True, text=True)
        self.assertNotEqual(run.returncode, 0)
        self.assertFalse((self.root / "foreign-executed").exists())
        self.assertEqual(foreign.read_text(), "$(shell touch foreign-executed)\n")

    def test_real_python_and_node_make_smoke(self):
        for name, marker, content in [
            ("python", "pyproject.toml", '[project]\nname="fixture"\n'),
            ("node", "package.json", json.dumps({"name": "fixture"})),
        ]:
            project = self.root / name
            project.mkdir()
            (project / marker).write_text(content)
            tests = project / "tests"
            tests.mkdir()
            if name == "python":
                test = tests / "test_sample.py"
                test.write_text(
                    "import unittest\nclass Sample(unittest.TestCase):\n"
                    " def test_value(self): self.assertEqual(1 + 1, 2)\n"
                    "if __name__ == '__main__': unittest.main()\n"
                )
            else:
                test = tests / "sample.test.js"
                test.write_text(
                    "const {test} = require('node:test');\nconst assert = require('node:assert');\n"
                    "test('value', () => assert.equal(1 + 1, 2));\n"
                )
            areas.apply(project, areas.propose(project))
            for target in ("validate", "test"):
                result = subprocess.run(
                    ["make", target], cwd=project, capture_output=True, text=True
                )
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                if target == "test":
                    self.assertIn("selected 1/1", result.stdout)
            if name == "python":
                test.write_text(
                    "import unittest\nclass Sample(unittest.TestCase):\n"
                    " def test_value(self): self.fail('negative control')\n"
                    "if __name__ == '__main__': unittest.main()\n"
                )
            else:
                test.write_text(
                    "const {test} = require('node:test');\n"
                    "test('negative control', () => { throw Error('failure'); });\n"
                )
            result = subprocess.run(["make", "test"], cwd=project, capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)


if __name__ == "__main__":
    unittest.main()
