"""Distribution route documentation keeps release and safety boundaries local."""
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TEXT = (ROOT / "README.md").read_text(encoding="utf-8")


def section(start, end):
    return TEXT.split(start, 1)[1].split(end, 1)[0]


class DistributionDocs(unittest.TestCase):
    def test_pinned_template_and_safety_boundaries(self):
        text = section("### Direct skills CLI route", "### Claude marketplace")
        for required in (
            "npx --yes skills@1.9.0 add "
            "https://github.com/castocolina/ai-kit/tree/<published-ref>/dist/skills "
            "--agent <id> --global --copy --yes",
            "npx --yes skills@1.9.0 add "
            "https://github.com/castocolina/ai-kit/tree/"
            "cd6168a2ce427d1952ad5878df03a66a17aac491/dist/skills "
            "--agent codex --global --copy --yes",
            "preprovisioned", "public GitHub", "registry download",
            "verified ref", "independent pins", "overwrite", "clean target",
            "Bare `castocolina/ai-kit`", "copied its evals", "dry run", "skills only",
            "no ai-kit ledger", "migration", "conflict check", "reconciliation",
        ):
            with self.subTest(required=required):
                self.assertIn(required, text)

    def test_marketplace_example_and_local_link(self):
        text = section("### Claude marketplace", "## Contents")
        for required in (
            "[Local marketplace manifest](.claude-plugin/marketplace.json)",
            "claude plugin marketplace add https://github.com/castocolina/ai-kit.git",
            'claude plugin marketplace add "$1"',
            "claude plugin install ai-kit@ai-kit --scope user",
            "claude plugin details ai-kit", "Claude Code 2.1.334", "16 dist",
            "Standalone `--plugin-dir`", "```bash\n(\n", "\n)\n```",
        ):
            with self.subTest(required=required):
                self.assertIn(required, text)
        self.assertTrue((ROOT / ".claude-plugin/marketplace.json").is_file())

    def test_installer_sections_describe_scope(self):
        install = section("## Install", "### Direct skills CLI route")
        self.assertIn("Node >=22.20.0", install)
        how = section("## How the installer works", "### The install wizard")
        for required in ("AI_KIT_SKILL_HOSTS", "PI_CODING_AGENT_DIR", "independent", "unverified"):
            self.assertIn(required, how)
        choose = section("#### Choose keys", "#### Arrange keys (one pane per host)")
        self.assertIn("`dist/skills`", choose)
        headless = section("### Headless install (CI / containers / no TTY)", "## Updating")
        for required in ("999.22", "replay", "never fetches or updates the repository"):
            self.assertIn(required, headless)


if __name__ == "__main__":
    unittest.main()
