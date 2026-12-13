"""Distribution route documentation keeps release and safety boundaries local."""
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TEXT = (ROOT / "README.md").read_text(encoding="utf-8")


def section(start, end):
    return TEXT.split(start, 1)[1].split(end, 1)[0]


class DistributionDocs(unittest.TestCase):
    def test_pinned_template_and_safety_boundaries(self):
        text = section("### Direct skills CLI route (template)", "### Local Claude marketplace")
        for required in (
            "npx --yes skills@1.9.0 add "
            "https://github.com/castocolina/ai-kit/tree/<published-ref>/dist/skills "
            "--agent <id> --global --copy --yes",
            "published and verified", "independent pins", "overwrite", "clean target",
            "castocolina/ai-kit", "dry run", "skills only",
        ):
            with self.subTest(required=required):
                self.assertIn(required, text)

    def test_marketplace_example_and_local_link(self):
        text = section("### Local Claude marketplace", "## Contents")
        for required in (
            "[local marketplace](.claude-plugin/marketplace.json)",
            "claude plugin marketplace add", "claude plugin install ai-kit@ai-kit --scope user",
            "claude plugin details ai-kit", "Claude Code 2.1.334", "17 dist",
            "not yet published", "```bash\n(\n", "\n)\n```",
        ):
            with self.subTest(required=required):
                self.assertIn(required, text)
        self.assertTrue((ROOT / ".claude-plugin/marketplace.json").is_file())

    def test_installer_sections_describe_scope(self):
        install = section("## Install", "### Direct skills CLI route (template)")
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
