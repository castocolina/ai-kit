"""Reconnect edge detector tests using only synthetic local state."""

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills" / "ai-kit-session-wake"))

from ai_kit_session_wake import network_recovery as recovery


class RecoveryTests(unittest.TestCase):
    def test_off_by_default_and_revocation_discards_previous_edge(self):
        watcher = recovery.Reconnect()
        self.assertFalse(watcher.observe("disconnected"))
        self.assertFalse(watcher.observe("connected"))
        watcher.set_enabled(True)
        self.assertFalse(watcher.observe("disconnected"))
        watcher.set_enabled(False)
        watcher.set_enabled(True)
        self.assertFalse(watcher.observe("connected"))

    def test_only_disconnected_to_connected_once(self):
        watcher = recovery.Reconnect(enabled=True)
        self.assertFalse(watcher.observe("disconnected"))
        self.assertFalse(watcher.observe("disconnected"))
        self.assertTrue(watcher.observe("connected"))
        self.assertFalse(watcher.observe("connected"))
        self.assertFalse(watcher.observe("disconnected"))
        self.assertTrue(watcher.observe("connected"))

    def test_unknown_state_and_restart_cannot_infer_an_edge(self):
        watcher = recovery.Reconnect(enabled=True)
        watcher.observe("disconnected")
        self.assertFalse(watcher.observe(None))
        self.assertFalse(watcher.observe("connected"))
        self.assertFalse(recovery.Reconnect(enabled=True).observe("connected"))

    def test_vpn_identity_is_never_inferred_from_other_connections(self):
        watcher = recovery.Reconnect(enabled=True, identity="vpn-1")
        watcher.observe("disconnected", identity="vpn-1")
        self.assertFalse(watcher.observe("connected", identity="wifi"))
        self.assertTrue(watcher.observe("connected", identity="vpn-1"))

    def test_real_source_is_explicitly_unsupported(self):
        self.assertEqual(recovery.local_source_status(), "unsupported")

    def test_disabled_adapter_reads_nothing_and_stays_generic_unsupported(self):
        # Break: a default call opens sysfs, or a disabled watcher still reads.
        root = _Sysfs()
        self.assertEqual(recovery.local_source_status(root=root), "unsupported")
        self.assertFalse(recovery.Reconnect().poll(root=root))
        self.assertFalse(recovery.Reconnect(interface="tun0").poll(root=root))
        self.assertEqual(root.reads, [])

    def test_opt_in_reads_only_named_interface_up_and_down(self):
        # Break: up/down is ignored, or the reader opens anything but that operstate.
        root = _Sysfs({"class/net/tun0/operstate": "down\n"})
        watcher = recovery.Reconnect(enabled=True, interface="tun0")
        self.assertEqual(recovery.local_source_status(interface="tun0", root=root), "down")
        self.assertFalse(watcher.poll(root=root))
        root.files["class/net/tun0/operstate"] = "up\n"
        self.assertTrue(watcher.poll(root=root))
        self.assertFalse(watcher.poll(root=root))
        self.assertEqual(root.reads, ["class/net/tun0/operstate"] * 4)

    def test_unknown_and_missing_operstate_never_become_a_link_edge(self):
        # Break: unknown, lowerlayerdown, empty, or a missing file counts as down or up.
        root = _Sysfs({"class/net/wg0/operstate": "unknown\n"})
        watcher = recovery.Reconnect(enabled=True, interface="wg0")
        self.assertEqual(recovery.local_source_status(interface="wg0", root=root), "unsupported")
        self.assertFalse(watcher.poll(root=root))
        root.files["class/net/wg0/operstate"] = "down\n"
        self.assertFalse(watcher.poll(root=root))
        root.files["class/net/wg0/operstate"] = "lowerlayerdown\n"
        self.assertEqual(recovery.local_source_status(interface="wg0", root=root), "unsupported")
        self.assertFalse(watcher.poll(root=root))
        del root.files["class/net/wg0/operstate"]
        self.assertEqual(recovery.local_source_status(interface="wg0", root=root), "unsupported")
        root.files["class/net/wg0/operstate"] = "up\n"
        self.assertFalse(watcher.poll(root=root))

    def test_interface_name_rejects_path_tricks_without_reading(self):
        # Break: a separator, dot segment, or absolute name escapes the injected root.
        root = _Sysfs({"class/net/eth0/operstate": "down\n"})
        for name in ("../etc/passwd", "eth0/operstate", "/eth0", "eth0\\x", ".", "..", ""):
            self.assertEqual(
                recovery.local_source_status(interface=name, root=root), "unsupported"
            )
            self.assertFalse(recovery.Reconnect(enabled=True, interface=name).poll(root=root))
        self.assertEqual(root.reads, [])

    def test_non_linux_root_stays_unsupported_without_a_read(self):
        # Break: another platform's tree is parsed, or a read is attempted anyway.
        root = _Sysfs({"class/net/en0/operstate": "up\n"}, platform="darwin")
        self.assertEqual(recovery.local_source_status(interface="en0", root=root), "unsupported")
        self.assertFalse(recovery.Reconnect(enabled=True, interface="en0").poll(root=root))
        self.assertEqual(root.reads, [])

    @unittest.skipUnless(sys.platform == "linux", "operstate path is a Linux sysfs shape")
    def test_injected_directory_reads_operstate_and_cleans_up(self):
        # Break: the path adapter joins the wrong file, or leaves its scratch tree behind.
        with tempfile.TemporaryDirectory(prefix="wake-operstate-") as tmp:
            iface = Path(tmp) / "class" / "net" / "tun0"
            iface.mkdir(parents=True)
            (iface / "operstate").write_text("down\n", encoding="utf-8")
            watcher = recovery.Reconnect(enabled=True, interface="tun0")
            self.assertFalse(watcher.poll(root=tmp))
            (iface / "operstate").write_text("up\n", encoding="utf-8")
            self.assertTrue(watcher.poll(root=tmp))


class WatchTests(unittest.TestCase):
    def test_edges_are_deduplicated_and_unknown_resets(self):
        root = _Sysfs({"class/net/tun0/operstate": "up"})
        states = iter(["down", "up", "up", "down", "unknown", "up", "down", "up"])
        calls = []
        running = [True]

        def sleep(seconds):
            self.assertEqual(seconds, 5)
            state = next(states, None)
            if state is None:
                running[0] = False
            else:
                root.files["class/net/tun0/operstate"] = state

        self.assertEqual(recovery.watch("tun0", active=lambda: running[0],
                                        request_wake=lambda: calls.append("wake"),
                                        root=root, sleep=sleep), "stopped")
        self.assertEqual(calls, ["wake", "wake"])
        self.assertTrue(all(path == "class/net/tun0/operstate" for path in root.reads))

    def test_initial_unsupported_and_cancelled_do_not_request(self):
        for files in ({}, {"class/net/tun0/operstate": "unknown"}):
            root = _Sysfs(files)
            self.assertEqual(recovery.watch("tun0", active=lambda: True,
                                            request_wake=self.fail, root=root,
                                            sleep=self.fail), "unsupported")
        root = _Sysfs()
        self.assertEqual(recovery.watch("tun0", active=lambda: False,
                                        request_wake=self.fail, root=root,
                                        sleep=self.fail), "stopped")
        self.assertEqual(root.reads, [])

    def test_rechecks_current_link_and_consent_before_request(self):
        for revoke in (False, True):
            self._check_recheck(revoke)

    def _check_recheck(self, revoke):
        root = _Sysfs({"class/net/tun0/operstate": "down"})
        running = [True]

        def sleep(_seconds):
            root.files["class/net/tun0/operstate"] = "up"

        def active():
            if root.reads.count("class/net/tun0/operstate") >= 2:
                if revoke:
                    running[0] = False
                else:
                    root.files["class/net/tun0/operstate"] = "down"
            return running[0]

        def stop(_seconds):
            running[0] = False

        sleeps = iter((sleep, stop))
        self.assertEqual(recovery.watch("tun0", active=active, request_wake=self.fail,
                                        root=root, sleep=lambda seconds: next(sleeps)(seconds)),
                         "stopped")


class _Sysfs:
    """In-memory sysfs root. Records operstate reads and never touches the host."""

    def __init__(self, files=None, platform="linux"):
        self.files = dict(files or {})
        self.platform = platform
        self.reads = []
        self._rel = ""

    def __truediv__(self, part):
        child = _Sysfs(self.files, self.platform)
        child.reads = self.reads
        child._rel = f"{self._rel}/{part}" if self._rel else str(part)
        return child

    def read_text(self, encoding="utf-8"):
        del encoding
        self.reads.append(self._rel)
        if self._rel not in self.files:
            raise FileNotFoundError(self._rel)
        return self.files[self._rel]
