import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL_DIR = ROOT / "skills/ai-kit-spec-execute"
STATE = SKILL_DIR / "references/state-management.md"


class SeedReentryTests(unittest.TestCase):
    def run_seed(
        self, injection, *, task="1", seeded="1", round_="1", last="lane/a", last_present=True
    ):
        text = STATE.read_text(encoding="utf-8")
        block = (
            text.split("**Seed a new task:**", 1)[1].split("```bash\n", 1)[1].split("\n```", 1)[0]
        )
        with tempfile.TemporaryDirectory() as tmp:
            run = Path(tmp) / "task"
            run.mkdir()
            scalars = Path(tmp) / "scalars"
            scalars.write_text("", encoding="utf-8")
            if injection is not None:
                (run / "INJECTION_JSON.json").write_text(injection, encoding="utf-8")
            env = {
                **os.environ,
                "RUN_DIR": str(run),
                "SCALARS": str(scalars),
                "TASK_N": task,
                "SEEDED_TASK": seeded,
                "FIX_ROUND": round_,
                "SKILL_DIR": str(SKILL_DIR),
            }
            if last_present:
                env["LAST_DISPATCHED_KEY"] = last
            else:
                env.pop("LAST_DISPATCHED_KEY", None)
            result = subprocess.run(
                ["bash", "-c", block],
                env=env,
                text=True,
                capture_output=True,
                timeout=10,
                check=False,
            )
            files = {p.name: p.read_text(encoding="utf-8") for p in run.iterdir()}
            return result, scalars.read_text(encoding="utf-8"), files

    def test_fix_round_reuses_task_injection_including_session_model(self):
        cases = [
            ({"mode": "external_cli", "key": "lane/a", "runtime": "codex", "model": "m"}, "lane/a"),
            ({"mode": "native", "key": "lane/a", "runtime": None, "model": "m"}, "lane/a"),
            (
                {
                    "mode": "native",
                    "key": "",
                    "runtime": "",
                    "model": "m",
                    "fallback": "session",
                },
                "",
            ),
            ({"mode": "native", "key": "", "runtime": "", "model": ""}, ""),
            ({"mode": "native", "key": "", "runtime": "", "model": "", "fallback": "session"}, ""),
        ]
        for inj, key in cases:
            for round_ in ("1", "2", "3"):
                with self.subTest(inj=inj, round=round_):
                    raw = json.dumps(inj)
                    result, scalars, files = self.run_seed(raw, round_=round_, last=key)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertIn("REUSE_FIX_INJECTION", result.stdout)
                    self.assertIn(f"INJECTION_KEY={key}\n", scalars)
                    self.assertIn(f"INJECTION_MODE={inj['mode']}\n", scalars)
                    self.assertIn(f"INJECTION_RUNTIME={inj['runtime'] or ''}\n", scalars)
                    self.assertEqual(files, {"INJECTION_JSON.json": raw})

    def test_invalid_or_unproven_injection_stops_before_seed(self):
        valid = {"mode": "native", "key": "lane/a", "runtime": "", "model": "m"}
        cases = [
            (None, "lane/a", True),
            ("{", "lane/a", True),
            (json.dumps(valid), "other", True),
            (json.dumps({**valid, "mode": "quota_exhausted"}), "lane/a", True),
            (json.dumps({**valid, "model": None}), "lane/a", True),
            (json.dumps({**valid, "key": ""}), "", False),
            (json.dumps({**valid, "mode": "external_cli", "runtime": ""}), "lane/a", True),
            (
                json.dumps({**valid, "mode": "external_cli", "key": "  ", "runtime": "codex"}),
                "  ", True,
            ),
            (json.dumps({**valid, "mode": "external_cli", "runtime": "  "}), "lane/a", True),
            (
                json.dumps({**valid, "mode": "external_cli", "runtime": "codex", "model": "  "}),
                "lane/a", True,
            ),
        ]
        for raw, last, present in cases:
            with self.subTest(raw=raw, last=last, present=present):
                result, scalars, files = self.run_seed(raw, last=last, last_present=present)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("STOP and tell the owner", result.stderr)
                self.assertNotIn("REUSE_FIX_INJECTION", result.stdout)
                self.assertEqual(scalars, "")
                self.assertNotIn("EXCLUDED_KEYS_JSON.json", files)

    def test_control_characters_are_rejected_before_scalar_writes(self):
        valid = {"mode": "external_cli", "key": "lane/a", "runtime": "codex", "model": "m"}
        for char in (*map(chr, range(32)), chr(127)):
            for field in (
                "key",
                "runtime",
                "model",
                "effort",
                "service_tier",
                "pool",
                "fallback",
                "ladder_keys",
            ):
                with self.subTest(char=ord(char), field=field):
                    value = "bad" + char + "value"
                    injection = {**valid, field: [value] if field == "ladder_keys" else value}
                    last = value if field == "key" and char != "\0" else "lane/a"
                    result, scalars, files = self.run_seed(json.dumps(injection), last=last)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn("STOP and tell the owner", result.stderr)
                    self.assertEqual(scalars, "")
                    self.assertEqual(set(files), {"INJECTION_JSON.json"})

    def test_fresh_task_and_later_rounds_keep_normal_seed(self):
        for seeded, round_ in (("2", "1"), ("1", "0"), ("1", "4"), ("1", "5")):
            with self.subTest(seeded=seeded, round=round_):
                result, scalars, files = self.run_seed(None, seeded=seeded, round_=round_)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertNotIn("REUSE_FIX_INJECTION", result.stdout)
                self.assertEqual(json.loads(files["EXCLUDED_KEYS_JSON.json"]), [])
                self.assertEqual(json.loads(files["PRIOR_REASONS_JSON.json"]), {})
                self.assertEqual("SEEDED_TASK=1\n" in scalars, seeded != "1")


if __name__ == "__main__":
    unittest.main()
