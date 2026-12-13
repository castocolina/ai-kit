import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

BUILDER = Path(__file__).resolve().parents[1] / "tools" / "build_dist.py"


class DistTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.source = self.root / "source"
        self.source.mkdir()
        self.output = self.root / "output"
        self.manifest = self.root / "manifest.json"
        self.skill = self.source / "skills" / "alpha"
        self.skill.mkdir(parents=True)
        (self.skill / "SKILL.md").write_text("skill\n")
        self.manifest.write_text(json.dumps({"skills": ["skills/alpha"], "vendors": []}))

    def run_builder(self, *args):
        return subprocess.run(
            [sys.executable, str(BUILDER), "--source", str(self.source),
             "--manifest", str(self.manifest), "--output", str(self.output), *args],
            capture_output=True, text=True, check=False,
        )

    def test_build_rebuild_and_check_drift(self):
        script = self.skill / "run"
        script.write_text("hello")
        script.chmod(0o755)
        (self.skill / ".hidden").write_text("hidden")
        (self.skill / "tests").mkdir()
        (self.skill / "tests" / "secret").write_text("excluded")
        self.assertEqual(self.run_builder().returncode, 0)
        self.assertEqual((self.output / "alpha" / "run").stat().st_mode & 0o777, 0o755)
        self.assertTrue((self.output / "alpha" / ".hidden").is_file())
        self.assertFalse((self.output / "alpha" / "tests").exists())
        record = (self.output / ".dist-manifest.json").read_bytes()
        self.assertEqual(self.run_builder().returncode, 0)
        self.assertEqual(record, (self.output / ".dist-manifest.json").read_bytes())
        self.assertEqual(self.run_builder("--check").returncode, 0)
        (self.output / "alpha" / "run").write_text("modified")
        (self.output / "foreign").write_text("foreign")
        result = self.run_builder("--check")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("alpha/run", result.stderr)
        self.assertIn("foreign", result.stderr)
        self.assertNotEqual(self.run_builder().returncode, 0)
        self.assertEqual((self.output / "alpha" / "run").read_text(), "modified")
        self.assertEqual((self.output / "foreign").read_text(), "foreign")

    def test_source_changes_and_vendor(self):
        vendor = self.source / "shared.py"
        vendor.write_text("one")
        self.manifest.write_text(json.dumps({"skills": ["skills/alpha"], "vendors": [
            {"source": "shared.py", "destination": "alpha/vendor.py"}]}))
        self.assertEqual(self.run_builder().returncode, 0)
        vendor.write_text("two")
        (self.skill / "new").write_text("new")
        (self.skill / "SKILL.md").chmod(0o755)
        self.assertNotEqual(self.run_builder("--check").returncode, 0)
        self.assertEqual(self.run_builder().returncode, 0)
        self.assertEqual((self.output / "alpha/vendor.py").read_text(), "two")
        self.assertEqual((self.output / "alpha/SKILL.md").stat().st_mode & 0o777, 0o755)
        (self.skill / "new").rename(self.skill / "renamed")
        self.assertEqual(self.run_builder().returncode, 0)
        self.assertFalse((self.output / "alpha/new").exists())
        self.assertTrue((self.output / "alpha/renamed").exists())

    def test_unsafe_manifest_and_symlinks_never_write(self):
        for source, dest in [("../outside", "alpha/x"), ("/etc/passwd", "alpha/x"),
                             ("shared", "../escape"), ("shared", "/escape")]:
            with self.subTest(source=source, dest=dest):
                self.manifest.write_text(json.dumps({"skills": ["skills/alpha"], "vendors": [
                    {"source": source, "destination": dest}]}))
                self.assertNotEqual(self.run_builder().returncode, 0)
                self.assertFalse(self.output.exists())
        self.manifest.write_text(json.dumps({"skills": ["skills/alpha"], "vendors": []}))
        for target in ["../../outside", "missing", "loop"]:
            link = self.skill / "loop"
            link.symlink_to(target)
            self.assertNotEqual(self.run_builder().returncode, 0)
            self.assertFalse(self.output.exists())
            link.unlink()

    def test_duplicate_and_unowned_output_rejected(self):
        self.manifest.write_text(json.dumps({
            "skills": ["skills/alpha", "skills/alpha"], "vendors": []
        }))
        self.assertNotEqual(self.run_builder().returncode, 0)
        self.manifest.write_text(json.dumps({"skills": ["skills/alpha"], "vendors": []}))
        self.output.mkdir()
        (self.output / "unknown").write_text("keep")
        self.assertNotEqual(self.run_builder().returncode, 0)
        self.assertEqual((self.output / "unknown").read_text(), "keep")


    def test_replace_failure_restores_existing_tree(self):
        self.assertEqual(self.run_builder().returncode, 0)
        original = (self.output / "alpha/SKILL.md").read_bytes()
        (self.skill / "SKILL.md").write_text("new")
        spec = importlib.util.spec_from_file_location("build_dist", BUILDER)
        assert spec is not None and spec.loader is not None
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        real_replace = os.replace

        def fail_publish(source, destination):
            if Path(source).name == "tree":
                raise OSError("injected failure")
            return real_replace(source, destination)

        argv = [str(BUILDER), "--source", str(self.source), "--manifest", str(self.manifest),
                "--output", str(self.output)]
        with (mock.patch.object(sys, "argv", argv),
              mock.patch.object(module.os, "replace", fail_publish)):
            self.assertEqual(module.main(), 1)
        self.assertEqual((self.output / "alpha/SKILL.md").read_bytes(), original)
        self.assertFalse(list(self.root.glob(".dist-build-*")))

    def test_ownership_and_type_drift_refuse_build(self):
        self.assertEqual(self.run_builder().returncode, 0)
        managed = self.output / "alpha/SKILL.md"
        managed.chmod(0o700)
        self.assertIn("alpha/SKILL.md", self.run_builder("--check").stderr)
        self.assertNotEqual(self.run_builder().returncode, 0)
        managed.chmod(0o644)
        managed.unlink()
        managed.symlink_to(self.skill / "SKILL.md")
        self.assertNotEqual(self.run_builder().returncode, 0)
        self.assertTrue(managed.is_symlink())

    def test_output_cannot_replace_source(self):
        self.output = self.skill
        before = (self.skill / "SKILL.md").read_bytes()
        self.assertNotEqual(self.run_builder().returncode, 0)
        self.assertEqual((self.skill / "SKILL.md").read_bytes(), before)

    def test_parent_symlink_and_vendor_collision_rejected(self):
        self.output.symlink_to(self.source, target_is_directory=True)
        self.assertNotEqual(self.run_builder().returncode, 0)
        self.output.unlink()
        self.manifest.write_text(json.dumps({"skills": ["skills/alpha"], "vendors": [
            {"source": "skills/alpha/SKILL.md", "destination": "alpha/SKILL.md"}]}))
        self.assertNotEqual(self.run_builder().returncode, 0)
        self.assertFalse(self.output.exists())


if __name__ == "__main__":
    unittest.main()
