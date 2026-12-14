"""Exercise documented code-review re-entry blocks with synthetic attempts."""

import json
import subprocess
import tempfile
import unittest
from pathlib import Path

DOC = (
    Path(__file__).resolve().parents[1]
    / "skills/ai-kit-spec-execute-superpowers/references/code-review.md"
)


class ReviewReentry(unittest.TestCase):
    def test_reentry_and_resolution(self):
        text = DOC.read_text().split("## Fix state", 1)[1].split("## Cap stop answer", 1)[0]
        blocks = [part.split("```", 1)[0] for part in text.split("```bash\n")[1:]]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            cr = root / "superpowers-run-example-code-review"
            cr.mkdir()
            scalars = root / "scalars"
            shim = root / "shim.py"
            shim.write_text(
                'import sys\nc=sys.argv[1]\n'
                'print({"classify-dispatch-failure": "{\\"class\\":\\"ok\\"}", '
                '"implementer-status": "DONE", "runner-facts": "- - -"}[c])\n'
            )
            tools = root / "tools.py"
            tools.write_text('print(\'{"class":"partial","handover":"DONE_WITH_CONCERNS"}\')\n')
            scalars.write_text(
                f"QUOTA_PATH={root}/quota\nPROJECT_KEY=example\nCODE_REVIEW_ROUND=1\n"
                f"CWD={root}\nSHIM={shim}\nTOOLS_PY={tools}\nINJECTION_MODE=external_cli\n"
            )

            def run(block, attempt=None, retry="", check=True):
                block = block.replace(
                    "<SCALARS path printed by the task-paths block>", str(scalars)
                )
                block = block.replace(
                    "<empty for first launch, or authorized prior six-digit attempt ID>", retry
                )
                if attempt:
                    block = block.replace("<FIX_ATTEMPT printed by Fix state>", str(attempt))
                return subprocess.run(
                    ["bash", "-c", block], capture_output=True, text=True, check=check
                )

            legacy = cr / "iter1-fix-dispatch.json"
            legacy.write_text("old evidence")
            self.assertIn(str(legacy), run(blocks[0]).stdout)
            legacy.unlink()
            old_prompt = cr / "iter1-fix-prompt.txt"
            old_prompt.write_text("old prompt")
            self.assertIn("FIX_NEXT=owner_stop", run(blocks[0]).stdout)
            old_prompt.unlink()
            (cr / "iter1-fix-prompt.draft").write_text("unfinished")
            self.assertIn("FIX_NEXT=prepare", run(blocks[0]).stdout)
            (cr / "iter1-fix-prompt.ready").write_text("authorized")
            self.assertIn("FIX_NEXT=claim", run(blocks[0]).stdout)
            claim = blocks[1].replace(
                "<SCALARS path printed by the task-paths block>", str(scalars)
            ).replace("<empty for first launch, or authorized prior six-digit attempt ID>", "")
            callers = [
                subprocess.Popen(
                    ["bash", "-c", claim], stdout=subprocess.PIPE, stderr=subprocess.PIPE
                )
                for _ in range(2)
            ]
            outputs = [caller.communicate() for caller in callers]
            self.assertEqual(sorted(caller.returncode for caller in callers), [0, 1])
            self.assertEqual(sum(b"FIX_NEXT=launch" in out for out, _ in outputs), 1)
            attempt = cr / "iter1-fix-attempt-000001"
            self.assertTrue(Path(f"{attempt}.claim").is_file())
            self.assertNotEqual(run(blocks[1], check=False).returncode, 0)
            self.assertIn("FIX_NEXT=resolve", run(blocks[0]).stdout)
            self.assertIn("FIX_NEXT=owner_stop", run(blocks[2], attempt).stdout)
            Path(f"{attempt}.dispatch.exit").write_text("0\n")
            Path(f"{attempt}.dispatch.json").write_text("broken")
            self.assertIn("FIX_NEXT=owner_stop", run(blocks[2], attempt).stdout)
            Path(f"{attempt}.dispatch.json").write_text(json.dumps({"status": "ok"}))
            Path(f"{attempt}.dispatch.exit").write_text("1\n")
            self.assertIn("FIX_NEXT=owner_stop", run(blocks[2], attempt).stdout)
            Path(f"{attempt}.dispatch.exit").write_text("0\n")
            result = run(blocks[2], attempt).stdout
            self.assertIn("FIX_NEXT=record", result)
            self.assertIn("FIX_HANDOVER=DONE_WITH_CONCERNS", result)
            tools.write_text("print('malformed')\n")
            self.assertIn("FIX_NEXT=owner_stop", run(blocks[2], attempt).stdout)
            tools.write_text('print(\'{"class":"done","handover":"DONE"}\')\n')
            Path(f"{attempt}.mode").write_text("native\n")
            self.assertIn("FIX_NEXT=owner_stop", run(blocks[2], attempt).stdout)
            Path(f"{attempt}.native-status").write_text("DONE\n")
            self.assertIn("FIX_NEXT=record", run(blocks[2], attempt).stdout)
            Path(f"{attempt}.native-status").write_text("BLOCKED\n")
            self.assertIn("FIX_NEXT=owner_stop", run(blocks[2], attempt).stdout)
            (cr / "iter1-fix-report.md").write_text("prior report")
            self.assertIn("REPORT_MODE=append", run(blocks[1], retry="000001").stdout)
            self.assertEqual((cr / "iter1-fix-report.md").read_text(), "prior report")
            self.assertTrue(Path(f"{attempt}.dispatch.json").exists())
            self.assertTrue((cr / "iter1-fix-attempt-000002.claim").is_file())
            self.assertNotEqual(run(blocks[1], retry="000001", check=False).returncode, 0)
