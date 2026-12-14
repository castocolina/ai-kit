"""Area CI proposals and local GitLab include reading (phase 46 task 3)."""

from __future__ import annotations

import hashlib
import importlib.util
import os
import subprocess
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1] / "skills" / "ai-kit-project-rules"
sys.path.insert(0, str(SKILL))

from ai_kit_project_rules_cicd import ci_parse, cicd_checker

_AREA = SKILL / "scripts" / "area_ci.py"
_spec = importlib.util.spec_from_file_location("area_ci", _AREA)
assert _spec is not None and _spec.loader is not None
area_ci = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(area_ci)


def _tree(files: dict[str, str]) -> Path:
    root = Path(tempfile.mkdtemp())
    for rel, text in files.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return root


class TestLocalIncludes(unittest.TestCase):
    def test_nested_local_include_is_read(self):
        self.assertTrue(hasattr(ci_parse, "local_include_sites"))
        root = _tree({
            ".gitlab-ci.yml": "include:\n  - local: ci/a.yml\n",
            "ci/a.yml": "include:\n  - local: b.yml\nlint:\n  script:\n    - make lint\n",
            "ci/b.yml": "test:\n  script:\n    - make test\n",
        })
        sites = ci_parse.local_include_sites(str(root))
        self.assertEqual(sites["ci/b.yml"], [("test", ["make test"])])
        self.assertEqual(sites["ci/a.yml"], [("lint", ["make lint"])])
        self.assertEqual(sites["unresolved"], [])

    def test_cycle_missing_escape_and_remote_are_unverified(self):
        self.assertTrue(hasattr(ci_parse, "local_include_sites"))
        root = _tree({
            ".gitlab-ci.yml": textwrap.dedent("""\
                include:
                  - local: ci/loop.yml
                  - local: missing.yml
                  - local: ../outside.yml
                  - remote: https://example.invalid/ci.yml
                  - local: $CI_FILE
                """),
            "ci/loop.yml": "include:\n  - local: /ci/loop.yml\n",
        })
        outside = root.parent / "outside.yml"
        outside.write_text("stolen:\n  script:\n    - echo no\n", encoding="utf-8")
        sites = ci_parse.local_include_sites(str(root))
        self.assertNotIn(str(outside), " ".join(sites))
        self.assertFalse((root / "stolen").exists())
        reasons = " ".join(sites["unresolved"])
        self.assertIn("cycle", reasons)
        self.assertIn("missing", reasons)
        self.assertIn("outside", reasons)
        self.assertIn("remote", reasons)
        self.assertIn("dynamic", reasons)

    def test_checker_contract_still_ignores_includes(self):
        root = _tree({
            "Makefile": "ruff:\n\truff check .\n",
            ".gitlab-ci.yml": "include:\n  - local: ci/lint.yml\n",
            "ci/lint.yml": "lint:\n  script:\n    - ruff check .\n",
        })
        self.assertEqual(cicd_checker.check_cicd_rules(str(root)), [])
        opened = []
        original = ci_parse.read_ci_text

        def tracking(path):
            opened.append(path)
            return original(path)

        ci_parse.read_ci_text = tracking
        cicd_checker.ci_parse.read_ci_text = tracking
        try:
            cicd_checker.check_cicd_rules(str(root))
        finally:
            ci_parse.read_ci_text = original
            cicd_checker.ci_parse.read_ci_text = original
        self.assertTrue(all("lint.yml" not in path for path in opened), opened)


class TestProposals(unittest.TestCase):
    def test_github_workflow_is_owned_pinned_and_preserves_foreign_files(self):
        foreign = "jobs:\n  deploy:\n    steps:\n      - run: echo ship\n"
        root = _tree({"Makefile": "deploy:\n\techo ship\n", ".github/workflows/ci.yml": foreign})
        result = area_ci.propose(root, kind="api")
        by_path = {item["path"]: item for item in result["proposals"]}
        proposal = by_path[".github/workflows/ai-kit.yml"]
        workflow = proposal["content"]
        self.assertTrue(proposal["owned"])
        self.assertNotIn(".github/workflows/ci.yml", by_path)
        self.assertEqual((root / ".github/workflows/ci.yml").read_text(), foreign)
        for expected in ("push:", "branches:", "pull_request:", "contents: read",
                         "actions/checkout@de0fac2e4500dabe0009e67214ff5f5447ce83dd",
                         "fetch-depth: 0", "persist-credentials: false", "make test-ci"):
            self.assertIn(expected, workflow)
        self.assertNotIn("make deploy", workflow)
        self.assertFalse(any("checkout" in item for item in result["unresolved"]))
        path = root / proposal["path"]
        path.write_text(workflow)
        again = {item["path"]: item for item in area_ci.propose(root)["proposals"]}[
            proposal["path"]
        ]
        self.assertTrue(again["owned"])
        self.assertEqual(again["content"], workflow)
        path.write_text(workflow + "# owner edit\n")
        changed = {item["path"]: item for item in area_ci.propose(root)["proposals"]}[
            proposal["path"]
        ]
        self.assertFalse(changed["owned"])

    def test_gitlab_fragment_requires_include_and_preserves_root(self):
        original = "stages: [test]\n"
        root = _tree({".gitlab-ci.yml": original})
        result = area_ci.propose(root)
        by_path = {item["path"]: item for item in result["proposals"]}
        fragment = by_path[".aikit/ci.gitlab.yml"]
        self.assertTrue(fragment["owned"])
        self.assertIn('GIT_DEPTH: "0"', fragment["content"])
        self.assertIn("make test-ci", fragment["content"])
        self.assertNotIn(".github/workflows/ai-kit.yml", by_path)
        self.assertTrue(any("include" in item and ".aikit/ci.gitlab.yml" in item
                            for item in result["unresolved"]))
        self.assertEqual((root / ".gitlab-ci.yml").read_text(), original)
        path = root / fragment["path"]
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(fragment["content"])
        again = {item["path"]: item for item in area_ci.propose(root)["proposals"]}[
            fragment["path"]
        ]
        self.assertTrue(again["owned"])
        self.assertEqual(again["content"], fragment["content"])
        path.write_text(fragment["content"] + "# edited\n")
        self.assertFalse({item["path"]: item for item in area_ci.propose(root)["proposals"]}
                         [fragment["path"]]["owned"])

    def test_gitlab_active_include_is_not_reported_pending(self):
        root = _tree({".gitlab-ci.yml": "include:\n  - local: .aikit/ci.gitlab.yml\n",
                      ".aikit/ci.gitlab.yml": "test:\n  script: make test-ci\n"})
        result = area_ci.propose(root)
        self.assertFalse(any("pending" in item and ".aikit/ci.gitlab.yml" in item
                             for item in result["unresolved"]))

    def test_absent_file_is_owned_and_edited_file_is_not(self):
        root = _tree({"Makefile": "custom:\n\techo mine\n"})
        fresh = area_ci.propose(root)
        mk = next(item for item in fresh["proposals"] if item["path"] == ".aikit/ci.mk")
        self.assertIsNone(mk["original_sha256"])
        self.assertTrue(mk["owned"])
        path = root / ".aikit" / "ci.mk"
        path.parent.mkdir(parents=True)
        path.write_text(mk["content"], encoding="utf-8")
        again = area_ci.propose(root)
        owned = next(item for item in again["proposals"] if item["path"] == ".aikit/ci.mk")
        digest = hashlib.sha256(mk["content"].encode()).hexdigest()
        self.assertEqual(owned["original_sha256"], digest)
        self.assertTrue(owned["owned"])
        path.write_text("owner edit\n", encoding="utf-8")
        edited = area_ci.propose(root)
        changed = next(item for item in edited["proposals"] if item["path"] == ".aikit/ci.mk")
        self.assertFalse(changed["owned"])
        self.assertEqual((root / "Makefile").read_text(encoding="utf-8"), "custom:\n\techo mine\n")

    def test_propose_does_not_write(self):
        root = _tree({})
        before = sorted(path.relative_to(root).as_posix() for path in root.rglob("*"))
        result = area_ci.propose(root)
        self.assertIn(".github/workflows/ai-kit.yml", [p["path"] for p in result["proposals"]])
        after = sorted(path.relative_to(root).as_posix() for path in root.rglob("*"))
        self.assertEqual(before, after)

    def test_make_test_ci_runs_validate_before_selector(self):
        root = _tree({
            "Makefile": "include .aikit/ci.mk\n",
            "scripts/check-ci.py": (
                "from pathlib import Path\nPath('order').write_text('validate')\n"
            ),
            ".aikit/testing/check-tests": (
                "from pathlib import Path\nimport sys\n"
                "assert sys.argv[1:] == ['--ci']\n"
                "p = Path('order')\nassert p.read_text() == 'validate'\np.write_text('done')\n"
            ),
        })
        proposal = next(
            p for p in area_ci.propose(root)["proposals"] if p["path"] == ".aikit/ci.mk"
        )
        (root / ".aikit/ci.mk").write_text(proposal["content"])
        run = subprocess.run(
            ["make", "test-ci"], cwd=root, capture_output=True, text=True, check=False
        )
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
        self.assertEqual((root / "order").read_text(), "done")

    def test_generated_checks_run_and_see_a_violation(self):
        root = _tree({
            "pkg/app.py": "VALUE = 1\n",
            "pkg/other.py": "import pkg.app\n",
        })
        result = area_ci.propose(root, kind="api")
        by_path = {item["path"]: item for item in result["proposals"]}
        for rel in ("scripts/check-arch.py", "scripts/check-ci.py", ".aikit/ci.mk"):
            dest = root / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_text(by_path[rel]["content"], encoding="utf-8")
        env = {**os.environ, "PYTHONPATH": str(root)}
        arch = subprocess.run(
            [sys.executable, str(root / "scripts" / "check-arch.py")],
            cwd=root, capture_output=True, text=True, check=False, env=env,
        )
        self.assertNotEqual(arch.returncode, 0, arch.stdout + arch.stderr)
        (root / "pkg" / "other.py").write_text("VALUE = 2\n", encoding="utf-8")
        clean = subprocess.run(
            [sys.executable, str(root / "scripts" / "check-arch.py")],
            cwd=root, capture_output=True, text=True, check=False, env=env,
        )
        self.assertEqual(clean.returncode, 0, clean.stdout + clean.stderr)
        ci = subprocess.run(
            [sys.executable, str(root / "scripts" / "check-ci.py")],
            cwd=root, capture_output=True, text=True, check=False,
        )
        self.assertEqual(ci.returncode, 0, ci.stdout + ci.stderr)
        include = by_path[".aikit/ci.mk"]["content"]
        self.assertIn("arch-test:", include)
        self.assertIn("test:", include)
        self.assertIn("check-arch.py", include)
        self.assertIn("test-ci: validate", include)
        self.assertIn("python3 .aikit/testing/check-tests --ci", include)


if __name__ == "__main__":
    unittest.main()
