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
