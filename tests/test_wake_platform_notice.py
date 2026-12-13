"""Synthetic tests for the standalone wake notice and platform adapter."""

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills" / "ai-kit-session-wake"))

from ai_kit_session_wake import arm as arm_mod
from ai_kit_session_wake import fire as fire_mod
from ai_kit_session_wake import platform_notice as notice
from ai_kit_session_wake.state import Seams


class NoticeTests(unittest.TestCase):
    def test_checked_store_outcomes_are_distinct(self):
        cases = (
            (notice.StoreCheck.FOUND, "session found"),
            (notice.StoreCheck.SESSION_MISSING, "session not found"),
            (notice.StoreCheck.STORE_MISSING, "session store not found at <redacted path>"),
            (notice.StoreCheck.UNAVAILABLE, "session check unavailable"),
        )
        for status, expected in cases:
            with self.subTest(status=status):
                body = notice.build_notice(
                    "linux",
                    "systemd",
                    "claude",
                    "abcdef012345",
                    "cap",
                    lambda status=status: status,
                )
                self.assertIn(expected, body)
                self.assertIn("claude", body)
                self.assertIn("abcdef01", body)
                self.assertIn("wake attempt limit reached", body)
                self.assertIn(
                    "journalctl --user -u ai-kit-session-wake-claude-abcdef012345.service", body
                )

    def test_probe_failure_and_untrusted_values_never_escape(self):
        def bad_probe():
            raise PermissionError("/private/token=secret\x1b")

        body = notice.build_notice(
            "linux", "systemd", "claude", "abcdef012345", "token=secret\n/path", bad_probe
        )
        self.assertIn("session check unavailable", body)
        self.assertIn("reason unavailable", body)
        for forbidden in ("/private", "token=secret", "\x1b", "\n/path"):
            self.assertNotIn(forbidden, body)
        with self.assertRaises(ValueError):
            notice.build_notice("linux", "systemd", "claude", "bad;secret", "cap", bad_probe)
        with self.assertRaises(ValueError):
            notice.build_notice("linux", "systemd", "evil", "abc", "cap", bad_probe)

    def test_non_systemd_never_offers_journal_command(self):
        for platform, backend in (("linux", "other"), ("darwin", "systemd")):
            body = notice.build_notice(
                platform,
                backend,
                "pi",
                "safe-id",
                "session_missing",
                lambda: notice.StoreCheck.SESSION_MISSING,
            )
            self.assertIn("log route unavailable", body)
            self.assertNotIn("journalctl", body)

    def test_notifier_is_bounded_and_delivery_unconfirmed(self):
        calls = []

        def run(argv, **kwargs):
            calls.append((argv, kwargs))
            return subprocess.CompletedProcess(argv, 0)

        result = notice.send_notice(
            "linux",
            "body",
            {"PATH": "fake", "DBUS_SESSION_BUS_ADDRESS": "fake"},
            which=lambda *a, **k: "notify-send",
            run=run,
        )
        self.assertIn("requested", result)
        self.assertIn("unconfirmed", result)
        self.assertEqual(
            calls[0][0],
            ["notify-send", "--expire-time=30000", "ai-kit session wake gave up", "body"],
        )
        self.assertEqual(calls[0][1]["timeout"], 5)
        self.assertFalse(calls[0][1]["check"])

    def test_notifier_failures_are_nonfatal_and_do_not_leak(self):
        env = {"PATH": "fake", "DBUS_SESSION_BUS_ADDRESS": "fake"}

        def fail(*_args, **_kwargs):
            raise OSError("/private/secret")

        def timeout(*_args, **_kwargs):
            raise subprocess.TimeoutExpired("secret", 5)

        cases = (
            (lambda *a, **k: None, lambda *a, **k: None, env),
            (lambda *a, **k: "fake", lambda *a, **k: None, {"PATH": "fake"}),
            (lambda *a, **k: "fake", fail, env),
            (lambda *a, **k: "fake", timeout, env),
            (
                lambda *a, **k: "fake",
                lambda *a, **k: subprocess.CompletedProcess([], 1, "secret", "secret"),
                env,
            ),
        )
        for which, run, environment in cases:
            with self.subTest(run=run, environment=environment):
                result = notice.send_notice("linux", "body", environment, which=which, run=run)
                self.assertIn("not delivered", result)
                self.assertNotIn("secret", result)
        self.assertIn(
            "unsupported", notice.send_notice("darwin", "body", env, which=fail, run=fail)
        )

    def test_darwin_refuses_before_effects_for_any_cause(self):
        effects = []
        for cause in ("quota", "generic", "network"):
            refusal = notice.platform_refusal("darwin")
            if refusal is None:
                effects.append(cause)
            else:
                self.assertIn("unsupported", refusal)
        self.assertEqual(effects, [])
        self.assertIsNone(notice.platform_refusal("linux"))


class IntegratedNoticeTests(unittest.TestCase):
    def test_darwin_arm_refuses_before_state_or_scheduler(self):
        effects = []
        root = tempfile.mkdtemp(prefix="wake-darwin-")
        self.addCleanup(lambda: os.path.isdir(root) and __import__("shutil").rmtree(root))
        env = {"HOME": root, "PATH": root}
        seams = Seams(env=env)

        def sentinel(*_args, **_kwargs):
            effects.append("called")

        with (
            mock.patch.object(arm_mod, "session_paths", side_effect=sentinel),
            mock.patch.object(arm_mod, "read_state", side_effect=sentinel),
            mock.patch.object(arm_mod, "systemd_available", side_effect=sentinel),
            mock.patch.object(arm_mod.sys, "platform", "darwin"),
        ):
            code = arm_mod.arm(arm_mod.ArmOptions(None, None, None, None, ()), seams, "shim")
        self.assertEqual(2, code)
        self.assertEqual([], effects)

    def test_store_check_distinguishes_store_and_session(self):
        with tempfile.TemporaryDirectory() as root:
            seams = Seams(env={"HOME": root, "PATH": "fake"})
            store = Path(root) / ".claude"
            with mock.patch.object(fire_mod, "session_exists") as probe:
                self.assertIs(
                    fire_mod.checked_store("claude", "abc", root, seams),
                    notice.StoreCheck.STORE_MISSING,
                )
                probe.assert_not_called()
                store.mkdir()
                for status, expected in (
                    ("exists", notice.StoreCheck.FOUND),
                    ("missing", notice.StoreCheck.SESSION_MISSING),
                    ("unknown", notice.StoreCheck.UNAVAILABLE),
                ):
                    probe.return_value = (status, "/private/details")
                    self.assertIs(fire_mod.checked_store("claude", "abc", root, seams), expected)
                with mock.patch.object(fire_mod.os, "stat", side_effect=PermissionError):
                    self.assertIs(
                        fire_mod.checked_store("claude", "abc", root, seams),
                        notice.StoreCheck.UNAVAILABLE,
                    )
                store.rmdir()
                store.touch()
                self.assertIs(
                    fire_mod.checked_store("claude", "abc", root, seams),
                    notice.StoreCheck.UNAVAILABLE,
                )
                probe.return_value = ("exists", "private")
                self.assertIs(
                    fire_mod.checked_store("opencode", "abc", root, seams), notice.StoreCheck.FOUND
                )

    def test_give_up_checks_notifier_before_composing_and_still_cleans_up(self):
        def callbacks(events, executable, bus, original_build):
            def which(*_args, **_kwargs):
                events.append("executable")
                return executable

            def exists(_path):
                events.append("bus")
                return bus

            def build(*args, **kwargs):
                events.append("compose")
                return original_build(*args, **kwargs)

            return which, exists, build

        for executable, bus in ((None, False), ("notify-send", False), ("notify-send", True)):
            with (
                self.subTest(executable=executable, bus=bus),
                tempfile.TemporaryDirectory() as root,
            ):
                events = []
                seams = Seams(env={"HOME": root, "PATH": "fake", "XDG_RUNTIME_DIR": root})
                which, exists, build = callbacks(events, executable, bus, fire_mod.build_notice)

                with (
                    mock.patch.object(fire_mod, "read_state", return_value=(None, "missing")),
                    mock.patch.object(fire_mod, "disarm_by_name", return_value=0) as disarm,
                    mock.patch.object(
                        fire_mod, "checked_store", return_value=notice.StoreCheck.FOUND
                    ),
                    mock.patch.object(fire_mod.shutil, "which", side_effect=which),
                    mock.patch.object(notice.os.path, "exists", side_effect=exists),
                    mock.patch.object(fire_mod, "build_notice", side_effect=build),
                    mock.patch.object(
                        fire_mod.subprocess, "run", return_value=subprocess.CompletedProcess([], 0)
                    ),
                    mock.patch.object(fire_mod.sys, "platform", "linux"),
                ):
                    fire_mod.give_up("claude", "abcdef012345", "cap 24", seams)
                expected = ["executable"] + (["bus"] if executable else []) + ["compose"]
                self.assertEqual(expected, events)
                disarm.assert_called_once()

    def test_give_up_notice_redacts_paths_and_keeps_cleanup(self):
        root = tempfile.mkdtemp(prefix="wake-notice-")
        self.addCleanup(lambda: __import__("shutil").rmtree(root, ignore_errors=True))
        calls = []
        (Path(root) / ".claude").mkdir()

        def run(argv, **_kwargs):
            calls.append(argv)
            return subprocess.CompletedProcess(argv, 0)

        seams = Seams(
            env={"HOME": root, "PATH": "fake", "DBUS_SESSION_BUS_ADDRESS": "unix:path=/secret/bus"}
        )
        with (
            mock.patch.object(fire_mod, "read_state", return_value=(None, "missing")),
            mock.patch.object(fire_mod, "disarm_by_name", return_value=0) as disarm,
            mock.patch.object(
                fire_mod, "session_exists", return_value=("missing", "searched /secret/store")
            ),
            mock.patch.object(fire_mod.shutil, "which", return_value="notify-send"),
            mock.patch.object(fire_mod.subprocess, "run", side_effect=run),
            mock.patch.object(fire_mod.sys, "platform", "linux"),
        ):
            fire_mod.give_up("claude", "abcdef012345", "cap 24 reached; last wake: secret", seams)
        disarm.assert_called_once()
        joined = " ".join(calls[0])
        self.assertIn("session not found", joined)
        self.assertIn("journalctl", joined)
        self.assertNotIn("/secret", joined)
        self.assertNotIn(root, joined)


if __name__ == "__main__":
    unittest.main()
