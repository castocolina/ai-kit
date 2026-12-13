"""Fixture contracts for playbook proposals, the worktree hook and event text."""

import hashlib
import importlib
import importlib.util
import os
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

MODULE = (
    Path(__file__).resolve().parents[1]
    / "skills/ai-kit-project-rules/scripts/playbooks.py"
)
spec = importlib.util.spec_from_file_location("playbooks", MODULE)
assert spec is not None and spec.loader is not None
playbooks = importlib.util.module_from_spec(spec)
spec.loader.exec_module(playbooks)

ASSETS = MODULE.parent.parent / "assets" / "playbooks"
EVENTS = (
    "session-start", "worktree-created", "end-of-unit", "ci-wait", "pr-review",
    "delegation", "delegation-brief", "quota", "requirement-intake", "audit",
    "milestone-close", "worktree-closed",
)


def _init_git(root: Path) -> None:
    subprocess.run(["git", "init", "-q", str(root)], check=True, capture_output=True)
    subprocess.run(
        ["git", "-C", str(root), "config", "user.email", "t@example.com"],
        check=True, capture_output=True,
    )
    subprocess.run(
        ["git", "-C", str(root), "config", "user.name", "Test"],
        check=True, capture_output=True,
    )


def _managed(body: str) -> str:
    digest = hashlib.sha256(body.encode()).hexdigest()
    return f"<!-- ai-kit:playbook sha256={digest} -->\n{body}"


class ProposeTests(unittest.TestCase):
    def test_absent_tree_is_owned_and_unchanged(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            first = playbooks.propose(root)
            second = playbooks.propose(root)
            self.assertEqual(first, second)
            self.assertEqual(list(root.iterdir()), [])
            docs = [p for p in first["proposals"] if p["path"].startswith("docs/")]
            self.assertEqual(len(docs), len(EVENTS) + 1)
            self.assertTrue(all(p["original_sha256"] is None and p["owned"] for p in docs))

    def test_identical_managed_file_stays_owned(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            proposed = playbooks.propose(root)
            target = next(p for p in proposed["proposals"] if p["path"].endswith("index.md"))
            path = root / target["path"]
            path.parent.mkdir(parents=True)
            path.write_bytes(target["content"].encode().replace(b"\n", b"\r\n"))
            again = playbooks.propose(root)
            got = next(p for p in again["proposals"] if p["path"] == target["path"])
            self.assertTrue(got["owned"])
            self.assertEqual(got["original_sha256"], hashlib.sha256(path.read_bytes()).hexdigest())

    def test_edited_foreign_and_binary_are_not_owned(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            base = root / "docs/run-book/playbooks"
            base.mkdir(parents=True)
            edited = base / "quota.md"
            edited.write_text(_managed("not the shipped body\n"))
            foreign = base / "ci-wait.md"
            foreign.write_text("developer notes\n")
            binary = base / "pr-review.md"
            binary.write_bytes(b"\0binary")
            result = playbooks.propose(root)
            by_name = {Path(p["path"]).name: p for p in result["proposals"]}
            self.assertFalse(by_name["quota.md"]["owned"])
            self.assertFalse(by_name["ci-wait.md"]["owned"])
            self.assertFalse(by_name["pr-review.md"]["owned"])
            self.assertIsNotNone(by_name["pr-review.md"]["original_sha256"])
            self.assertTrue(any("binary" in item for item in result["unresolved"]))

    def test_symlink_and_unreadable_are_not_read_as_owned(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            base = root / "docs/run-book/playbooks"
            base.mkdir(parents=True)
            outside = root / "outside.md"
            outside.write_text("secret\n")
            link = base / "delegation.md"
            link.symlink_to(outside)
            blocked = base / "end-of-unit.md"
            blocked.write_text("x\n")
            blocked.chmod(0)
            try:
                result = playbooks.propose(root)
            finally:
                blocked.chmod(stat.S_IWUSR | stat.S_IRUSR)
            by_name = {Path(p["path"]).name: p for p in result["proposals"]}
            self.assertFalse(by_name["delegation.md"]["owned"])
            self.assertIsNone(by_name["delegation.md"]["original_sha256"])
            self.assertNotIn("secret", by_name["delegation.md"]["content"])
            if os.geteuid() != 0:
                self.assertFalse(by_name["end-of-unit.md"]["owned"])
                self.assertTrue(any("unreadable" in item for item in result["unresolved"]))

    def test_directory_destination_is_not_owned(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "docs/run-book/playbooks/session-start.md").mkdir(parents=True)
            result = playbooks.propose(root)
            item = next(p for p in result["proposals"] if p["path"].endswith("session-start.md"))
            self.assertFalse(item["owned"])
            self.assertIsNone(item["original_sha256"])

class HookTests(unittest.TestCase):
    def test_custom_hook_is_kept_and_alternative_names_it(self):
        with self._repo() as raw:
            root = Path(raw)
            hooks = root / ".git-hooks"
            hooks.mkdir()
            hook = hooks / "post-checkout"
            hook.write_text("#!/bin/sh\necho user\n")
            result = playbooks.propose(root)
            self.assertFalse(any(p["path"].endswith("post-checkout") for p in result["proposals"]))
            self.assertTrue(hook.read_text().startswith("#!/bin/sh"))
            self.assertTrue(any("existing hook kept" in item for item in result["unresolved"]))
            self.assertTrue(any(str(hook) in item for item in result["unresolved"]))

    def test_symlink_hooks_path_is_refused(self):
        with self._repo() as raw:
            root = Path(raw)
            real = root / "real-hooks"
            real.mkdir()
            linked = root / "linked-hooks"
            linked.symlink_to(real)
            subprocess.run(
                ["git", "-C", str(root), "config", "core.hooksPath", "linked-hooks"],
                check=True, capture_output=True,
            )
            result = playbooks.propose(root)
            self.assertTrue(any("symlink" in item or "left untouched" in item
                                for item in result["unresolved"]))
            self.assertFalse((real / "post-checkout").exists())

    def test_hook_script_gates_on_new_linked_worktree(self):
        hook = (ASSETS / "post-checkout").read_text(encoding="utf-8")
        self.assertIn('*[!0]*', hook)
        self.assertIn('"$flag" = 1', hook)
        self.assertIn("git_dir", hook)
        self.assertIn("common", hook)
        self.assertIn("make setup-dev", hook)
        self.assertIn('"runtime-identity","--raw"', hook)
        self.assertIn("install @opengsd/gsd-core", hook)
        self.assertNotIn("fold.py index", hook)

    def test_proposed_bytes_initialize_each_linked_worktree_once(self):
        with self._repo() as raw:
            root = Path(raw)
            subprocess.run(["git", "-C", str(root), "commit", "--allow-empty", "-qm", "initial"],
                           check=True, capture_output=True)
            proposal = next(p for p in playbooks.propose(root)["proposals"]
                            if p["path"] == ".git-hooks/post-checkout")
            hook = root / proposal["path"]
            hook.parent.mkdir()
            hook.write_text(proposal["content"])
            hook.chmod(0o755)
            self.assertTrue(hook.read_bytes().startswith(b"#!/bin/sh\n# ai-kit:playbook"))
            for name in ("one", "two"):
                tree = root / name
                subprocess.run(
                    ["git", "-C", str(root), "worktree", "add", "--detach", "-q", str(tree)],
                    check=True, capture_output=True,
                )
                (tree / "Makefile").write_text("setup-dev:\n\t@echo setup >> setup.log\n")
                env = dict(os.environ, GIT_DIR=str(root / ".git"), GIT_WORK_TREE=str(root))
                for _ in range(2):
                    subprocess.run([str(hook), "0" * 64, "a" * 64, "1"], cwd=tree, env=env,
                                   check=True, capture_output=True)
                self.assertEqual((tree / "setup.log").read_text(), "setup\n")
            self.assertFalse((root / "setup.log").exists())

    def _repo(self):
        outer = tempfile.TemporaryDirectory()
        self.addCleanup(outer.cleanup)
        _init_git(Path(outer.name))
        return outer


class AssetContractTests(unittest.TestCase):
    def test_index_links_every_event(self):
        index = (ASSETS / "index.md").read_text(encoding="utf-8")
        for name in EVENTS:
            self.assertIn(f"]({name}.md)", index)
            self.assertTrue((ASSETS / f"{name}.md").is_file())

    def test_delegation_has_five_rails_and_failure_ladder(self):
        brief = (ASSETS / "delegation-brief.md").read_text(encoding="utf-8")
        delegation = (ASSETS / "delegation.md").read_text(encoding="utf-8")
        header = brief.split("```text\n", 1)[1].split("\n```", 1)[0]
        self.assertLessEqual(len(header), 850)
        for clause in (
            "Never kill a process you did not start or a PID from untrusted records.",
            "No live CLI probes or real credentials; use job-owned fake binaries.",
            "Scratch only in the job temp directory or ./tmp/.",
            "Put more than a short command in a script, not an inline chain.",
            "Pass these rails to further subagents.",
            "For advice use decisions-advisor first; use decisions-classifier if available.",
            "Never ask jev directly. Ask about setup once; "
            "if unavailable, decide without blocking.",
            "After fixes rerun failing targets; run the full suite once at the end.",
            "Stop and report steps over twice their estimate.",
            "Use available codebase-memory, then verify source; do not block on index sync",
            "add startup checks beyond worktree initialization.",
            "Export the real-home refusal guard. Never test real configs; compare their mtimes",
            "at close only with owner permission. Rails are advisory.",
        ):
            with self.subTest(clause=clause):
                self.assertIn(clause, header)
        for clause in (
            "20 to 30 minutes", "same session", "new session", "foreground",
            "does not switch harness", "Ask about setup once only", "without blocking",
            "note that the backend was not used", "twice its estimate",
        ):
            self.assertIn(clause, delegation)

    def test_delegation_header_matches_dispatch_and_generated_doc(self):
        brief = (ASSETS / "delegation-brief.md").read_text(encoding="utf-8")
        header = brief.split("```text\n", 1)[1].split("\n```", 1)[0]
        review_root = str(MODULE.parents[2] / "ai-kit-spec-review")
        sys.path.insert(0, review_root)
        try:
            execute = importlib.import_module("ai_kit_spec.execute_dispatch")
            review = importlib.import_module("ai_kit_spec.reviewer_dispatch")
        finally:
            sys.path.remove(review_root)
        self.assertEqual(header, "\n".join(execute.DELEGATION_RAILS))
        self.assertEqual(header, "\n".join(review.DELEGATION_RAILS))
        generated = MODULE.parents[3] / "docs/run-book/playbooks/delegation-brief.md"
        self.assertEqual(generated.read_text(encoding="utf-8"), _managed(brief))
        self.assertEqual(playbooks._event_text("delegation-brief"), _managed(brief))

    def test_quota_uses_session_wake_and_personal_cap(self):
        text = (ASSETS / "quota.md").read_text(encoding="utf-8")
        self.assertIn("ai-kit-session-wake.py arm --reset-text", text)
        self.assertIn("ai-kit-session-wake.py arm --reset-at", text)
        self.assertIn("Do not call disarm after done", text)
        self.assertIn("current, positively verified personal subscription", text)
        self.assertIn("matching personal usage window", text)
        self.assertIn("Neither a cap nor reset text alone proves", text)
        self.assertIn("enterprise or API", text)
        generated = MODULE.parents[3] / "docs/run-book/playbooks/quota.md"
        self.assertEqual(generated.read_text(encoding="utf-8"), _managed(text))
        self.assertIn("progress: <local time> | <current step> | started <start time>", text)
        self.assertIn("opts in", text)

    def test_end_of_unit_folds_and_refuses_validate(self):
        text = (ASSETS / "end-of-unit.md").read_text(encoding="utf-8")
        self.assertIn("references/folding-policy.md", text)
        self.assertIn("make test-unit", text)
        self.assertIn("Never substitute `make validate`", text)
        self.assertIn("--force-with-lease", text)
        self.assertIn("primary remote", text)
        self.assertIn("owner's consent", text)
        self.assertIn("herdr", text)

    def test_ci_and_review_reuse_existing_clients(self):
        ci = (ASSETS / "ci-wait.md").read_text(encoding="utf-8")
        review = (ASSETS / "pr-review.md").read_text(encoding="utf-8")
        self.assertIn("gsd-tools query verification.status", ci)
        self.assertIn("Do not switch CI vendor", ci)
        self.assertIn("receiving-code-review", review)
        self.assertIn("Do not call a second vendor", review)

    def test_show_rejects_path_traversal(self):
        with self.assertRaises(SystemExit):
            playbooks._event_text("../decisions")


if __name__ == "__main__":
    unittest.main()
