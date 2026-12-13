"""Exercise generated skill copies without access to checkout imports or host config."""
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "tools/dist_manifest.json"
REVIEW = "ai-kit-spec-review"
CONSUMERS = {
    "ai-kit-session-wake": "ai-kit-session-wake.py",
    "ai-kit-spec-execute-superpowers": "ai-kit-spec-superpowers.py",
    "ai-kit-gsd-curated-config": "ai-kit-gsd-curated-config.py",
}


class DistClosure(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="dist-closure-")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.home = self.root / "home"
        self.home.mkdir()
        self.dist = self.root / "dist"
        result = subprocess.run([sys.executable, str(ROOT / "tools/build_dist.py"),
                                 "--output", str(self.dist)], capture_output=True, text=True,
                                check=False)
        self.assertEqual(result.returncode, 0, result.stderr)

    def child(self, code, *args, no_site=False):
        env = {"HOME": str(self.home), "XDG_CONFIG_HOME": str(self.home / ".config"),
               "XDG_CACHE_HOME": str(self.home / ".cache"), "PATH": "",
               "AI_KIT_REFUSE_REAL_HOME": "1", "TMPDIR": str(self.root)}
        flags = ["-I", "-B"] + (["-S"] if no_site else [])
        return subprocess.run([sys.executable, *flags, "-c", code, *map(str, args)],
                              cwd=self.home, env=env, capture_output=True, text=True,
                              timeout=30, check=False)

    def copy(self, name, destination):
        shutil.copytree(self.dist / name, destination / name)

    def test_manifest_covers_active_skills_and_groups(self):
        manifest = json.loads(MANIFEST.read_text())
        active = {p.parent.name for p in (ROOT / "skills").glob("*/SKILL.md")}
        self.assertEqual(len(active), 17)
        self.assertEqual({Path(p).name for p in manifest["skills"]}, active)
        self.assertEqual(set(manifest["groups"]), active)
        for consumer, providers in manifest["groups"].items():
            self.assertNotIn(consumer, providers)
            self.assertTrue(set(providers) <= active)
        required = {
            **{consumer: {REVIEW} for consumer in (*CONSUMERS, "ai-kit-spec-config")},
            "ai-kit-cross-ai": {REVIEW},
            "ai-kit-gsd-spec-discuss": {"ai-kit-project-rules", "ai-kit-spec-goal-prompt"},
            "ai-kit-spec-execute": {"ai-kit-spec-execute-superpowers"},
            "ai-kit-spec-execute-superpowers": {
                REVIEW, "ai-kit-project-rules", "ai-kit-session-wake", "ai-kit-cross-ai"
            },
            REVIEW: {"ai-kit-spec-review-checklist", "ai-kit-spec-review-fixer"},
        }
        for consumer, providers in required.items():
            self.assertTrue(providers <= set(manifest["groups"][consumer]))
        self.assertFalse((self.dist / "jev-fast-decision").exists())
        self.assertFalse(any(p.is_symlink() for p in self.dist.rglob("*")))

    def test_group_and_vendor_comparison(self):
        # Vendoring the package alone does not satisfy sibling-directory discovery.
        for consumer in CONSUMERS:
            with self.subTest(consumer=consumer):
                tree = self.root / consumer
                tree.mkdir()
                self.copy(consumer, tree)
                shutil.copytree(self.dist / REVIEW / "ai_kit_spec", tree / consumer / "ai_kit_spec")
                shutil.copytree(
                    self.dist / REVIEW / "references", tree / consumer / "references-vendor"
                )
                code = ("import sys, runpy\n"
                        "sys.path.insert(0, sys.argv[1])\n"
                        "sys.argv = [sys.argv[2], '--help']\n"
                        "runpy.run_path(sys.argv[0], run_name='__main__')\n")
                script = tree / consumer / CONSUMERS[consumer]
                vendor = self.child(code, tree / consumer, script)
                shutil.rmtree(tree / consumer / "ai_kit_spec")
                shutil.rmtree(tree / consumer / "references-vendor")
                self.copy(REVIEW, tree)
                group = self.child(code, tree / consumer, script)
                self.assertEqual(group.returncode, 0, group.stderr)
                if consumer == "ai-kit-session-wake":
                    self.assertNotEqual(vendor.returncode, 0)
                    self.assertIn("sibling skill is missing", vendor.stderr)
                else:
                    self.assertEqual(vendor.returncode, 0, vendor.stderr)
                if consumer == "ai-kit-gsd-curated-config":
                    probe = ("import sys\nsys.path.insert(0, sys.argv[1])\n"
                             "from ai_kit_gsd_curated_config.gsd_catalog "
                             "import load_ai_kit_spec_module\n"
                             "print(load_ai_kit_spec_module('tooling_guidance') is not None)\n")
                    shutil.rmtree(tree / REVIEW)
                    self.assertEqual(self.child(probe, tree / consumer).stdout.strip(), "False")
                    self.copy(REVIEW, tree)
                    self.assertEqual(self.child(probe, tree / consumer).stdout.strip(), "True")

    def test_provider_resources_and_missing_resource(self):
        tree = self.root / "group"
        tree.mkdir()
        self.copy(REVIEW, tree)
        code = ("import sys\nsys.path.insert(0, sys.argv[1])\n"
                "from ai_kit_spec.tooling_guidance import resolve_cross_ai_template_path\n"
                "p = resolve_cross_ai_template_path()\n"
                "print('missing' if p is None else open(p, encoding='utf-8').read()[:40])\n")
        provider = tree / REVIEW
        present = self.child(code, provider)
        self.assertEqual(present.returncode, 0, present.stderr)
        self.assertNotEqual(present.stdout.strip(), "missing")
        (provider / "references/cross-ai.mjs").unlink()
        missing = self.child(code, provider)
        self.assertEqual(missing.returncode, 0, missing.stderr)
        self.assertEqual(missing.stdout.strip(), "missing")

    def test_new_vendor_consumers_run_from_isolated_copies(self):
        cases = [
            ("ai-kit-project-rules", "", "from ai_kit_rules_common.stack_cache "
             "import write_stack_cache\n"
             "write_stack_cache('python', {'tool': 'ruff'}, sys.argv[2])\nprint('ok')"),
            ("decisions-classifier", "scripts", "from jev_learn import write_records\n"
             "write_records(sys.argv[2], {'ok': True})\nprint('ok')"),
            ("ai-kit-project-rules", "scripts", "from bootstrap_jsonc import parse\n"
             "print(parse('{/*x*/\"a\": 1,}')['a'])"),
            (REVIEW, "", "from ai_kit_spec.jsonc_read import read_provider_names\n"
             "from pathlib import Path\np=Path(sys.argv[2])\n"
             "p.write_text('{//x\\n\"provider\": {\"demo\": {},},}')\n"
             "print(read_provider_names(str(p))[0])"),
        ]
        for index, (skill, subdir, probe) in enumerate(cases):
            with self.subTest(skill=skill, subdir=subdir):
                tree = self.root / f"vendor-{index}"
                tree.mkdir()
                self.copy(skill, tree)
                code = "import sys\nsys.path.insert(0, sys.argv[1])\n" + probe
                result = self.child(code, tree / skill / subdir, tree / "output")
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout.strip(), ("ok", "ok", "1", "demo")[index])

    def test_wake_group_runs_from_fresh_isolated_distribution(self):
        tree = self.root / "wake-group"
        tree.mkdir()
        manifest = json.loads(MANIFEST.read_text())
        for skill in ["ai-kit-session-wake", *manifest["groups"]["ai-kit-session-wake"]]:
            self.copy(skill, tree)
        code = ("import os, runpy, sys\n"
                "from pathlib import Path\n"
                "sys.path.insert(0, sys.argv[1])\n"
                "from ai_kit_session_wake import quota_policy, state\n"
                "assert Path(quota_policy._shared.__file__).resolve() == "
                "Path(sys.argv[1], 'ai_kit_session_wake/wake_shared.py').resolve()\n"
                "assert state.session_paths(os.environ, 'claude', 'demo').state == "
                "str(Path.home() / '.local/state/ai-kit/session-wake/claude-demo.json')\n"
                "sys.argv = [sys.argv[2], '--help']\n"
                "runpy.run_path(sys.argv[0], run_name='__main__')\n")
        skill = tree / "ai-kit-session-wake"
        result = self.child(code, skill, skill / "ai-kit-session-wake.py", no_site=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("usage:", result.stdout.lower())

    def test_rules_atomic_vendor_runs_from_copy(self):
        tree = self.root / "rules"
        tree.mkdir()
        self.copy("ai-kit-project-rules", tree)
        code = ("import sys\nfrom pathlib import Path\nsys.path.insert(0, sys.argv[1])\n"
                "import flow_record\np=Path(sys.argv[2])\n"
                "flow_record._atomic_write_json(p, {'ok': True})\nprint(p.read_text())\n")
        result = self.child(code, tree / "ai-kit-project-rules/scripts", self.home / "record.json")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), {"ok": True})
