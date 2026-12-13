"""Generated rule text is pinned to the policy source. No host or network."""

import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1] / "skills/ai-kit-project-rules"
SOURCE = SKILL / "assets" / "generated-rules.md"
SCRIPTS = SKILL / "scripts"


def _load():
    import importlib.util

    spec = importlib.util.spec_from_file_location("rules_policy", SCRIPTS / "rules_policy.py")
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


FACTS = {
    "kind": "multi-user",
    "language": "English",
    "gsd": True,
    "tools": ("codebase-memory-mcp", "graphify"),
}


class PolicyTextTest(unittest.TestCase):
    def setUp(self):
        self.mod = _load()
        self.source = SOURCE.read_text(encoding="utf-8")
        self.text = self.mod.render(FACTS)

    def _has(self, needle):
        self.assertIn(needle, self.source)
        self.assertIn(needle, self.text)

    def test_instructions_slices_bypass_and_done(self):
        self._has("AGENTS.md is the only shared instructions file")
        self._has("Private notes stay in gitignored AGENTS.local.md")
        self._has("Build in vertical slices")
        self._has("docs/run-book/vertical-slices.md")
        self._has("A bypass script lives in a file under tmp/")
        self._has("Done means the project's gates pass and a real verification ran")

    def test_design_rule_matches_the_source(self):
        self._has("Simple is not the same as easy")
        self._has("never recommend the easier option when it gives the user less value")
        self._has("Ponytail decides how the code is built")
        self._has("MVP mode only shifts the weight toward simplicity")
        self._has("never allows a half-done feature")
        self._has("docs/run-book/decisions.md")

    def test_navigation_and_gitignore(self):
        self._has("codebase-memory-mcp for code")
        self._has("graphify for documents and planning")
        self._has("Index when the CLI is installed")
        self._has("search hidden planning folders with --hidden")
        self._has("graphify-out/ is gitignored")
        self._has(".planning/graphs/ is gitignored only in a GSD project")

    def test_asking_and_writing(self):
        self._has("ask the owner only for a locked-decision ambiguity")
        self._has("a package or security gate")
        self._has("a call only human eyes can make")
        self._has("Otherwise verify, decide and report")
        self._has("A CLI reviewer handles objective checks")
        self._has("one line per item saying what it is and who uses it")
        self._has("the dependency's purpose and the alternatives it beat")
        self._has("plain words by what they check or decide")
        self._has("never by letter-number codes")
        self._has("Define a term once")
        self._has("Capture the owner's open questions in the todo list or backlog in plain words")
        self._has("one header per option with pros and cons as bullets")
        self._has("never a markdown pipe table")
        self._has("option the rule or the verified evidence recommends first")
        self._has("(Recommended)")
        self._has("Verify a host capability limit before stating it")

    def test_run_rules_and_never_list(self):
        self._has("never end a turn with a waiting message")
        self._has("keep doing independent work while a background agent runs")
        self._has("decisions-advisor is the only advisory entry")
        self._has("Call the advisor when available for each of these decision points")
        self._has(
            "gray areas, proceed-anyway gates, revision conflicts, checkpoints, "
            "review triage and ambiguous quota routing"
        )
        self._has("The advisor may use the optional classifier only with authorization")
        self._has("The advisor never grants that authorization itself")
        self._has("Log each advisory call in the run ledger with its outcome")
        self._has("Apply one cheap check before acting on usable advice")
        self._has("An advisory result is not a gate")
        self._has("Independently verify, decide and record the rationale")
        self._has("when the advisor is missing, unavailable or unsure")
        never = self.mod._section(self.source, "Never")
        for phrase in (
            "Never read or copy a real credential file; synthetic fixtures prove behaviour",
            "Never execute a command string read from project configuration; "
            "probe only known shapes",
            "Scripts resolve the repository root themselves and search hidden planning folders "
            "with --hidden",
            "A text rule is pinned to its policy source by a test",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, never)
                self._has(phrase)

    def test_test_run_rules_and_kind(self):
        self._has("Parallel runs exist to save time")
        self._has("Unit tests run in parallel")
        self._has("integration and end-to-end tests too where the stack allows")
        self._has("explicit, commented exception set")
        self._has("a share of the available CPUs")
        self._has("a setting may only lower that share")
        self._has("hooks run the tests that cover the diff")
        multi = self.text
        self.assertIn("concurrency tests on shared state are required", multi)
        single = self.mod.render({**FACTS, "kind": "single-user"})
        self.assertIn("concurrency tests on shared state are optional", single)
        self.assertNotIn("concurrency tests on shared state are required", single)
        pending = self.mod.render({**FACTS, "kind": "pending"})
        self.assertIn("project kind is pending", pending)
        self.assertNotIn("concurrency tests on shared state are required", pending)
        self.assertNotIn("concurrency tests on shared state are optional", pending)

    def test_language_and_gsd(self):
        self._has("Written artifacts are in one language")
        self._has("Quoted owner words are translated faithfully")
        self._has("AGENTS.md outranks the agent's memory files")
        self._has("The conversation language defaults to English")
        self._has("changes only when the user asks")
        spanish = self.mod.render({**FACTS, "language": "Spanish", "gsd": False})
        self.assertIn("The project's artifact language is Spanish", spanish)
        self.assertNotIn("gsd-tools", spanish)
        self.assertNotIn("config-set", spanish)
        self.assertNotIn("effort sync --apply", spanish)
        self.assertIn("config-set", self.text)
        self.assertIn("effort sync --apply", self.text)
        self.assertIn("claude_md_path names the real file, never a symlink", self.text)
        self._has("docs/run-book/playbooks/index.md")
        self._has("other projects do not add them")
        self.assertIn("docs/run-book/playbooks/index.md", spanish)

    def test_gsd_status_distinguishes_confirmed_and_unknown(self):
        confirmed = self.mod.render({**FACTS, "gsd": True})
        self.assertIn(self.mod._section(self.source, "GSD"), confirmed)
        absent = self.mod.render({**FACTS, "gsd": False})
        self.assertIn("This project is not GSD", absent)
        for value in (None, "false", 0, 1):
            with self.subTest(value=value):
                unknown = self.mod.render({**FACTS, "gsd": value})
                self.assertIn("GSD status is unverified", unknown)
                self.assertNotIn("This project is not GSD", unknown)
                self.assertNotIn("config-set", unknown)
                self.assertNotIn("effort sync --apply", unknown)
        missing = self.mod.render({key: value for key, value in FACTS.items() if key != "gsd"})
        self.assertIn("GSD status is unverified", missing)
        self.assertNotIn("This project is not GSD", missing)

    def test_advisor_defaults_are_not_a_gate(self):
        recorded = self.mod.advise(FACTS, result=None)
        self.assertEqual(recorded["decision"], "verify-and-record")
        self.assertFalse(recorded["gate"])
        self.assertIn("no-advisor", recorded["reason"])
        low = self.mod.advise(FACTS, result={"confidence": "low", "choice": "skip"})
        self.assertEqual(low["decision"], "verify-and-record")
        self.assertNotEqual(low["choice"], "skip")


if __name__ == "__main__":
    unittest.main()
