"""The marketplace selects only the manifest's distribution skill roots."""
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class MarketplaceDistribution(unittest.TestCase):
    def test_manifest_skill_paths_and_default_components(self):
        manifest = json.loads((ROOT / "tools/dist_manifest.json").read_text())
        marketplace = json.loads((ROOT / ".claude-plugin/marketplace.json").read_text())
        self.assertEqual(marketplace["name"], "ai-kit")
        self.assertTrue(marketplace["owner"]["name"])
        self.assertEqual(len(marketplace["plugins"]), 1)
        plugin = marketplace["plugins"][0]
        self.assertEqual((plugin["name"], plugin["source"]), ("ai-kit", "./"))
        names = []
        for source in manifest["skills"]:
            self.assertRegex(source, r"^skills/[a-z0-9]+(?:-[a-z0-9]+)*$")
            name = source.split("/")[1]
            self.assertTrue((ROOT / source / "SKILL.md").is_file(), source)
            names.append(name)
        self.assertEqual(len(names), len(set(names)), "duplicate skill IDs")
        self.assertEqual(plugin["skills"], [f"./dist/skills/{name}" for name in sorted(names)])
        self.assertNotIn("skills", json.loads((ROOT / ".claude-plugin/plugin.json").read_text()))
        for component in ("commands", "agents", "hooks", "mcpServers", "lspServers"):
            self.assertNotIn(component, plugin, f"{component} must retain default discovery")
        self.assertTrue((ROOT / "agents/ai-kit-judge.md").is_file())


if __name__ == "__main__":
    unittest.main()
