"""Setup-area proposals: Makefile, lockfile, docs, and category cache."""

import hashlib
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from datetime import UTC, datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "ai-kit-project-rules"
sys.path.insert(0, str(SKILL))

from ai_kit_rules_common.stack_cache import (
    CATEGORY_MAX_AGE_DAYS,
    KNOWN_STACKS,
    STACK_RESEARCH_BUDGET_S,
    category_entry_state,
    read_stack_cache,
    write_category_cache,
)

_SPEC = importlib.util.spec_from_file_location(
    "area_setup", SKILL / "scripts" / "area_setup.py"
)
assert _SPEC is not None and _SPEC.loader is not None
area_setup = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(area_setup)

TARGETS = (
    "setup-dev",
    "setup-docker",
    "setup-env",
    "validate",
    "test",
    "test-unit",
    "test-integration",
    "e2e-test",
    "arch-test",
)
CATEGORY_TARGETS = (
    ("formatter", "validate-format"),
    ("security-scanner", "validate-security"),
    ("code-smell-detector", "validate-lint"),
    ("duplicate-code-detector", "validate-duplicate"),
    ("dead-code-detector", "validate-dead"),
)


def _proposal(result, path):
    return next(item for item in result["proposals"] if item["path"] == path)


def _sha(text):
    return hashlib.sha256(text.encode()).hexdigest()


class SetupProposalTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="area-setup-")
        self.root = Path(self.tmp.name)
        self.addCleanup(self.tmp.cleanup)

    def test_fresh_python_and_node_propose_targets_and_leave_disk_untouched(self):
        for kind, marker in (("python", "pyproject.toml"), ("node", "package.json")):
            project = self.root / kind
            project.mkdir()
            (project / marker).write_text("{}\n")
            before = sorted(path.name for path in project.iterdir())
            result = area_setup.propose(project, kind=kind)
            self.assertEqual(sorted(path.name for path in project.iterdir()), before)
            makefile = _proposal(result, "Makefile")
            self.assertIsNone(makefile["original_sha256"])
            self.assertTrue(makefile["owned"])
            for name in TARGETS:
                self.assertIn(f"\n{name}:", f"\n{makefile['content']}")
            self.assertIn("setup-env: setup-dev", makefile["content"])
            recipes = [
                block
                for block in makefile["content"].split("\n\n")
                if block.startswith(TARGETS)
            ]
            for block in recipes:
                body = [
                    line
                    for line in block.splitlines()[1:]
                    if line.startswith("\t") and not line.startswith("\t#")
                ]
                self.assertLessEqual(len(body), 3, block)
            for _, alias in CATEGORY_TARGETS:
                self.assertNotIn(f"\n{alias}:", f"\n{makefile['content']}")
            self.assertIn(".aikit/setup.mk", makefile["content"])
            checks = "\n".join(result["checks"])
            self.assertIn("check-", checks)

    def test_custom_makefile_bytes_survive_and_conflicts_are_named(self):
        (self.root / "pyproject.toml").write_text("[project]\nname='demo'\n")
        original = (
            "# owner keeps this comment\n"
            "ship:\n"
            "\techo ship\n"
            "\n"
            "test:\n"
            "\techo owner-test\n"
        )
        (self.root / "Makefile").write_text(original)
        result = area_setup.propose(self.root, kind="python")
        makefile = _proposal(result, "Makefile")
        self.assertEqual(makefile["original_sha256"], _sha(original))
        self.assertFalse(makefile["owned"])
        self.assertTrue(makefile["content"].startswith(original))
        self.assertIn("test", " ".join(result["unresolved"]))
        self.assertEqual((self.root / "Makefile").read_text(), original)
        include = _proposal(result, ".aikit/setup.mk")
        self.assertNotIn("\ntest:", f"\n{include['content']}")

    def test_setup_dev_checks_declared_hooks_and_degrades(self):
        (self.root / "package.json").write_text('{"name":"demo"}\n')
        result = area_setup.propose(self.root, kind="node")
        script = _proposal(result, "scripts/check-setup")
        self.assertIn("command -v", script["content"])
        self.assertIn("manual:", script["content"])
        self.assertNotIn("npm run", script["content"])
        self.assertIn("check-setup", " ".join(result["checks"]))
        for name in ("graphify", "pre-commit", "gh", "gh-stack"):
            self.assertIn(name, script["content"])

    def test_generated_check_inspects_hooks_without_executing_them(self):
        config = (
            "repos:\n  - repo: local\n    hooks:\n"
            "      - id: check-present\n        entry: python3 scripts/present.py\n"
            "      - id: check-missing\n        entry: missing-check-tool\n"
            "      - id: check-script\n        entry: python3 scripts/missing.py\n"
            "      - id: check-remote\n"
            "      - id: check-unsafe\n        entry: 'sh -c touch executed'\n"
        )
        (self.root / ".pre-commit-config.yaml").write_text(config)
        scripts = self.root / "scripts"
        scripts.mkdir()
        (scripts / "present.py").write_text("raise RuntimeError('must not run')\n")
        result = area_setup.propose(self.root, kind="python")
        for item in result["proposals"]:
            if item["path"].startswith("scripts/check-setup"):
                (self.root / item["path"]).write_text(item["content"])
        run = subprocess.run(["bash", "scripts/check-setup"], cwd=self.root,
                             capture_output=True, text=True, check=False)
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertIn("check-present: available by inspection", run.stdout)
        self.assertIn("check-missing: known unavailable", run.stdout)
        self.assertIn("check-script: known unavailable", run.stdout)
        self.assertIn("check-remote: unverified", run.stdout)
        self.assertIn("check-unsafe: unverified", run.stdout)
        self.assertFalse((self.root / "executed").exists())

    def test_generated_check_reports_unsupported_config_and_missing_tool(self):
        (self.root / ".pre-commit-config.yaml").write_text("repos: [{repo: local}]\n")
        result = area_setup.propose(self.root, kind="python")
        scripts = self.root / "scripts"
        scripts.mkdir()
        for item in result["proposals"]:
            if item["path"].startswith("scripts/check-setup"):
                (self.root / item["path"]).write_text(item["content"])
        env = os.environ.copy()
        env["PATH"] = str(self.root)
        run = subprocess.run(["/bin/bash", "scripts/check-setup"], cwd=self.root,
                             env=env, capture_output=True, text=True, check=False)
        self.assertEqual(run.returncode, 0)
        self.assertIn("codebase-memory-mcp", run.stdout)
        self.assertIn("manual:", run.stdout)
        self.assertIn("unverified", run.stdout)
        self.assertIn("python3 unavailable", run.stdout)
        (self.root / "python3").symlink_to(sys.executable)
        run = subprocess.run(["/bin/bash", "scripts/check-setup"], cwd=self.root,
                             env=env, capture_output=True, text=True, check=False)
        self.assertEqual(run.returncode, 0)
        self.assertIn("unsupported YAML shape", run.stdout)

    def test_node_lock_policy(self):
        (self.root / "package.json").write_text('{"name":"demo"}\n')
        fresh = area_setup.propose(self.root, kind="node")
        if shutil.which("pnpm"):
            self.assertTrue(
                any(item["path"] == "pnpm-lock.yaml" for item in fresh["proposals"])
                or any("pnpm-lock.yaml" in item for item in fresh["checks"])
            )
        else:
            self.assertTrue(any("pnpm" in item for item in fresh["unresolved"]))
            self.assertFalse(any(item["path"] == "pnpm-lock.yaml" for item in fresh["proposals"]))

        locked = self.root / "locked"
        locked.mkdir()
        (locked / "package.json").write_text('{"name":"demo"}\n')
        (locked / "package-lock.json").write_text("{}\n")
        kept = area_setup.propose(locked, kind="node")
        self.assertFalse(any(item["path"] == "pnpm-lock.yaml" for item in kept["proposals"]))
        self.assertTrue(any("package-lock.json" in item for item in kept["checks"]))

        both = self.root / "both"
        both.mkdir()
        (both / "package.json").write_text(
            '{"name":"demo","packageManager":"npm@10.0.0"}\n'
        )
        (both / "pnpm-lock.yaml").write_text("lockfileVersion: '9.0'\n")
        (both / "package-lock.json").write_text("{}\n")
        conflict = area_setup.propose(both, kind="node")
        self.assertTrue(any("lockfile" in item for item in conflict["unresolved"]))
        self.assertFalse(any(item["path"].endswith("lock.yaml") for item in conflict["proposals"]))

    def test_readme_runbook_and_skill_chain(self):
        (self.root / "pyproject.toml").write_text("[project]\nname='demo'\n")
        (self.root / "README.md").write_text("# Demo\n\nOwner paragraph.\n")
        result = area_setup.propose(self.root, kind="python")
        readme = _proposal(result, "README.md")
        self.assertFalse(readme["owned"])
        self.assertTrue(readme["content"].startswith("# Demo\n\nOwner paragraph.\n"))
        self.assertIn("Development", readme["content"])
        runbook = _proposal(result, "docs/run-book/stack-python.md")
        self.assertIn("ai-kit:runbook", runbook["content"])
        record = _proposal(result, "docs/adr/setup-stack.md")
        self.assertIn("alternative", record["content"].lower())
        chain = " ".join(result["checks"] + result["unresolved"])
        self.assertIn("crafting-effective-readmes", chain)
        self.assertIn("agent-md-refactor", chain)
        self.assertIn("diagram", chain.lower())

    def test_propose_does_not_mutate(self):
        (self.root / "pyproject.toml").write_text("[project]\nname='demo'\n")
        before = {path.name: path.read_bytes() for path in self.root.iterdir()}
        area_setup.propose(self.root, kind="python")
        after = {path.name: path.read_bytes() for path in self.root.iterdir()}
        self.assertEqual(before, after)


class CategoryCacheTests(unittest.TestCase):
    def test_ages_and_states_for_every_known_stack(self):
        self.assertEqual(CATEGORY_MAX_AGE_DAYS["security-scanner"], 14)
        self.assertEqual(CATEGORY_MAX_AGE_DAYS["code-smell-detector"], 30)
        self.assertEqual(CATEGORY_MAX_AGE_DAYS["formatter"], 90)
        self.assertEqual(STACK_RESEARCH_BUDGET_S, 600)
        self.assertEqual(KNOWN_STACKS, ("go", "python", "node", "java", "rust"))
        with tempfile.TemporaryDirectory() as scratch:
            for stack in KNOWN_STACKS:
                missing = category_entry_state(stack, "formatter", cache_root=scratch)
                self.assertEqual(missing["state"], "absent")
                self.assertIn("pending", missing["label"])
                write_category_cache(
                    stack,
                    "formatter",
                    {
                        "value": "tool (source: https://example.test/a)",
                        "sources": ["https://example.test/a"],
                        "cached_at": datetime.now(UTC).isoformat(),
                    },
                    cache_root=scratch,
                )
                fresh = category_entry_state(stack, "formatter", cache_root=scratch)
                self.assertEqual(fresh["state"], "fresh")
                payload = read_stack_cache(stack, scratch)["data"]
                payload["categories"]["formatter"]["cached_at"] = (
                    datetime.now(UTC) - timedelta(days=91)
                ).isoformat()
                path = Path(scratch) / f"{stack}.json"
                path.write_text(json.dumps({
                    "cached_at": datetime.now(UTC).isoformat(),
                    "stack": stack,
                    "tooling": payload,
                }))
                expired = category_entry_state(stack, "formatter", cache_root=scratch)
                self.assertEqual(expired["state"], "expired")
                self.assertIn("pending", expired["label"])
                path.write_text("{")
                malformed = category_entry_state(stack, "formatter", cache_root=scratch)
                self.assertEqual(malformed["state"], "malformed")
                self.assertIn("pending", malformed["label"])

    def test_unsourced_and_source_cap(self):
        with tempfile.TemporaryDirectory() as scratch:
            write_category_cache(
                "python",
                "formatter",
                {"value": "no citation", "sources": [], "cached_at": datetime.now(UTC).isoformat()},
                cache_root=scratch,
            )
            unsourced = category_entry_state("python", "formatter", cache_root=scratch)
            self.assertEqual(unsourced["state"], "unsourced")
            self.assertIn("pending", unsourced["label"])
            with self.assertRaises(ValueError):
                write_category_cache(
                    "python",
                    "formatter",
                    {
                        "value": "tool (source: https://example.test/a)",
                        "sources": ["a", "b", "c", "d"],
                        "cached_at": datetime.now(UTC).isoformat(),
                    },
                    cache_root=scratch,
                )

    def test_existing_flat_tooling_callers_still_read(self):
        with tempfile.TemporaryDirectory() as scratch:
            from ai_kit_rules_common.stack_cache import get_stack_tooling, write_stack_cache

            write_stack_cache("python", {"setup-env": "uv sync"}, cache_root=scratch)
            tooling, needs = get_stack_tooling("python", scratch)
            assert tooling is not None
            self.assertEqual(tooling["setup-env"], "uv sync")
            self.assertFalse(needs)
            state = category_entry_state("python", "formatter", cache_root=scratch)
            self.assertEqual(state["state"], "absent")


class PnpmLockTests(unittest.TestCase):
    def test_real_pnpm_or_reported_prerequisite(self):
        if not shutil.which("pnpm"):
            self.skipTest("pnpm absent; proposal reports the prerequisite")
        with tempfile.TemporaryDirectory(prefix="area-setup-pnpm-") as scratch:
            root = Path(scratch)
            (root / "package.json").write_text('{"name":"demo","version":"0.0.0"}\n')
            env = os.environ.copy()
            env["npm_config_cache"] = str(root / "npm-cache")
            completed = subprocess.run(
                ["pnpm", "install", "--lockfile-only", "--ignore-scripts"],
                cwd=root,
                env=env,
                capture_output=True,
                text=True,
                timeout=120,
                check=False,
            )
            self.assertEqual(completed.returncode, 0, completed.stderr)
            self.assertTrue((root / "pnpm-lock.yaml").is_file())


if __name__ == "__main__":
    unittest.main()
