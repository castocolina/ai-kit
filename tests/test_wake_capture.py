"""Synthetic privacy and concurrency tests for optional wake capture."""

import importlib.util
import json
import multiprocessing
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

HOOKS = Path(__file__).resolve().parents[1] / "tools/hooks"


def _load(name):
    spec = importlib.util.spec_from_file_location(name, HOOKS / f"{name}.py")
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


shared = _load("wake_shared")
wake = _load("claude_session_wake")
start = _load("claude_session_start")
settings = _load("hook_settings")
with mock.patch.dict(sys.modules, {"wake_shared": shared, "claude_session_wake": wake}):
    capture = _load("claude_wake_capture")


def _attempt(directory, queue):
    queue.put(
        capture.capture(directory, b'{"error":"secret"}', object(), 100, gate=lambda e, n: True)
    )


class CaptureTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.directory = Path(self.tmp.name)
        modules = mock.patch.dict(
            sys.modules, {"hook_settings": settings, "claude_session_start": start}
        )
        modules.start()
        self.addCleanup(modules.stop)

    def test_isolated_symlinked_hooks_run_without_skills(self):
        root = self.directory / "hooks with 'quote"
        root.mkdir()
        for name in ("claude_wake_capture.py", "claude_session_wake.py", "wake_shared.py",
                     "claude_session_start.py", "hook_settings.py"):
            shutil.copyfile(HOOKS / name, root / name)
        link = self.directory / "linked capture.py"
        link.symlink_to(root / "claude_wake_capture.py")
        env = {"HOME": str(self.directory), "XDG_STATE_HOME": str(self.directory / "state")}
        for command in ("location", "enable", "revoke"):
            result = subprocess.run([sys.executable, "-S", str(link), command], env=env,
                                    capture_output=True, text=True, timeout=10, check=False)
            self.assertEqual(0, result.returncode, result.stderr)
            if command == "location":
                self.assertEqual(str(capture.capture_location(env)), result.stdout.strip())
        self.assertFalse((capture.capture_location(env) / "capture.enabled").exists())

    def test_consent_creates_private_location_and_revoke(self):
        env = {"XDG_STATE_HOME": str(self.directory / "state")}
        path = capture.capture_location(env)
        self.assertFalse(path.exists())
        self.assertTrue(capture.enable_location(path))
        self.assertEqual(path.stat().st_mode & 0o777, 0o700)
        self.assertTrue(capture.revoke(path))
        self.assertFalse((path / "capture.enabled").exists())

    def test_consent_refuses_symlink_in_parent(self):
        target = self.directory / "target"
        target.mkdir()
        (self.directory / "link").symlink_to(target, target_is_directory=True)
        self.assertFalse(capture.enable_location(self.directory / "link" / "capture"))
        self.assertEqual(list(target.iterdir()), [])

    def test_control_commands_and_unknown_production_evidence(self):
        from unittest import mock

        env = {"XDG_STATE_HOME": str(self.directory / "state")}
        seams = SimpleNamespace(env=env, now=lambda: 100, quota_evidence=shared.quota_evidence)
        with mock.patch.object(capture, "default_seams", return_value=seams):
            self.assertEqual(capture.main(["enable"]), 0)
            self.assertEqual(capture.main([]), 0)
            self.assertFalse((capture.capture_location(env) / "capture.json").exists())
            self.assertEqual(capture.main(["revoke"]), 0)
            self.assertFalse((capture.capture_location(env) / "capture.enabled").exists())

    def test_capture_switch_requires_separate_personal_opt_in_and_project_can_disable(self):
        from unittest import mock

        env = {"HOME": str(self.directory)}
        config = self.directory / ".config/ai-kit/config.toml"
        config.parent.mkdir(parents=True)
        project = self.directory / "project"
        (project / ".aikit").mkdir(parents=True)
        payload = json.dumps({"cwd": str(project)}).encode()
        with mock.patch.dict("os.environ", env, clear=True):
            self.assertFalse(capture._wake.enabled(payload, "wake-capture"))
            (project / ".aikit/config.toml").write_text(
                "[hooks.enabled]\nwake-capture = true\n"
            )
            self.assertFalse(capture._wake.enabled(payload, "wake-capture"))
            config.write_text("[hooks.enabled]\nsession-wake = true\n")
            self.assertFalse(capture._wake.enabled(payload, "wake-capture"))
            config.write_text("[hooks.enabled]\nwake-capture = true\n")
            self.assertTrue(capture._wake.enabled(payload, "wake-capture"))
            (project / ".aikit/config.toml").write_text(
                "[hooks.enabled]\nwake-capture = false\n"
            )
            self.assertFalse(capture._wake.enabled(payload, "wake-capture"))

    def test_hook_requires_switch_and_one_shot_consent(self):
        from unittest import mock

        env = {"HOME": str(self.directory), "XDG_STATE_HOME": str(self.directory / "state")}
        config = self.directory / ".config/ai-kit/config.toml"
        config.parent.mkdir(parents=True)
        raw = b'{"hook_event_name":"StopFailure","error":"rate_limit"}'
        evidence = {"verified": True, "account_type": "personal", "window_type": "personal",
                    "source": "synthetic", "account_id": "a", "window_id": "w",
                    "window_account_id": "a", "observed_at": 90, "expires_at": 110}
        seams = SimpleNamespace(env=env, now=lambda: 100, quota_evidence=lambda: evidence)
        path = capture.capture_location(env)
        with (mock.patch.dict("os.environ", env, clear=True),
              mock.patch.object(capture, "default_seams", return_value=seams),
              mock.patch("claude_session_start.read_stdin", return_value=raw)):
            self.assertTrue(capture.enable_location(path))
            self.assertEqual(capture.main([]), 0)
            self.assertFalse((path / "capture.json").exists())
            self.assertTrue(capture.revoke(path))
            config.write_text("[hooks.enabled]\nwake-capture = true\n")
            self.assertEqual(capture.main([]), 0)
            self.assertFalse((path / "capture.json").exists())
            self.assertTrue(capture.enable_location(path))
            self.assertEqual(capture.main([]), 0)
            self.assertTrue((path / "capture.json").exists())

    def test_registry_event_requires_exact_type_and_trusted_evidence(self):
        self.assertTrue(capture.enable(self.directory))
        valid = b'{"hook_event_name":"StopFailure","error":"rate_limit"}'
        evidence = {"verified": True, "account_type": "personal", "window_type": "personal",
                    "source": "synthetic", "account_id": "a", "window_id": "w",
                    "window_account_id": "a", "observed_at": 90, "expires_at": 110}
        for raw in (b'{"error":"rate_limit"}',
                    b'{"hook_event_name":"StopFailure","error":"other"}'):
            self.assertFalse(capture.handle_event(self.directory, raw, evidence, 100))
        self.assertFalse(capture.handle_event(self.directory, valid, None, 100))
        self.assertTrue(capture.handle_event(self.directory, valid, evidence, 100))

    def test_default_off_and_ineligible_write_nothing(self):
        event = b'{"error":"secret"}'
        self.assertFalse(
            capture.capture(self.directory, event, object(), 100, gate=lambda e, n: True)
        )
        self.assertEqual(list(self.directory.iterdir()), [])
        self.assertTrue(capture.enable(self.directory))
        self.assertFalse(
            capture.capture(self.directory, event, object(), 100, gate=lambda e, n: False)
        )
        self.assertFalse((self.directory / "capture.json").exists())

    def test_one_private_record_has_no_raw_values(self):
        self.assertTrue(capture.enable(self.directory))
        payload = json.dumps(
            {
                "error": "secret-token",
                "error_details": {"password": "secret"},
                "session_id": "private-id",
                "unknown": "private-text",
            }
        ).encode()
        evidence = object()
        self.assertTrue(
            capture.capture(
                self.directory, payload, evidence, 123, gate=lambda e, n: e is evidence and n == 123
            )
        )
        record = self.directory / "capture.json"
        self.assertEqual(
            json.loads(record.read_text()), {"error_present": True, "error_details_present": True}
        )
        self.assertEqual(record.stat().st_mode & 0o777, 0o600)
        self.assertFalse((self.directory / "capture.enabled").exists())
        self.assertFalse(
            capture.capture(self.directory, payload, evidence, 123, gate=lambda e, n: True)
        )
        for path in self.directory.iterdir():
            self.assertNotIn(b"secret", path.read_bytes())
            self.assertNotIn(b"private", path.read_bytes())

    def test_malformed_unknown_and_revoked(self):
        self.assertTrue(capture.enable(self.directory))
        for raw in (b"{", b"[]", b'{"unknown":"secret"}', b"x" * 65537):
            self.assertFalse(
                capture.capture(self.directory, raw, None, 100, gate=lambda e, n: True)
            )
        self.assertTrue(capture.revoke(self.directory))
        self.assertFalse(
            capture.capture(self.directory, b'{"error":"x"}', None, 100, gate=lambda e, n: True)
        )
        self.assertFalse((self.directory / "capture.json").exists())

    def test_real_policy_uses_separate_fresh_evidence(self):
        self.assertTrue(capture.enable(self.directory))
        event = b'{"error":"secret", "verified":true, "account_type":"personal"}'
        self.assertFalse(capture.capture(self.directory, event, None, 100))
        evidence = {
            "verified": True,
            "account_type": "personal",
            "window_type": "personal",
            "source": "synthetic",
            "account_id": "private-account",
            "window_id": "private-window",
            "window_account_id": "private-account",
            "observed_at": 90,
            "expires_at": 110,
        }
        self.assertFalse(capture.capture(self.directory, event, evidence, 111))
        self.assertTrue(capture.capture(self.directory, event, evidence, 100))
        self.assertNotIn(b"private", (self.directory / "capture.json").read_bytes())

    def test_symlink_directory_is_rejected(self):
        link = self.directory / "link"
        real = self.directory / "real"
        real.mkdir(mode=0o700)
        link.symlink_to(real, target_is_directory=True)
        self.assertFalse(capture.enable(link))
        self.assertEqual(list(real.iterdir()), [])

    def test_parallel_events_commit_once(self):
        self.assertTrue(capture.enable(self.directory))
        queue = multiprocessing.Queue()
        workers = [
            multiprocessing.Process(target=_attempt, args=(self.directory, queue)) for _ in range(8)
        ]
        for worker in workers:
            worker.start()
        for worker in workers:
            worker.join(10)
            self.assertEqual(worker.exitcode, 0)
        self.assertEqual(sum(queue.get(timeout=2) for _ in workers), 1)

    def test_symlinks_and_gate_failure_are_silent(self):
        self.assertTrue(capture.enable(self.directory))
        (self.directory / "capture.json").symlink_to(self.directory / "target")
        self.assertFalse(
            capture.capture(
                self.directory, b'{"error":"secret"}', None, 100, gate=lambda e, n: True
            )
        )
        self.assertFalse((self.directory / "target").exists())

        def broken(_e, _n):
            raise ValueError("secret")

        self.assertFalse(
            capture.capture(self.directory, b'{"error":"secret"}', None, 100, gate=broken)
        )


if __name__ == "__main__":
    unittest.main()
