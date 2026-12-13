"""The fold engine ships inside the consolidated project-rules skill."""

import pathlib
import re
import unittest


class FoldMigrationTest(unittest.TestCase):
    def test_only_skill_md_has_skill_identity(self):
        home = pathlib.Path(__file__).resolve().parents[1] / "skills" / "ai-kit-project-rules"
        identities = []
        for path in home.rglob("*.md"):
            text = path.read_text(encoding="utf-8")
            match = re.match(r"\A---\s*\n(.*?)\n---\s*(?:\n|$)", text, re.DOTALL)
            if match and re.search(r"(?m)^name\s*:", match.group(1)):
                identities.append(path.relative_to(home).as_posix())
        self.assertEqual(identities, ["SKILL.md"])

    def test_fold_engine_has_one_skill_home(self):
        skills = pathlib.Path(__file__).resolve().parents[1] / "skills"
        home = skills / "ai-kit-project-rules"
        self.assertTrue((home / "scripts" / "fold.py").is_file())
        self.assertTrue((home / "gsd" / "ai-kit-commit-fold" / "capability.json").is_file())
        self.assertTrue((home / "references" / "fold.md").is_file())
        legacy = skills / "ai-kit-commit-fold"
        self.assertFalse(legacy.is_symlink() or legacy.is_file())
        self.assertFalse(
            [
                path
                for path in legacy.rglob("*")
                if path.is_symlink()
                or (
                    path.is_file()
                    and not (path.parent.name == "__pycache__" and path.suffix == ".pyc")
                )
            ]
        )
