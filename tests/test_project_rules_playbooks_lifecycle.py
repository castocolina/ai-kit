"""Fixture-only lifecycle playbooks, evidence privacy and synthetic git checks."""

import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SCRIPTS = REPO / "skills/ai-kit-project-rules/scripts"
ASSETS = REPO / "skills/ai-kit-project-rules/assets/playbooks"
sys.path.insert(0, str(SCRIPTS))

TOKEN = "ghp_" + "A" * 36
HOME_PATH = "/home/ada/secret-note"
EMAIL = "ada@example.com"
HOSTILE = "evil-id-should-not-leak"


def _load(name):
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / f"{name}.py")
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


evidence = _load("playbooks_evidence")
lifecycle = _load("playbooks_lifecycle")


def _git(repo, *args):
    subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True)


def _init(repo):
    _git(repo, "init", "-q", "-b", "main")
    _git(repo, "config", "user.email", "dev@example.com")
    _git(repo, "config", "user.name", "Dev")


def _commit(repo, message):
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", message)


def _contains_raw(value, needles):
    if isinstance(value, str):
        return any(needle in value for needle in needles)
    if isinstance(value, dict):
        return any(_contains_raw(item, needles) for item in value.values()) or any(
            needle in key for key in value for needle in needles
        )
    if isinstance(value, (list, tuple)):
        return any(_contains_raw(item, needles) for item in value)
    return False


class EvidenceTests(unittest.TestCase):
    def test_learned_rails_keep_safe_rows_and_drop_secrets(self):
        needles = (TOKEN, HOME_PATH, EMAIL, HOSTILE)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "rails.jsonl"
            rows = [
                {"session": "current", "source": "correction", "consent": True,
                 "rule": "Re-run only the failing target."},
                {"session": "previous", "source": "correction", "consent": True,
                 "rule": "Re-run only the failing target."},
                {"session": "current", "source": "correction", "consent": True,
                 "rule": f"never log {TOKEN}"},
                {"session": "current", "source": "correction", "consent": True,
                 "rule": f"see {HOME_PATH}"},
                {"session": "current", "source": "correction", "consent": True,
                 "rule": f"mail {EMAIL}"},
                {"session": "bogus", "source": "correction", "consent": True, "rule": "Nope."},
                {"session": "current", "source": "memory", "consent": True, "rule": "Skip memory."},
            ]
            path.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
            result = evidence.learned_rails([path])
            self.assertEqual(result["schema_version"], 1)
            self.assertEqual(len(result["rails"]), 2)
            self.assertEqual(
                {row["session"] for row in result["rails"]}, {"current", "previous"}
            )
            self.assertTrue(all(row["source"] == "correction" for row in result["rails"]))
            self.assertFalse(_contains_raw(result, needles))
            again = evidence.learned_rails([path, path])
            self.assertEqual(again["rails"], result["rails"])

    def test_malformed_and_unreadable_sources_are_generic(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            bad = root / "bad.jsonl"
            bad.write_text("this is not json\n", encoding="utf-8")
            with self.assertRaises(evidence.EvidenceError) as caught:
                evidence.learned_rails([bad])
            self.assertNotIn("this is not json", str(caught.exception))
            missing = root / "missing.jsonl"
            with self.assertRaises(evidence.EvidenceError) as caught:
                evidence.learned_rails([missing])
            self.assertNotIn("missing", str(caught.exception))
            link = root / "link.jsonl"
            link.symlink_to(bad)
            with self.assertRaises(evidence.EvidenceError):
                evidence.learned_rails([link])

    def test_cli_emits_schema_and_hides_stderr_values(self):
        needles = (TOKEN, HOME_PATH, EMAIL)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "one.jsonl"
            path.write_text(
                json.dumps(
                    {"session": "current", "source": "correction", "consent": True,
                     "rule": "Stop at twice the estimate."}
                )
                + "\n",
                encoding="utf-8",
            )
            proc = subprocess.run(
                [sys.executable, str(SCRIPTS / "playbooks_evidence.py"),
                 "redacted-search", "--source", str(path)],
                capture_output=True, text=True, check=False,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            payload = json.loads(proc.stdout)
            self.assertEqual(payload["rails"][0]["rule"], "Stop at twice the estimate.")
            self.assertFalse(_contains_raw(payload, needles))
            noisy = Path(directory) / "noisy.jsonl"
            noisy.write_text("not-json " + TOKEN + "\n", encoding="utf-8")
            proc = subprocess.run(
                [sys.executable, str(SCRIPTS / "playbooks_evidence.py"),
                 "redacted-search", "--source", str(noisy)],
                capture_output=True, text=True, check=False,
            )
            self.assertEqual(proc.returncode, 1)
            self.assertNotIn(TOKEN, proc.stderr)
            self.assertNotIn(str(noisy), proc.stderr)

    def test_conflicting_markers_stay_pending(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "marks.jsonl"
            rows = [
                {"consent": True, "kind": "audit", "id": "check-1", "status": "implemented"},
                {"consent": True, "kind": "audit", "id": "check-1", "status": "lost"},
                {"consent": True, "kind": "intake", "id": "wish-2", "status": "deferred"},
            ]
            path.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
            result = evidence.classify_markers([path])
            by_id = {row["id"]: row["status"] for row in result["markers"]}
            self.assertEqual(by_id["check-1"], "pending")
            self.assertEqual(by_id["wish-2"], "deferred")

    def test_markers_cli_repeats_sources_and_hides_errors(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "markers.jsonl"
            rows = [
                {"consent": True, "kind": "audit", "id": "check-1", "status": "lost"},
                {"consent": True, "kind": "audit", "id": "check-1", "status": "implemented"},
            ]
            path.write_text("".join(json.dumps(row) + "\n" for row in rows))
            cmd = [sys.executable, str(SCRIPTS / "playbooks_evidence.py"), "markers"]
            proc = subprocess.run([*cmd, "--source", str(path), "--source", str(path)],
                                  capture_output=True, text=True, check=False)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertEqual(json.loads(proc.stdout)["markers"][0]["status"], "pending")
            proc = subprocess.run([*cmd, "--source", str(path) + "-missing"],
                                  capture_output=True, text=True, check=False)
            self.assertEqual(proc.returncode, 1)
            self.assertNotIn(str(path), proc.stderr)

    def test_markers_require_consent_and_reject_secret_ids(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "markers"
            path.write_text(json.dumps({"kind": "audit", "id": "safe", "status": "lost"}) + "\n")
            self.assertEqual(evidence.classify_markers([path])["markers"], [])
            marker = {"consent": True, "kind": "audit", "id": TOKEN, "status": "lost"}
            path.write_text(json.dumps(marker) + "\n")
            with self.assertRaises(evidence.EvidenceError):
                evidence.classify_markers([path])

    def test_read_error_traceback_hides_path(self):
        import traceback
        with self.assertRaises(evidence.EvidenceError) as caught:
            evidence.learned_rails([Path("/home/private/missing")])
        self.assertNotIn("/home/private", "".join(traceback.format_exception(caught.exception)))

    def test_empty_source_writes_nothing(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "empty.jsonl"
            path.write_text("", encoding="utf-8")
            before = path.read_bytes()
            result = evidence.learned_rails([path])
            self.assertEqual(result["rails"], [])
            self.assertEqual(path.read_bytes(), before)


class LifecycleTests(unittest.TestCase):
    def test_playbooks_name_steps_and_parent_handoff(self):
        required = {
            "requirement-intake.md": ("implemented", "partly done", "decided otherwise",
                                      "deferred", "lost", "claimed but missing"),
            "audit.md": ("redacted-search", "pending", "live run"),
            "milestone-close.md": ("close_blocked", "inventory", "one commit"),
            "worktree-closed.md": ("merge-tree", "local tag", "scan"),
        }
        for name, needles in required.items():
            text = (ASSETS / name).read_text(encoding="utf-8")
            self.assertRegex(text, r"^# ")
            self.assertIn("## 1.", text)
            self.assertIn("parent", text.lower())
            for needle in needles:
                self.assertIn(needle, text)

    def test_control_character_location_is_hashed(self):
        self.assertTrue(lifecycle._safe_location("bad\nname").startswith("sha256:"))

    def test_git_environment_is_ignored(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            _init(root)
            (root / "a").write_text("base")
            _commit(root, "base")
            _git(root, "branch", "side")
            previous = os.environ.get("GIT_DIR")
            os.environ["GIT_DIR"] = str(root / "missing")
            try:
                result = lifecycle.classify_branch(root, "main", "side")
                self.assertEqual(result["classification"], "merged")
            finally:
                if previous is None:
                    del os.environ["GIT_DIR"]
                else:
                    os.environ["GIT_DIR"] = previous

    def test_review_only_item_blocks_close(self):
        result = lifecycle.group_open_items(
            [
                {"id": "a", "theme": "docs", "size": "small", "dependencies": [],
                 "owner": "dev", "homes": ["todo"]},
                {"id": "b", "theme": "docs", "size": "small", "dependencies": ["a"],
                 "owner": "dev", "homes": ["review"]},
            ]
        )
        self.assertTrue(result["close_blocked"])
        self.assertIn("b", result["unresolved"])
        self.assertIn("a", [item["id"] for item in result["groups"]["docs"]])

    def test_inventory_lists_references_and_does_not_write(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            _init(root)
            planning = root / ".planning"
            planning.mkdir()
            (planning / "notes.md").write_text("see old/plan.md\n", encoding="utf-8")
            (root / "README.md").write_text("old/plan.md stays linked\n", encoding="utf-8")
            (root / "blob.bin").write_bytes(b"\x00\x01")
            link = root / "skip.md"
            link.symlink_to(root / "README.md")
            _commit(root, "seed")
            before = subprocess.run(
                ["git", "-C", str(root), "status", "--porcelain"],
                capture_output=True, text=True, check=True,
            ).stdout
            result = lifecycle.relocation_inventory(root, {"old/plan.md": "new/plan.md"})
            after = subprocess.run(
                ["git", "-C", str(root), "status", "--porcelain"],
                capture_output=True, text=True, check=True,
            ).stdout
            self.assertEqual(before, after)
            referred = {item["refers_to"] for item in result["references"]}
            self.assertIn("old/plan.md", referred)
            self.assertTrue(any(item.startswith("unsupported:") for item in result["unresolved"]))
            self.assertTrue(result["moves"][0]["source"] == "old/plan.md")

    def test_branch_classes_and_no_ref_changes(self):
        with tempfile.TemporaryDirectory() as directory:
            repo = Path(directory)
            _init(repo)
            (repo / "file.txt").write_text("base\n", encoding="utf-8")
            _commit(repo, "base")
            _git(repo, "branch", "feature")
            (repo / "file.txt").write_text("main\n", encoding="utf-8")
            _commit(repo, "main moves")
            _git(repo, "checkout", "-q", "feature")
            (repo / "file.txt").write_text("main\n", encoding="utf-8")
            _commit(repo, "rewritten equivalent")
            checked = lifecycle.classify_branch(repo, "main", "feature")
            self.assertEqual(checked["classification"], "checked-out")
            _git(repo, "checkout", "-q", "main")
            equivalent = lifecycle.classify_branch(repo, "main", "feature")
            self.assertEqual(equivalent["classification"], "superseded")
            _git(repo, "checkout", "-q", "-b", "merged", "main")
            _git(repo, "checkout", "-q", "main")
            merged = lifecycle.classify_branch(repo, "main", "merged")
            self.assertEqual(merged["classification"], "merged")
            _git(repo, "checkout", "-q", "-b", "divergent", "main")
            (repo / "file.txt").write_text("side\n", encoding="utf-8")
            _commit(repo, "side")
            _git(repo, "checkout", "-q", "main")
            (repo / "other.txt").write_text("other\n", encoding="utf-8")
            _commit(repo, "other")
            refs_before = subprocess.run(
                ["git", "-C", str(repo), "show-ref"],
                capture_output=True, text=True, check=True,
            ).stdout
            divergent = lifecycle.classify_branch(repo, "main", "divergent")
            self.assertIn(divergent["classification"], {"useful", "conflict"})
            self.assertNotEqual(divergent["classification"], "equivalent")
            unknown = lifecycle.classify_branch(repo, "main", "no-such-branch")
            self.assertEqual(unknown["classification"], "unknown")
            refs_after = subprocess.run(
                ["git", "-C", str(repo), "show-ref"],
                capture_output=True, text=True, check=True,
            ).stdout
            self.assertEqual(refs_before, refs_after)

    def test_scan_merge_and_secret_filename(self):
        with tempfile.TemporaryDirectory() as directory:
            repo = Path(directory)
            _init(repo)
            (repo / "base.txt").write_text("base")
            _commit(repo, "base")
            _git(repo, "checkout", "-q", "-b", "side")
            (repo / TOKEN).write_text("safe")
            _commit(repo, "side")
            _git(repo, "checkout", "-q", "main")
            (repo / "main.txt").write_text("main")
            _commit(repo, "main")
            _git(repo, "merge", "-q", "--no-ff", "side", "-m", "merge")
            result = lifecycle.scan_outgoing(repo, "main^", "HEAD")
            self.assertFalse(result["clear"])
            self.assertNotIn(TOKEN, json.dumps(result))
            proc = subprocess.run([sys.executable, str(SCRIPTS / "playbooks_lifecycle.py"),
                                   "scan", str(repo), "main^", "HEAD"], capture_output=True)
            self.assertNotEqual(proc.returncode, 0)

    def test_inventory_ignored_and_unsafe_moves(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            _init(root)
            (root / ".gitignore").write_text("ignored.md\n")
            (root / "ignored.md").write_text("old.md")
            (root / "old.md").write_text("text")
            result = lifecycle.relocation_inventory(root, {"old.md": "../outside"})
            self.assertIn("invalid move path", result["unresolved"])
            result = lifecycle.relocation_inventory(root, {"old.md": "new.md"})
            self.assertFalse(any(row["file"] == "ignored.md" for row in result["references"]))

    def test_scan_binary_and_invalid_revision(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            _init(root)
            (root / "a").write_text("base")
            _commit(root, "base")
            (root / "binary").write_bytes(b"\xff\0")
            _commit(root, "binary")
            result = lifecycle.scan_outgoing(root, "HEAD^", "HEAD")
            self.assertTrue(any(row.startswith("binary-or-large:") for row in result["blocked"]))
            self.assertFalse(lifecycle.scan_outgoing(root, "--all", "HEAD")["clear"])

    def test_scan_sees_intermediate_secret_and_blocks_without_a_range(self):
        with tempfile.TemporaryDirectory() as directory:
            repo = Path(directory)
            _init(repo)
            (repo / "note.txt").write_text("clean\n", encoding="utf-8")
            _commit(repo, "base")
            base = subprocess.run(
                ["git", "-C", str(repo), "rev-parse", "HEAD"],
                capture_output=True, text=True, check=True,
            ).stdout.strip()
            (repo / "note.txt").write_text(TOKEN + "\n", encoding="utf-8")
            _commit(repo, "secret lands")
            (repo / "note.txt").write_text("clean again\n", encoding="utf-8")
            (repo / "path.txt").write_text("lives at " + HOME_PATH + "\n", encoding="utf-8")
            _commit(repo, "tip cleans the token")
            tip = subprocess.run(
                ["git", "-C", str(repo), "rev-parse", "HEAD"],
                capture_output=True, text=True, check=True,
            ).stdout.strip()
            result = lifecycle.scan_outgoing(repo, base, tip)
            self.assertFalse(result["clear"])
            categories = {item["category"] for item in result["findings"]}
            self.assertIn("github_token", categories)
            self.assertIn("home-path", categories)
            blob = "\n".join(json.dumps(item) for item in result["findings"])
            self.assertNotIn(TOKEN, blob)
            self.assertNotIn(HOME_PATH, blob)
            missing = lifecycle.scan_outgoing(repo, "", tip)
            self.assertFalse(missing["clear"])
            self.assertIn("range-unresolved", missing["blocked"])

    def test_new_branch_scans_unpublished_roots_and_merge_history_for_selected_remote(self):
        with tempfile.TemporaryDirectory() as directory:
            repo = Path(directory)
            _init(repo)
            (repo / "note.txt").write_text(TOKEN + "\n", encoding="utf-8")
            _commit(repo, "secret root")
            _git(repo, "update-ref", "refs/remotes/other/main", "HEAD")
            (repo / "note.txt").write_text("clean\n", encoding="utf-8")
            _commit(repo, "clean root content")
            root_result = lifecycle.scan_new_branch(repo, "primary", "HEAD")
            self.assertFalse(root_result["clear"])
            self.assertIn("github_token", {item["category"] for item in root_result["findings"]})
            _git(repo, "update-ref", "refs/remotes/primary/main", "HEAD")
            self.assertTrue(lifecycle.scan_new_branch(repo, "primary", "HEAD")["clear"])
            _git(repo, "checkout", "-q", "-b", "side")
            (repo / "side.txt").write_text(TOKEN + "\n", encoding="utf-8")
            _commit(repo, "secret on side")
            (repo / "side.txt").write_text("clean\n", encoding="utf-8")
            _commit(repo, "clean side")
            _git(repo, "checkout", "-q", "main")
            (repo / "main.txt").write_text("clean\n", encoding="utf-8")
            _commit(repo, "main")
            _git(repo, "merge", "-q", "--no-ff", "side", "-m", "merge")
            result = lifecycle.scan_new_branch(repo, "primary", "HEAD")
            self.assertFalse(result["clear"])
            self.assertIn("github_token", {item["category"] for item in result["findings"]})
            self.assertFalse(lifecycle.scan_new_branch(repo, "primary", "--all")["clear"])
            self.assertFalse(lifecycle.scan_new_branch(repo, "", "HEAD")["clear"])

    def test_hook_scans_a_new_branch_and_refuses_an_unsafe_range(self):
        with tempfile.TemporaryDirectory() as directory:
            repo = Path(directory)
            _init(repo)
            (repo / "note.txt").write_text("clean\n", encoding="utf-8")
            _commit(repo, "base")
            root = subprocess.run(
                ["git", "-C", str(repo), "rev-parse", "HEAD"],
                capture_output=True, text=True, check=True,
            ).stdout.strip()
            areas = _load("areas")
            areas.apply(repo, areas.propose(repo))
            areas.install_hooks(repo)
            hook_dir = repo / ".aikit" / "testing"
            (repo / ".git/info/exclude").write_text("*\n!note.txt\n", encoding="utf-8")
            (hook_dir / "check-tests").write_text(
                "import sys\nfrom pathlib import Path\n"
                "Path('args').write_text(' '.join(sys.argv[1:]))\n",
                encoding="utf-8",
            )
            hook = repo / ".git/hooks/pre-push"
            zero = "0" * 40

            def run(stdin):
                return subprocess.run(
                    [sys.executable, str(hook), "origin", "synthetic"],
                    cwd=repo, input=stdin, text=True,
                    capture_output=True,
                )

            fresh = subprocess.run(
                ["git", "-C", str(repo), "checkout", "-q", "-b", "fresh"],
                capture_output=True, text=True,
            )
            self.assertEqual(fresh.returncode, 0, fresh.stderr)
            tip = subprocess.run(
                ["git", "-C", str(repo), "rev-parse", "HEAD"],
                capture_output=True, text=True, check=True,
            ).stdout.strip()
            created = run(f"refs/heads/fresh {tip} refs/heads/fresh {zero}\n")
            self.assertEqual(created.returncode, 0, created.stderr)
            (repo / "note.txt").write_text(TOKEN + "\n", encoding="utf-8")
            _commit(repo, "secret on the new branch")
            secret = subprocess.run(
                ["git", "-C", str(repo), "rev-parse", "HEAD"],
                capture_output=True, text=True, check=True,
            ).stdout.strip()
            blocked = run(f"refs/heads/fresh {secret} refs/heads/fresh {zero}\n")
            self.assertNotEqual(blocked.returncode, 0)
            self.assertIn("outgoing scan blocked or unresolved", blocked.stderr + blocked.stdout)
            self.assertNotIn(TOKEN, blocked.stderr + blocked.stdout)
            (repo / "note.txt").write_text("clean again\n", encoding="utf-8")
            _commit(repo, "remove secret")
            cleaned_tip = subprocess.run(
                ["git", "-C", str(repo), "rev-parse", "HEAD"],
                capture_output=True, text=True, check=True,
            ).stdout.strip()
            historical = run(f"refs/heads/fresh {cleaned_tip} refs/heads/fresh {zero}\n")
            self.assertNotEqual(historical.returncode, 0)
            self.assertIn("outgoing scan blocked or unresolved", historical.stderr)
            self.assertNotIn(TOKEN, historical.stderr + historical.stdout)
            deleted = run(f"(delete) {zero} refs/heads/old {root}\n")
            self.assertEqual(deleted.returncode, 0, deleted.stderr)
            unsafe = run(f"refs/heads/fresh {secret} refs/heads/fresh {root}\n"
                         f"refs/heads/other {tip} refs/heads/other {secret}\n")
            self.assertNotEqual(unsafe.returncode, 0)
            self.assertNotIn(TOKEN, unsafe.stderr + unsafe.stdout)

    def test_push_scans_a_new_branch_and_skips_deletion(self):
        flow_git = _load("flow_git")
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            bare = root / "remote.git"
            repo = root / "repo"
            subprocess.run(["git", "init", "--bare", "-q", "-b", "main", str(bare)], check=True)
            subprocess.run(["git", "clone", "-q", str(bare), str(repo)], check=True)
            _git(repo, "config", "user.email", "dev@example.com")
            _git(repo, "config", "user.name", "Dev")
            (repo / "note.txt").write_text("clean\n", encoding="utf-8")
            _commit(repo, "base")
            _git(repo, "push", "-q", "origin", "main")
            flow_record = _load("flow_record")
            flow_record.cmd_consent(type("A", (), {
                "repo": repo, "action": "grant", "add_exclude": True,
            })())
            settings = flow_record.read_settings(repo)
            _git(repo, "remote", "rename", "origin", "publication")
            settings["remote"] = "publication"
            record = {"units": []}
            _git(repo, "checkout", "-q", "-b", "fresh")
            (repo / "note.txt").write_text(TOKEN + "\n", encoding="utf-8")
            _commit(repo, "secret")
            with self.assertRaises(flow_git.FlowError) as raised:
                flow_git.push(repo, settings, record, [("fresh", None, None)])
            self.assertEqual(raised.exception.reason, "outgoing_blocked")
            self.assertNotIn(TOKEN, str(raised.exception))
            (repo / "note.txt").write_text("clean again\n", encoding="utf-8")
            _commit(repo, "clean")
            with self.assertRaises(flow_git.FlowError) as raised:
                flow_git.push(repo, settings, record, [("fresh", None, None)])
            self.assertEqual(raised.exception.reason, "outgoing_blocked")
            _git(repo, "checkout", "-q", "-b", "clean-branch", "publication/main")
            (repo / "clean.txt").write_text("safe\n", encoding="utf-8")
            _commit(repo, "clean branch")
            flow_git.push(repo, settings, record, [("clean-branch", None, None)])
            remote = subprocess.run(
                ["git", "--git-dir", str(bare), "rev-parse", "refs/heads/clean-branch"],
                capture_output=True, text=True, check=True,
            ).stdout.strip()
            local = subprocess.run(
                ["git", "-C", str(repo), "rev-parse", "HEAD"],
                capture_output=True, text=True, check=True,
            ).stdout.strip()
            self.assertEqual(remote, local)
            record = {"units": [{"branch": "clean-branch", "state": "merged"}]}
            flow_git.delete_remote(repo, settings, record, "clean-branch")
            gone = subprocess.run(
                ["git", "--git-dir", str(bare), "rev-parse", "--verify", "-q",
                 "refs/heads/clean-branch"],
                capture_output=True, text=True,
            )
            self.assertNotEqual(gone.returncode, 0)


if __name__ == "__main__":
    unittest.main()
