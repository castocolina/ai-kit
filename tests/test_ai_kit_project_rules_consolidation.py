"""The consolidated skill entry: audit, migration, modes, fold pointer, eval shape."""

import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "ai-kit-project-rules"
ENTRY = SKILL / "ai-kit-project-rules.py"
sys.path.insert(0, str(SKILL))
_spec = importlib.util.spec_from_file_location("project_rules_entry", ENTRY)
if _spec is None or _spec.loader is None:
    raise ImportError(f"cannot load project rules entry from {ENTRY}")
entry = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(entry)


class ConsolidationTest(unittest.TestCase):
    def test_all_checkers_are_self_contained(self):
        self.assertTrue((SKILL / "ai_kit_rules_common" / "__init__.py").is_file())
        for domain in ("agents", "makefile", "precommit", "arch", "docker", "cicd", "all"):
            self.assertTrue((SKILL / f"ai_kit_project_rules_{domain}" / "cli.py").is_file())
            self.assertTrue((SKILL / f"ai-kit-project-rules-{domain}.py").is_file())

    def test_unified_entry_checks_one_domain(self):
        with tempfile.TemporaryDirectory() as root:
            result = subprocess.run(
                [sys.executable, str(ENTRY), "check", "arch", root],
                capture_output=True, text=True, check=False,
            )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('"arch"', result.stdout)

    def test_audit_includes_links_and_readme(self):
        repo = SKILL / "evals" / "files" / "repo"
        report = entry.audit(str(repo), serial=True)
        self.assertIn("agents", report["domains"])
        self.assertTrue(any(row["target"] == "docs/missing.md" for row in report["links"]))
        self.assertEqual(report["readme"]["status"], "present")
        self.assertIn("Install", report["readme"]["headings"])
        self.assertEqual(report["failed"], [])

    def test_migration_detects_claude_file_without_writing(self):
        repo = SKILL / "evals" / "files" / "repo"
        before = (repo / "CLAUDE.md").read_text(encoding="utf-8")
        report = entry.migration_report(str(repo))
        self.assertTrue(report["needs_migration"])
        self.assertIn("CLAUDE.md", report["files"])
        self.assertEqual((repo / "CLAUDE.md").read_text(encoding="utf-8"), before)

    def test_modes_do_not_mutate_until_authorized(self):
        with tempfile.TemporaryDirectory() as root:
            for mode in entry.MODES:
                report = entry.run_mode(mode, root, mutate=False)
                self.assertFalse(report["mutated"], mode)
                self.assertEqual(list(Path(root).iterdir()), [])

    def test_weak_labels_every_template(self):
        with tempfile.TemporaryDirectory() as root:
            report = entry.run_mode("weak", root)
        for text in report["templates"].values():
            self.assertIn("pending:", text)
        self.assertIn("weak", report["model"])

    def test_delegated_rejects_shared_path_and_edited_runbook(self):
        repo = SKILL / "evals" / "files" / "repo"
        shared = repo / "docs" / "run-book" / "instruction-files.md"
        assignments = {domain: shared for domain in ("agents", "makefile")}
        before = {path: path.read_bytes() for path in repo.rglob("*") if path.is_file()}
        with self.assertRaisesRegex(ValueError, "shared path"):
            entry.run_mode("delegated", str(repo), assignments=assignments, mutate=True)
        one = {domain: repo / f"{domain}.out" for domain in ("agents", "makefile")}
        with self.assertRaisesRegex(ValueError, "user-edited runbook"):
            entry.run_mode("delegated", str(repo), assignments=one, mutate=True)
        after = {path: path.read_bytes() for path in repo.rglob("*") if path.is_file()}
        self.assertEqual(before, after)

    def test_serial_is_read_only_and_ordered(self):
        with tempfile.TemporaryDirectory() as root:
            report = entry.run_mode("serial", root, mutate=True)
        self.assertEqual(report["order"], list(entry.DOMAIN_ORDER))
        self.assertFalse(report["mutated"])

    def test_strong_mutate_writes_runbook_not_agents(self):
        with tempfile.TemporaryDirectory() as root:
            Path(root, "Makefile").write_text("all:\n\ttrue\n", encoding="utf-8")
            report = entry.run_mode("strong", root, mutate=True)
            runbook = Path(root, "docs", "run-book", "instruction-files.md")
            body = runbook.read_text(encoding="utf-8")
        self.assertTrue(report["mutated"])
        self.assertNotIn("agents", report["result"]["applied"])
        self.assertIn("sha256=", body.splitlines()[0])

    def test_probe_requires_explicit_trust_and_skip_overrides(self):
        from ai_kit_project_rules_agents.cli import _opengsd_presence

        with tempfile.TemporaryDirectory() as root:
            Path(root, ".planning").mkdir()
            def forbidden(*args, **kwargs):
                self.fail("untrusted probe ran")
            for env in ({}, {"AI_KIT_TRUST_GSD_PROBE": "1", "AI_KIT_SKIP_GSD_PROBE": "1"}):
                self.assertEqual(_opengsd_presence(root, env, forbidden)["opengsd"], "unverified")

    def test_cli_delegated_assignment_refusals_and_proposals(self):
        with tempfile.TemporaryDirectory() as root:
            def call(*args):
                return subprocess.run(
                    [sys.executable, str(ENTRY), "mode", *args],
                    capture_output=True, text=True, check=False,
                )
            strong = call("strong", root, "--mutate")
            self.assertEqual(strong.returncode, 0, strong.stderr)
            report = json.loads(strong.stdout)
            self.assertEqual(report["result"]["applied"], ["instruction-files"])
            self.assertIn("makefile", report["result"]["proposals"])
            Path(root, "existing").write_text("user data", encoding="utf-8")
            for options in (
                ("--assign", "agents=existing"),
                ("--assign", "agents=x", "--assign", "makefile=x"),
                ("--assign", "agents=x", "--assign", "agents=y"),
                ("--unknown",),
            ):
                self.assertNotEqual(call("delegated", root, "--mutate", *options).returncode, 0)
            valid = call("delegated", root, "--mutate", "--assign", "agents=x")
            self.assertEqual(valid.returncode, 0, valid.stderr)
            self.assertFalse(json.loads(valid.stdout)["mutated"])

    def test_bootstrap_and_fold_commands_resolve(self):
        result = subprocess.run(
            [sys.executable, str(ENTRY), "bootstrap", "--help"],
            capture_output=True, text=True, check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("--consent", result.stdout)
        fold = subprocess.run(
            [sys.executable, str(ENTRY), "fold", "--help"],
            capture_output=True, text=True, check=False,
        )
        self.assertEqual(fold.returncode, 0, fold.stderr)
        self.assertIn("status", fold.stdout)

    def test_judge_guidance_and_eval_contracts(self):
        skill = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        guide = (SKILL / "references" / "all.md").read_text(encoding="utf-8")
        self.assertIn("Run user-selected `weak` mode even without subagents", skill)
        self.assertIn("agents.md#wrap-mechanism", guide)
        self.assertIn("concurrently with fixed result order", guide)
        self.assertIn("AI_KIT_TRUST_GSD_PROBE=1 python3 <ENTRYPOINT> check <repo_root>", guide)
        evals = json.loads((SKILL / "evals" / "evals.json").read_text(encoding="utf-8"))
        cases = {case["id"]: case for case in evals["evals"]}
        self.assertIn("edge-delegated-edited-runbook", cases)
        overlap = " ".join(cases["edge-delegated-overlap"]["assertions"])
        self.assertNotIn("also refuses", overlap)
        fold = " ".join(cases["casual-fold-still-works"]["assertions"])
        self.assertIn("07-01", fold)
        self.assertIn("ref", fold)
        self.assertNotIn("capability id", fold)

    def test_evals_cover_modes_and_keep_fold_evals(self):
        data = json.loads((SKILL / "evals" / "evals.json").read_text(encoding="utf-8"))
        ids = [item["id"] for item in data["evals"]]
        self.assertIn("edge-weak-no-decision", ids)
        self.assertIn("edge-delegated-overlap", ids)
        fold = json.loads((SKILL / "fold-evals" / "evals.json").read_text(encoding="utf-8"))
        self.assertGreaterEqual(len(fold["evals"]), 5)
        capability = json.loads(
            (SKILL / "gsd" / "ai-kit-commit-fold" / "capability.json").read_text(encoding="utf-8")
        )
        self.assertEqual(capability["id"], "ai-kit-commit-fold")
        self.assertTrue((SKILL / "references" / "assessment.md").is_file())
        self.assertTrue((SKILL / "assets" / "assessment-base.md").is_file())


if __name__ == "__main__":
    unittest.main()
