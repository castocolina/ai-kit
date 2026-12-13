"""Ownership of the generated AGENTS.md block. Synthetic files only."""

import hashlib
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

SCRIPTS = Path(__file__).resolve().parents[1] / "skills/ai-kit-project-rules/scripts"


def _load():
    import importlib.util

    spec = importlib.util.spec_from_file_location(
        "generated_rules", SCRIPTS / "generated_rules.py"
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    with mock.patch.dict(sys.modules, {spec.name: module}):
        spec.loader.exec_module(module)
    return module


HAND = "# House notes\n\nKeep the deploy checklist.\n"
LOCAL = "\n@AGENTS.local.md\n"
BODY_A = "Generated rule A.\n"
BODY_B = "Generated rule B.\n"


class GeneratedBlockTest(unittest.TestCase):
    def setUp(self):
        self.mod = _load()
        self.tmp = Path(self.id().replace(".", "_"))
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.root = Path(self.dir.name)

    def _agents(self, text):
        path = self.root / "AGENTS.md"
        path.write_text(text, encoding="utf-8")
        return path

    def test_insert_preserves_handwritten_and_local_import(self):
        original = HAND + LOCAL
        path = self._agents(original)
        result = self.mod.apply(self.root, BODY_A, consent=True)
        text = path.read_text(encoding="utf-8")
        self.assertEqual(result.status, "insert")
        self.assertTrue(text.startswith(HAND))
        self.assertTrue(text.endswith(LOCAL))
        begin, end = text.index("<!-- ai-kit:generated"), text.index("<!-- /ai-kit:generated")
        self.assertLess(len(HAND), begin)
        self.assertLess(end, text.index("@AGENTS.local.md"))
        self.assertIn(BODY_A, text)

    def test_second_apply_is_byte_identical(self):
        path = self._agents(HAND + LOCAL)
        self.mod.apply(self.root, BODY_A, consent=True)
        first = path.read_bytes()
        result = self.mod.apply(self.root, BODY_A, consent=True)
        self.assertEqual(result.status, "unchanged")
        self.assertEqual(path.read_bytes(), first)

    def test_unedited_block_refreshes_when_body_changes(self):
        path = self._agents(HAND + LOCAL)
        self.mod.apply(self.root, BODY_A, consent=True)
        result = self.mod.apply(self.root, BODY_B, consent=True)
        text = path.read_text(encoding="utf-8")
        self.assertEqual(result.status, "update")
        self.assertIn(BODY_B, text)
        self.assertNotIn(BODY_A, text)
        self.assertTrue(text.startswith(HAND))
        self.assertTrue(text.endswith(LOCAL))

    def test_update_preserves_exact_prefix_and_suffix_bytes(self):
        for suffix in (b"\n", b"\n\nOwner notes\r\n\n", b""):
            for crlf in (False, True):
                with self.subTest(suffix=suffix, crlf=crlf):
                    path = self.root / "AGENTS.md"
                    prefix = b"# Owner\r\n\r\n"
                    old_block = self.mod.render_block(BODY_A).encode()[:-1]
                    if crlf:
                        old_block = old_block.replace(b"\n", b"\r\n")
                    new_block = self.mod.render_block(BODY_B).encode()[:-1]
                    path.write_bytes(prefix + old_block + suffix)
                    self.assertEqual(
                        self.mod.apply(self.root, BODY_A, consent=True).status, "unchanged"
                    )
                    result = self.mod.apply(self.root, BODY_B, consent=True)
                    self.assertEqual(result.status, "update")
                    self.assertEqual(path.read_bytes(), prefix + new_block + suffix)

    def test_edited_body_is_a_conflict_and_untouched(self):
        path = self._agents(HAND + LOCAL)
        self.mod.apply(self.root, BODY_A, consent=True)
        before = path.read_text(encoding="utf-8")
        path.write_text(before.replace(BODY_A, "Owner edited this.\n"), encoding="utf-8")
        owned = path.read_bytes()
        result = self.mod.apply(self.root, BODY_B, consent=True)
        self.assertEqual(result.status, "conflict")
        self.assertEqual(path.read_bytes(), owned)

    def test_duplicate_or_unbalanced_markers_refuse(self):
        block = self.mod.propose(HAND + LOCAL, BODY_A).text
        duplicated = block + "\n" + block
        path = self._agents(duplicated)
        before = path.read_bytes()
        result = self.mod.apply(self.root, BODY_B, consent=True)
        self.assertEqual(result.status, "refused")
        self.assertEqual(path.read_bytes(), before)
        unbalanced = HAND + "<!-- ai-kit:generated sha256=abc -->\n" + BODY_A + LOCAL
        path.write_text(unbalanced, encoding="utf-8")
        before = path.read_bytes()
        result = self.mod.apply(self.root, BODY_B, consent=True)
        self.assertEqual(result.status, "refused")
        self.assertEqual(path.read_bytes(), before)

    def test_symlink_escape_refuses_with_no_write(self):
        outside_dir = tempfile.TemporaryDirectory()
        self.addCleanup(outside_dir.cleanup)
        outside = Path(outside_dir.name)
        target = outside / "AGENTS.md"
        target.write_text(HAND + LOCAL, encoding="utf-8")
        link = self.root / "AGENTS.md"
        link.symlink_to(target)
        before = target.read_bytes()
        result = self.mod.apply(self.root, BODY_A, consent=True)
        self.assertEqual(result.status, "refused")
        self.assertEqual(target.read_bytes(), before)
        self.assertTrue(link.is_symlink())

    def test_preview_and_missing_consent_write_nothing(self):
        path = self._agents(HAND + LOCAL)
        before = path.read_bytes()
        preview = self.mod.propose(HAND + LOCAL, BODY_A)
        self.assertIn(BODY_A, preview.text)
        self.assertEqual(path.read_bytes(), before)
        refused = self.mod.apply(self.root, BODY_A, consent=False)
        self.assertEqual(refused.status, "refused")
        self.assertEqual(path.read_bytes(), before)

    def test_marker_carries_sha256_of_exact_body(self):
        proposed = self.mod.propose(HAND + LOCAL, BODY_A)
        digest = hashlib.sha256(BODY_A.encode()).hexdigest()
        self.assertIn(f"sha256={digest}", proposed.text)
        self.assertEqual(proposed.status, "insert")


if __name__ == "__main__":
    unittest.main()
