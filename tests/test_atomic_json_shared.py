"""Contracts for the shared atomic JSON writer and its compatibility callers."""

import importlib.util
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "skills" / "ai-kit-project-rules" / "scripts"))

import config_doctor_appliers
import flow_record


def load_setup():
    spec = importlib.util.spec_from_file_location("atomic_test_setup", ROOT / "tools" / "setup.py")
    if spec is None or spec.loader is None:
        raise ImportError("cannot load setup")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class AtomicJsonContracts(unittest.TestCase):
    def test_shared_writer_supports_private_compact_cache_contract(self):
        spec = importlib.util.spec_from_file_location(
            "atomic_contract", ROOT / "skills/_shared/atomic_json.py"
        )
        if spec is None or spec.loader is None:
            raise ImportError("cannot load atomic JSON writer")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "usage.json"
            target.symlink_to(Path(directory) / "elsewhere")
            module.write_json(target, {"z": 1, "a": 2}, options={
                "follow_symlinks": False, "indent": None, "sort_keys": True,
                "separators": (",", ":"), "newline": False, "prefix": ".usage-",
                "suffix": "", "create_parents": False,
            })
            self.assertFalse(target.is_symlink())
            self.assertEqual(target.read_bytes(), b'{"a":2,"z":1}')
            self.assertEqual(target.stat().st_mode & 0o777, 0o600)

    def test_vendored_consumers_work_without_checkout(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            shared = ROOT / "skills/_shared/atomic_json.py"
            for name, source in (
                ("cursor", "tools/cursor_quota.py"),
                ("jev", "skills/decisions-classifier/scripts/jev_learn.py"),
                ("stack", "skills/ai-kit-project-rules/ai_kit_rules_common/stack_cache.py"),
            ):
                folder = root / name
                folder.mkdir()
                shutil.copy(ROOT / source, folder)
                shutil.copy(shared, folder)
            shutil.copy(ROOT / "skills/decisions-classifier/scripts/secret_shapes.py", root / "jev")
            command = '''import sys
from pathlib import Path
root = Path.cwd()
sys.path[:0] = [str(root / name) for name in ("cursor", "jev", "stack")]
import cursor_quota, jev_learn, stack_cache
path, _ = cursor_quota.probe_cache_paths(str(root))
assert cursor_quota.probe_write_cache(path, {"z": 1})
jev_learn.write_json_atomic(str(root / "jev.json"), {"z": 1}, ".jev-")
stack_cache.write_stack_cache("python", {"z": 1}, str(root / "cache"))
'''
            env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "PYTHONPATH": ""}
            subprocess.run([sys.executable, "-S", "-c", command], cwd=root, env=env, check=True)
            self.assertEqual((root / "cursor/usage.json").read_text(), '{"z":1}')
            self.assertEqual((root / "jev.json").read_text(), '{\n  "z": 1\n}\n')
            self.assertTrue((root / "cache/python.json").is_file())

    def test_unknown_writer_option_is_rejected(self):
        shared = ROOT / "skills/_shared/atomic_json.py"
        spec = importlib.util.spec_from_file_location("atomic_options_test", shared)
        if spec is None or spec.loader is None:
            raise ImportError("cannot load atomic JSON writer")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        with self.assertRaises(TypeError):
            module.write_json("unused.json", {}, options={"sync_typo": False})

    def test_canonical_writer_exists(self):
        self.assertTrue((ROOT / "skills" / "_shared" / "atomic_json.py").is_file())

    def test_tools_follow_symlink_and_preserve_mode(self):
        for writer in (load_setup()._atomic_write_json, config_doctor_appliers.atomic_write_json):
            with self.subTest(writer=writer), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                target = root / "target"
                target.write_text("old", encoding="utf-8")
                target.chmod(0o640)
                link = root / "link"
                link.symlink_to(target)
                writer(link, {"z": 1})
                self.assertTrue(link.is_symlink())
                self.assertEqual(target.read_text(), '{\n  "z": 1\n}\n')
                self.assertEqual(target.stat().st_mode & 0o777, 0o640)

    def test_flow_replaces_symlink_with_sorted_json(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            target = root / "target"
            target.write_text("old", encoding="utf-8")
            link = root / "link"
            link.symlink_to(target)
            flow_record._atomic_write_json(link, {"z": 1, "a": 2})
            self.assertFalse(link.is_symlink())
            self.assertEqual(link.read_text(), '{\n "a": 2,\n "z": 1\n}\n')
            self.assertEqual(target.read_text(), "old")

    def test_serialization_failure_leaves_no_temporary_file(self):
        for writer in (load_setup()._atomic_write_json, config_doctor_appliers.atomic_write_json,
                       flow_record._atomic_write_json):
            with self.subTest(writer=writer), tempfile.TemporaryDirectory() as directory:
                target = Path(directory) / "config.json"
                target.write_text("original", encoding="utf-8")
                with self.assertRaises(TypeError):
                    writer(target, {"bad": object()})
                self.assertEqual(target.read_text(), "original")
                self.assertEqual(list(Path(directory).iterdir()), [target])

    def test_vendored_flow_runs_without_checkout(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            scripts = root / "scripts"
            scripts.mkdir()
            shutil.copy(ROOT / "skills/ai-kit-project-rules/scripts/flow_record.py", scripts)
            shutil.copy(ROOT / "skills/_shared/atomic_json.py", scripts)
            command = ('import flow_record; from pathlib import Path; '
                       'flow_record._atomic_write_json(Path("out.json"), {"b": 1, "a": 2})')
            env = {**os.environ, "PYTHONPATH": str(scripts), "PYTHONDONTWRITEBYTECODE": "1"}
            subprocess.run([sys.executable, "-c", command], cwd=root, env=env, check=True)
            self.assertEqual((root / "out.json").read_text(), '{\n "a": 2,\n "b": 1\n}\n')

    def test_tools_run_from_copied_install_with_shared_dependency(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            tools = root / "tools"
            shared = root / "skills/_shared"
            tools.mkdir()
            shared.mkdir(parents=True)
            for name in (
                "setup.py", "config_doctor_appliers.py", "global_rules.py", "marked_block.py"
            ):
                shutil.copy(ROOT / "tools" / name, tools)
            shutil.copy(ROOT / "skills/_shared/atomic_json.py", shared)
            command = ('import setup, config_doctor_appliers as doctor; '
                       'setup._atomic_write_json("one.json", {"v": 1}); '
                       'doctor.atomic_write_json("two.json", {"v": 2})')
            env = {**os.environ, "PYTHONPATH": str(tools), "PYTHONDONTWRITEBYTECODE": "1"}
            subprocess.run([sys.executable, "-c", command], cwd=root, env=env, check=True)
            self.assertEqual((root / "one.json").read_text(), '{\n  "v": 1\n}\n')
            self.assertEqual((root / "two.json").read_text(), '{\n  "v": 2\n}\n')

    def test_replace_failure_preserves_original_and_cleans_temp(self):
        for writer in (load_setup()._atomic_write_json, config_doctor_appliers.atomic_write_json,
                       flow_record._atomic_write_json):
            with self.subTest(writer=writer), tempfile.TemporaryDirectory() as directory:
                target = Path(directory) / "config.json"
                target.write_text("original", encoding="utf-8")
                with (mock.patch.object(os, "replace", side_effect=OSError("refused")),
                      self.assertRaises(OSError)):
                    writer(target, {"value": 1})
                self.assertEqual(target.read_text(), "original")
                self.assertEqual(list(Path(directory).iterdir()), [target])


if __name__ == "__main__":
    unittest.main()
