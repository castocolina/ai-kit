"""The execute router hands GSD plans to /gsd-execute-phase and names no GSD adapter."""

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

# Built from parts so the removed adapter's full name stays out of the tree (plan 31-01 R1 search).
REMOVED_ADAPTER = "ai-kit-spec-execute" + "-gsd"
REMOVED_SUPERPOWERS_ADAPTER = "ai-kit-spec-execute" + "-superpowers"
ROUTER_SKILL = (
    Path(__file__).resolve().parent.parent / "skills" / "ai-kit-spec-execute" / "SKILL.md"
)


def gsd_bullet_problems(text):
    """Problems with the `"gsd"` bullet of ## Routing Procedure (empty means clean)."""
    in_section = False
    bullet = None
    for line in text.splitlines():
        if line.startswith("## "):
            in_section = line.strip() == "## Routing Procedure"
            continue
        if in_section and line.lstrip().startswith('- `"gsd"`'):
            bullet = line
            break
    if bullet is None:
        return ['no `"gsd"` bullet under ## Routing Procedure']
    problems = []
    if "/gsd-execute-phase" not in bullet:
        problems.append("the gsd bullet does not name /gsd-execute-phase")
    if REMOVED_ADAPTER in bullet:
        problems.append("the gsd bullet names the removed adapter")
    return problems


class TestExecuteRouterGsdBranch(unittest.TestCase):
    def setUp(self):
        self.text = ROUTER_SKILL.read_text(encoding="utf-8")

    def test_gsd_bullet_names_gsd_execute_phase(self):
        self.assertEqual(gsd_bullet_problems(self.text), [])

    def test_description_names_gsd_execute_phase_and_no_gsd_adapter(self):
        description = next(
            line for line in self.text.splitlines() if line.startswith("description:")
        )
        self.assertIn("/gsd-execute-phase", description)
        self.assertIn("superpowers:subagent-driven-development", description)
        self.assertIn("superpowers:executing-plans", description)
        self.assertIn("Quota wake for this one task", description)
        self.assertIn("active Superpowers run after final review", description)
        self.assertIn("fold, push and ready", description)
        self.assertIn("standalone folding an already implemented plan", description)
        self.assertIn("ai-kit-project-rules", description)
        self.assertNotIn(REMOVED_ADAPTER, description)
        self.assertNotIn(REMOVED_SUPERPOWERS_ADAPTER, description)

    def test_no_line_names_the_removed_adapter(self):
        offending = [line for line in self.text.splitlines() if REMOVED_ADAPTER in line]
        self.assertEqual(offending, [])

    def test_superpowers_and_unknown_routes(self):
        section = self.text.split("## Routing Procedure", 1)[1].split("\n## ", 1)[0]
        superpowers = next(line for line in section.splitlines()
                           if line.lstrip().startswith('- `"superpowers"`'))
        unknown = next(line for line in section.splitlines()
                       if line.lstrip().startswith('- `"unknown"`'))
        self.assertNotIn(REMOVED_SUPERPOWERS_ADAPTER, superpowers)
        self.assertIn("(#superpowers-execution)", superpowers)
        execution = self.text.split("## Superpowers execution", 1)[1]
        self.assertIn("## Step 0:", execution)
        self.assertIn("Error Scenarios", unknown)
        errors = " ".join(self.text.split("## Error Scenarios", 1)[1].split("\n## ", 1)[0].split())
        self.assertIn('Which framework generated this plan — GSD or superpowers?', errors)
        self.assertIn('Exception, unexpected result', errors)
        self.assertIn('fix and retry', errors)
        self.assertIn('silent fallthrough', errors)
        self.assertIn('this is not `"unknown"`', errors)

    def test_one_discoverable_executor_and_shim_runs_outside_checkout(self):
        skills = ROUTER_SKILL.parent.parent
        manifests = list(skills.glob("ai-kit-spec-execute*/SKILL.md"))
        self.assertEqual(manifests, [ROUTER_SKILL])
        retired_shim = skills / REMOVED_SUPERPOWERS_ADAPTER / "ai-kit-spec-superpowers.py"
        self.assertFalse(retired_shim.exists())
        self.assertIn("name: ai-kit-spec-execute\n", ROUTER_SKILL.read_text(encoding="utf-8"))
        with tempfile.TemporaryDirectory() as cwd:
            for filename in (
                "ai-kit-spec-superpowers.py",
                "detect_framework.py",
                "reuse-fix-injection.py",
            ):
                with self.subTest(filename=filename):
                    result = subprocess.run(
                        [sys.executable, str(ROUTER_SKILL.parent / filename), "--help"],
                        cwd=cwd, capture_output=True, text=True, timeout=30, check=False,
                    )
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertIn("usage", result.stdout.lower())
                    if filename == "ai-kit-spec-superpowers.py":
                        self.assertIn("resolve-injection", result.stdout)

    def test_fold_step_points_to_existing_sibling_playbook_paths(self):
        text = (ROUTER_SKILL.parent / "references" / "fold-step.md").read_text(encoding="utf-8")
        sibling = ROUTER_SKILL.parent.parent / "ai-kit-project-rules"
        for path in (
            "assets/playbooks/end-of-unit.md",
            "scripts/playbooks_close.py",
            "references/folding-policy.md",
            "references/adapter-guide.md",
        ):
            with self.subTest(path=path):
                self.assertIn(path, text)
                self.assertTrue((sibling / path).is_file())
        self.assertNotIn("references/end-of-unit.md", text)

    def test_fold_guidance_links_to_existing_consent_and_refusal_sections(self):
        refs = ROUTER_SKILL.parent / "references"
        sibling = refs / "../../ai-kit-project-rules/references/fold.md"
        target = sibling.read_text(encoding="utf-8")
        fold = (refs / "fold-step.md").read_text(encoding="utf-8")
        start = (refs / "start-step.md").read_text(encoding="utf-8")
        self.assertIn("## Push consent", target)
        self.assertIn("## Read the report", target)
        self.assertIn("../../ai-kit-project-rules/references/fold.md#push-consent", fold)
        for text in (fold, start):
            self.assertIn("../../ai-kit-project-rules/references/fold.md#read-the-report", text)

    def test_restored_unpinned_round_uses_the_ordered_dispatch_table(self):
        step2 = self.text.split("## Step 2:", 1)[1].split("## Step 3:", 1)[0]
        table = self.text.split("| Case | Dispatch |", 1)[1].split("\n\n", 1)[0]
        self.assertIn("Step 3's first-matching round table", step2)
        self.assertNotIn("in any mode supplies only `ladder_keys`", step2)
        self.assertNotIn("dispatch only the result", step2)
        self.assertIn("| Pinned `injection_json`, any round |", table)
        self.assertIn("session-model mode or session fallback", table)
        self.assertIn(
            "`native` on Claude Code | subagent-driven-development's own model bump", table
        )
        self.assertIn("any other mode | only the result of `references/escalation.md`", table)

    def test_helper_is_non_vacuous(self):
        synthetic = (
            "## Routing Procedure\n\n"
            f'   - `"gsd"` → delegate to `{REMOVED_ADAPTER}`.\n'
        )
        problems = gsd_bullet_problems(synthetic)
        self.assertTrue(problems, "a bullet naming the removed adapter must be a problem")
        self.assertTrue(any("removed adapter" in problem for problem in problems))


if __name__ == "__main__":
    unittest.main()
