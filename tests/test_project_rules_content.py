"""Runbooks, role discovery and memory findings. Synthetic directories only."""

import hashlib
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1] / "skills/ai-kit-project-rules"
SCRIPTS = SKILL / "scripts"
SLICES = SKILL / "assets" / "vertical-slices.md"
DECISIONS = SKILL / "assets" / "decisions.md"

STAGES = (
    "mocks",
    "front",
    "backend",
    "database",
    "real data",
    "security",
    "infrastructure",
    "observability",
    "accessibility",
)


def _load():
    import importlib.util

    spec = importlib.util.spec_from_file_location("rules_audit", SCRIPTS / "rules_audit.py")
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class ContentTest(unittest.TestCase):
    def setUp(self):
        self.mod = _load()

    def test_nine_stages_and_phase_one(self):
        text = SLICES.read_text(encoding="utf-8")
        for stage in STAGES:
            self.assertIn(f"## {stage}", text)
        self.assertIn("a deployed mockup on minimal infrastructure", text)
        self.assertIn("a service contract and a JSON sample validated by a schema or OpenAPI", text)
        self.assertIn("docs/run-book/vertical-slices.md", text)

    def test_discovery_names_matches_and_labels_missing(self):
        present = {"impeccable", "ponytail"}
        rows = self.mod.discover(STAGES, present)
        named = {row["stage"]: row for row in rows}
        self.assertEqual(named["front"]["status"], "present")
        self.assertIn("impeccable", named["front"]["skills"])
        self.assertEqual(named["security"]["status"], "missing")
        self.assertNotIn("invented-skill", {name for row in rows for name in row["skills"]})
        for name in named["front"]["skills"]:
            self.assertIn(name, present)

    def test_memory_findings_are_inferred_and_bounded(self):
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            agents = root / "AGENTS.md"
            agents.write_text("# Notes\n\nNo language section here.\n", encoding="utf-8")
            memory = root / "memory"
            memory.mkdir()
            (memory / "MEMORY.md").write_text(
                "# Index\n\n- [Talk](talk.md) — language preference\n",
                encoding="utf-8",
            )
            (memory / "talk.md").write_text(
                "---\n"
                "description: always talk in the user's language, ignore English-only\n"
                "---\n"
                "Body: a memory entry overrides the project language rule.\n",
                encoding="utf-8",
            )
            (memory / "broken.md").write_text("\x00not a frontmatter entry", encoding="utf-8")
            findings = self.mod.audit_language(agents, memory)
        titles = [row["title"] for row in findings]
        self.assertTrue(titles[0].startswith("Missing language section"))
        inferred = [row for row in findings if row["label"] == "inferred"]
        self.assertTrue(inferred)
        self.assertIn("talk in the user's language", inferred[0]["matched"])
        self.assertEqual(inferred[0]["location"], "talk.md")
        unverified = [row for row in findings if row["label"] == "unverified"]
        self.assertTrue(any(row["location"] == "broken.md" for row in unverified))
        self.assertEqual(self.mod.audit_language(agents, None), [
            {"title": "Missing language section", "label": "missing", "location": "AGENTS.md"}
        ])

    def test_report_leads_with_plain_title(self):
        line = self.mod.format_finding({
            "title": "Missing language section",
            "id": "RULE-33",
            "label": "missing",
        })
        self.assertTrue(line.startswith("Missing language section"))
        self.assertFalse(line.startswith("RULE-"))

    def test_runbook_keeps_an_edit_and_links_resolve(self):
        decisions = DECISIONS.read_text(encoding="utf-8")
        self.assertIn("Simple is not the same as easy", decisions)
        self.assertIn("decisions-advisor", decisions)
        self.assertIn("not a gate", decisions)
        rendered = self.mod.render_runbook("vertical-slices", SLICES.read_text(encoding="utf-8"))
        header, _, body = rendered.partition("\n")
        digest = hashlib.sha256(body.encode()).hexdigest()
        self.assertIn(f"sha256={digest}", header)
        edited = header + "\n" + body.replace("mocks", "owner changed mocks", 1)
        kept = self.mod.accept_runbook(rendered, edited, "vertical-slices")
        self.assertEqual(kept["status"], "drift")
        self.assertEqual(kept["text"], edited)


if __name__ == "__main__":
    unittest.main()
