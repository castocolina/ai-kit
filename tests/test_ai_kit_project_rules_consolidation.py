"""The consolidated skill entry: audit, migration, modes, fold pointer, eval shape."""

import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from urllib.parse import unquote, urlsplit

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

    def test_audit_preserves_results_when_readme_is_not_utf8(self):
        with tempfile.TemporaryDirectory() as root:
            repo = Path(root)
            (repo / "README.md").write_bytes(b"\xff")
            (repo / "AGENTS.md").write_text("[missing](missing.md)\n", encoding="utf-8")
            result = subprocess.run(
                [sys.executable, str(ENTRY), "audit", root],
                capture_output=True, text=True, check=False,
            )
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual(report["readme"]["status"], "unreadable")
        self.assertIn("agents", report["domains"])
        self.assertTrue(any(row["target"] == "missing.md" for row in report["links"]))

    def test_generate_help_exits_without_writing(self):
        with tempfile.TemporaryDirectory() as root:
            result = subprocess.run(
                [sys.executable, str(ENTRY), "generate", "--help"],
                cwd=root, capture_output=True, text=True, check=False,
            )
            self.assertEqual(list(Path(root).iterdir()), [])
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("--project", result.stdout)
        self.assertIn("--facts", result.stdout)
        self.assertIn("--preview", result.stdout)
        self.assertIn("--consent", result.stdout)
        self.assertIn("--advice", result.stdout)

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

    def test_delegated_relative_repo_defaults_and_nested_conflicts(self):
        with tempfile.TemporaryDirectory() as parent:
            repo = Path(parent, "project")
            repo.mkdir()
            def call(*args):
                return subprocess.run(
                    [sys.executable, str(ENTRY), "mode", "delegated", "project", "--mutate", *args],
                    cwd=parent, capture_output=True, text=True, check=False,
                )
            result = call()
            self.assertEqual(result.returncode, 0, result.stderr)
            assignments = json.loads(result.stdout)["assignments"]
            self.assertEqual(assignments["agents"], str(repo / "AGENTS.md"))
            self.assertEqual(assignments["arch"], str(repo / "tests" / "test_arch.py"))
            for first, second in (("out", "out/child"), ("out/child", "out"),
                                  ("out/../out", "out/child")):
                result = call("--assign", f"agents={first}", "--assign", f"makefile={second}")
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("shared path", result.stderr)
            self.assertEqual(list(repo.iterdir()), [])
            absolute = entry.run_mode("delegated", repo, assignments={"agents": repo / "report"},
                                      mutate=True)
            self.assertEqual(absolute["assignments"]["agents"], str(repo / "report"))

    def test_delegated_synthetic_two_domain_handoff(self):
        with tempfile.TemporaryDirectory() as root:
            repo = Path(root)
            shared = repo / "Makefile"
            shared.write_text("all:\n\ttrue\n", encoding="utf-8")
            (repo / "subject.py").write_text("value = 1\n", encoding="utf-8")
            (repo / "arch_check.py").write_text(
                "import ast\nfrom pathlib import Path\n"
                "assert isinstance(ast.parse(Path('subject.py').read_text()), ast.Module)\n",
                encoding="utf-8",
            )
            before = shared.read_bytes()
            result = subprocess.run(
                [sys.executable, str(ENTRY), "mode", "delegated", root, "--mutate",
                 "--assign", "makefile=makefile-report.json", "--assign", "arch=arch-report.json"],
                capture_output=True, text=True, check=False,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            paths = json.loads(result.stdout)["assignments"]
            self.assertEqual(shared.read_bytes(), before)
            self.assertFalse(any(Path(path).exists() for path in paths.values()))
            for domain in ("makefile", "arch"):
                proposal = subprocess.run(
                    [sys.executable, str(ENTRY), "remediate", domain, root],
                    capture_output=True, text=True, check=False,
                )
                self.assertEqual(proposal.returncode, 0, proposal.stderr)
                with Path(paths[domain]).open("x", encoding="utf-8") as artifact:
                    json.dump(json.loads(proposal.stdout), artifact)
            reports = {domain: json.loads(Path(path).read_text(encoding="utf-8"))
                       for domain, path in paths.items()}
            self.assertTrue(reports["makefile"]["remediate"])
            self.assertIn("arch_test_target_missing", [
                finding["issue"] for finding in reports["arch"]["remediate"]
            ])
            self.assertEqual(shared.read_bytes(), before)
            # Parent reviews the reports and approves this shared-file change.
            shared.write_text(
                "all:\n\ttrue\n\ntest: arch-test\n\narch-test:\n\tpython3 arch_check.py\n",
                encoding="utf-8",
            )
            self.assertIn("arch-test:", shared.read_text(encoding="utf-8"))
            for domain in ("makefile", "arch"):
                check = subprocess.run(
                    [sys.executable, str(ENTRY), "check", domain, root],
                    capture_output=True, text=True, check=False,
                )
                self.assertEqual(check.returncode, 0, check.stderr)
                checked = json.loads(check.stdout)
                self.assertIsInstance(checked, dict)
                if domain == "arch":
                    self.assertEqual(checked["arch"], [])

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
        self.assertIn("host launches read-only domain assessments in parallel", guide)
        self.assertIn("CLI does not launch workers", guide)
        self.assertIn("finish outstanding domains serially", guide)
        self.assertIn("Weak mode stays pending", guide)
        self.assertIn("exclusively creates only that report", guide)
        self.assertIn("parent reviews reports, owns shared files", guide)
        evals = json.loads((SKILL / "evals" / "evals.json").read_text(encoding="utf-8"))
        cases = {case["id"]: case for case in evals["evals"]}
        self.assertIn("edge-delegated-edited-runbook", cases)
        overlap = " ".join(cases["edge-delegated-overlap"]["assertions"])
        self.assertNotIn("also refuses", overlap)
        fold = " ".join(cases["casual-fold-still-works"]["assertions"])
        self.assertIn("07-01", fold)
        self.assertIn("ref", fold)
        self.assertNotIn("capability id", fold)

    def test_active_guides_are_subordinate_and_links_resolve(self):
        domains = ("agents", "makefile", "precommit", "arch", "docker", "cicd", "all")
        skill_text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        for domain in domains:
            guide = SKILL / "references" / f"{domain}.md"
            text = guide.read_text(encoding="utf-8")
            with self.subTest(domain=domain):
                self.assertIn(f"references/{domain}.md", skill_text)
                self.assertFalse(text.startswith("---"))
                for retired in domains:
                    self.assertNotIn(f"ai-kit-project-rules-{retired}", text)
                self.assertNotIn("SKILL_DIR=", text)
                self.assertNotIn("for d in", text)
        link_count = 0
        for source in [SKILL / "SKILL.md", *(SKILL / "references" / f"{d}.md" for d in domains)]:
            text = source.read_text(encoding="utf-8")
            links = re.findall(r"(?<!!)\[[^]]+\]\(([^)]+)\)", text)
            link_count += len(links)
            for link in links:
                parsed = urlsplit(link.split()[0])
                if parsed.scheme or not parsed.path or parsed.path.startswith("/"):
                    continue
                target = (source.parent / unquote(parsed.path)).resolve()
                self.assertTrue(target.exists(), f"{source}: {link}")
                if parsed.fragment and target.suffix == ".md":
                    headings = re.findall(r"^#+\s+(.+)$", target.read_text(encoding="utf-8"), re.M)
                    slugs = [re.sub(r"[^\w -]", "", h.lower()).replace(" ", "-") for h in headings]
                    self.assertIn(parsed.fragment, slugs, f"{source}: {link}")
        self.assertGreaterEqual(link_count, 7)

    def test_documented_unified_route_reports_broken_agents_link_with_spaces(self):
        skill_text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("python3 <skill>/ai-kit-project-rules.py check <domain> <repo>", skill_text)
        with tempfile.TemporaryDirectory() as root:
            skill = Path(root, "skill with spaces")
            shutil.copytree(SKILL, skill, ignore=shutil.ignore_patterns("__pycache__"))
            repo = Path(root, "repository with spaces")
            repo.mkdir()
            (repo / "AGENTS.md").write_text("[missing](docs/nope.md)\n", encoding="utf-8")
            env = dict(os.environ, AI_KIT_SKIP_GSD_PROBE="1")
            result = subprocess.run(
                [
                    sys.executable, str(skill / "ai-kit-project-rules.py"),
                    "check", "agents", str(repo),
                ],
                capture_output=True, text=True, check=False, env=env, timeout=30,
            )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["links"], [{
            "kind": "link", "status": "broken", "target": "docs/nope.md", "source": "AGENTS.md",
        }])

    def test_guidance_preserves_approved_edits_and_trust_boundaries(self):
        skill = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        guide = (SKILL / "references" / "agents.md").read_text(encoding="utf-8")
        for phrase in ("obtain explicit trust", "AI_KIT_SKIP_GSD_PROBE=1", "always overrides trust",
                       "Do not treat permission to inspect or write as trust"):
            self.assertIn(phrase, skill)
        for phrase in ("get approval for the actual changes", "Confirm near-misses individually",
                       "preserve the original bytes of every affected root or directly linked file",
                       "dirty, ignored and untracked", "protect against changes since review",
                       "Review every changed file against its original", "rerun `check agents`",
                       "Verify accepted findings and links",
                       "report declined, unresolved and unverified"):
            self.assertIn(phrase, guide)
        for phrase in ("Every judgement line starts with `pending:`", "Templates are not decisions",
                       "No subagents are launched by this CLI", "Run user-selected `weak` mode"):
            self.assertIn(phrase, skill)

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
