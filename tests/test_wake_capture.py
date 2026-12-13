"""Synthetic privacy and concurrency tests for optional wake capture."""

import importlib.util
import json
import multiprocessing
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
import uuid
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
with mock.patch.dict(sys.modules, {"wake_shared": shared}):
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
        for name in (
            "claude_wake_capture.py",
            "claude_session_wake.py",
            "wake_shared.py",
            "claude_session_start.py",
            "hook_settings.py",
        ):
            shutil.copyfile(HOOKS / name, root / name)
        link = self.directory / "linked capture.py"
        link.symlink_to(root / "claude_wake_capture.py")
        env = {"HOME": str(self.directory), "XDG_STATE_HOME": str(self.directory / "state")}
        for command in ("location", "enable", "revoke"):
            result = subprocess.run(
                [sys.executable, "-S", str(link), command],
                env=env,
                capture_output=True,
                text=True,
                timeout=10,
                check=False,
            )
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
            (project / ".aikit/config.toml").write_text("[hooks.enabled]\nwake-capture = true\n")
            self.assertFalse(capture._wake.enabled(payload, "wake-capture"))
            config.write_text("[hooks.enabled]\nsession-wake = true\n")
            self.assertFalse(capture._wake.enabled(payload, "wake-capture"))
            config.write_text("[hooks.enabled]\nwake-capture = true\n")
            self.assertTrue(capture._wake.enabled(payload, "wake-capture"))
            (project / ".aikit/config.toml").write_text("[hooks.enabled]\nwake-capture = false\n")
            self.assertFalse(capture._wake.enabled(payload, "wake-capture"))

    def test_hook_requires_switch_and_one_shot_consent(self):
        from unittest import mock

        env = {
            "HOME": str(self.directory),
            "XDG_STATE_HOME": str(self.directory / "state"),
            "CLAUDE_CODE_SESSION_ID": "s",
        }
        config = self.directory / ".config/ai-kit/config.toml"
        config.parent.mkdir(parents=True)
        raw = (
            b'{"hook_event_name":"StopFailure","error":"rate_limit","session_id":"s",'
            b'"last_assistant_message":"You\'ve hit your 5-hour limit '
            b'\\u00b7 resets 12:01am (UTC)"}'
        )
        evidence = {
            "session_id": "s",
            "reset_at": 105,
            "verified": True,
            "account_type": "personal",
            "window_type": "personal",
            "source": "synthetic",
            "account_id": "a",
            "window_id": "w",
            "window_account_id": "a",
            "observed_at": 90,
            "expires_at": 110,
        }
        seams = SimpleNamespace(env=env, now=lambda: 100, quota_evidence=lambda: evidence)
        path = capture.capture_location(env)
        with (
            mock.patch.dict("os.environ", env, clear=True),
            mock.patch.object(capture, "default_seams", return_value=seams),
            mock.patch("claude_session_start.read_stdin", return_value=raw),
        ):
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

    def test_matching_observed_five_hour_message(self):
        from datetime import UTC, datetime

        reset = int(datetime(2026, 1, 1, 15, 45, tzinfo=UTC).timestamp())
        evidence = {"session_id": "s", "reset_at": reset}
        event = {
            "hook_event_name": "StopFailure",
            "error": "rate_limit",
            "session_id": "s",
            "last_assistant_message": "You've hit your 5-hour limit · resets 3:45pm (UTC)",
        }
        self.assertTrue(shared.matches_event(event, evidence))
        for message in (
            "You've hit your session limit · resets 3:45pm (UTC)",
            "You've hit your 5-hour limit · resets 3:46pm (UTC)",
        ):
            self.assertFalse(
                shared.matches_event({**event, "last_assistant_message": message}, evidence)
            )

    def test_registry_event_requires_exact_type_and_trusted_evidence(self):
        self.assertTrue(capture.enable(self.directory))
        valid = (
            b'{"hook_event_name":"StopFailure","error":"rate_limit","session_id":"s",'
            b'"last_assistant_message":"You\'ve hit your 5-hour limit '
            b'\\u00b7 resets 12:01am (UTC)"}'
        )
        evidence = {
            "session_id": "s",
            "reset_at": 105,
            "verified": True,
            "account_type": "personal",
            "window_type": "personal",
            "source": "synthetic",
            "account_id": "a",
            "window_id": "w",
            "window_account_id": "a",
            "observed_at": 90,
            "expires_at": 110,
        }
        for raw in (
            b'{"error":"rate_limit"}',
            b'{"hook_event_name":"StopFailure","error":"other"}',
        ):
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


ROOT = Path(__file__).resolve().parents[1]
HOOK = ROOT / "tools/hooks/claude_wake_capture.py"
ORG = "12345678-1234-4234-8234-123456789abc"


class EnrollmentTests(unittest.TestCase):
    def test_enroll_and_revoke_with_first_party_auth(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            claude = root / "claude"
            claude.write_text("#!/bin/sh\nprintf '%s\\n' \"$AUTH_RESPONSE\"\n")
            claude.chmod(0o700)
            env = {
                "HOME": tmp,
                "PATH": tmp,
                "AUTH_RESPONSE": json.dumps(
                    {
                        "loggedIn": True,
                        "subscriptionType": "pro",
                        "authMethod": "claude.ai",
                        "apiProvider": "firstParty",
                        "orgId": ORG,
                    }
                ),
            }
            now = int(time.time())
            args = [
                sys.executable,
                str(HOOK),
                "enroll",
                "--session-id",
                "session1",
                "--org-id",
                ORG,
                "--plan",
                "Pro",
                "--observed-at",
                str(now),
                "--reset-at",
                str(now + 3600),
            ]
            result = subprocess.run(args, env=env, capture_output=True, timeout=10, check=False)
            self.assertEqual(result.returncode, 0, result.stderr)
            record = root / ".local/state/ai-kit/session-wake/evidence/session1.json"
            self.assertTrue(record.is_file())
            self.assertEqual(record.stat().st_mode & 0o777, 0o600)
            self.assertNotIn(ORG, record.read_text())
            config = root / ".config/ai-kit/config.toml"
            config.parent.mkdir(parents=True)
            config.write_text("[hooks.enabled]\nwake-capture = true\n")
            env["CLAUDE_CODE_SESSION_ID"] = "session1"
            reset = now + 3600
            from datetime import UTC, datetime

            dt = datetime.fromtimestamp(reset, UTC)
            clock = f"{dt.hour % 12 or 12}:{dt.minute:02d}{'am' if dt.hour < 12 else 'pm'}"
            event = {
                "hook_event_name": "StopFailure",
                "error": "rate_limit",
                "session_id": "session1",
                "cwd": tmp,
                "last_assistant_message": f"You've hit your 5-hour limit · resets {clock} (UTC)",
            }
            subprocess.run([sys.executable, str(HOOK), "enable"], env=env, check=True)
            result = subprocess.run(
                [sys.executable, str(HOOK)],
                env=env,
                input=json.dumps(event).encode(),
                capture_output=True,
                timeout=10,
                check=False,
            )
            self.assertEqual(result.returncode, 0)
            self.assertTrue(
                (root / ".local/state/ai-kit/session-wake/capture/capture.json").exists()
            )
            sys.path.insert(0, str(ROOT / "tools/hooks"))
            try:
                import wake_shared

                self.assertIsNotNone(
                    wake_shared.quota_evidence(
                        "claude",
                        "session1",
                        {
                            **env,
                            "OPENAI_BASE_URL": "https://example.com",
                            "CLAUDE_CODE_USE_POWERSHELL_TOOL": "1",
                        },
                        now,
                    )
                )
                self.assertIsNone(wake_shared.quota_evidence("claude", "other", env, now))
                self.assertIsNone(wake_shared.quota_evidence("opencode", "session1", env, now))
                self.assertIsNone(wake_shared.quota_evidence("claude", "session1", env, now + 301))
                for override in (
                    "ANTHROPIC_API_KEY",
                    "CLAUDE_CODE_OAUTH_TOKEN",
                    "ANTHROPIC_BASE_URL",
                ):
                    self.assertIsNone(
                        wake_shared.quota_evidence(
                            "claude", "session1", {**env, override: "present"}, now
                        )
                    )
                wrong = {
                    **env,
                    "AUTH_RESPONSE": json.dumps(
                        {
                            "authMethod": "claude.ai",
                            "apiProvider": "firstParty",
                            "orgId": "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa",
                        }
                    ),
                }
                self.assertIsNone(wake_shared.quota_evidence("claude", "session1", wrong, now))
                auth = json.loads(env["AUTH_RESPONSE"])
                for change in (
                    {"loggedIn": False},
                    {"subscriptionType": "enterprise"},
                    {"apiKeySource": "env"},
                    {"organizationSignInOrgId": ORG},
                    {"storedLoginOrganizationUuid": str(uuid.uuid4())},
                    {"loginExpiresAt": "2000-01-01T00:00:00Z"},
                ):
                    bad = {**env, "AUTH_RESPONSE": json.dumps({**auth, **change})}
                    self.assertIsNone(wake_shared.quota_evidence("claude", "session1", bad, now))
                self.assertTrue(
                    wake_shared.enroll(
                        env, "near", ORG, {"plan": "Pro", "observed": now, "reset": now + 2}, now
                    )
                )
                self.assertIsNotNone(wake_shared.quota_evidence("claude", "near", env, now + 13))
                self.assertIsNone(wake_shared.quota_evidence("claude", "near", env, now + 63))
            finally:
                sys.path.pop(0)
            result = subprocess.run(
                [sys.executable, str(HOOK), "revoke-evidence", "--session-id", "session1"],
                env=env,
                capture_output=True,
                timeout=10,
                check=False,
            )
            self.assertEqual(result.returncode, 0)
            self.assertFalse(record.exists())


if __name__ == "__main__":
    unittest.main()
