"""Local reconnect edge detection, independent of quota and scheduling.

local_source_status() with no interface stays unsupported and reads nothing.
An owner-supplied exact Linux interface name can be read from an injected
sysfs root at class/net/<iface>/operstate. Only the literals up and down are
link states; unknown and every other value stay unsupported and are never
treated as disconnected or connected. Link state is not proof of internet
connectivity. No discovery, shell, sockets, VPN control, or telemetry.

A True result is only a request: the caller must use the existing exact-session
liveness, lock, opt-in recheck and guarded resume path. Recreate the detector
on restart; do not restore a previous disconnected state.
"""

import sys
import time
from pathlib import Path
from typing import Any

_LINK = {"up": "connected", "down": "disconnected"}


def local_source_status(interface=None, root=None):
    """Return up, down, or unsupported. Reads only an opted-in Linux interface."""
    text = _operstate(interface, root)
    if text in _LINK:
        return text
    return "unsupported"


def _operstate(interface, root):
    if root is None or not _linux(root) or not _single_component(interface):
        return None
    base = Path(root) if isinstance(root, str) else root
    try:
        text = (base / "class" / "net" / interface / "operstate").read_text(encoding="utf-8")
    except (OSError, TypeError, ValueError):
        return None
    return text.strip().lower() if isinstance(text, str) else None


def _linux(root):
    return getattr(root, "platform", sys.platform) == "linux"


def _single_component(interface):
    if not isinstance(interface, str) or interface in ("", ".", ".."):
        return False
    return "/" not in interface and "\\" not in interface and "\x00" not in interface


def watch(interface, *, active, request_wake, root: Any = Path("/sys"), sleep=time.sleep):
    """Watch one local link in the foreground; return 'stopped' or 'unsupported'.

    The caller binds the exact session and must guard the actual wake. Cancellation
    is checked between observations and before each request; sleep lasts five seconds.
    """
    if not active():
        return "stopped"
    state = local_source_status(interface, root)
    if state == "unsupported":
        return "unsupported" if active() else "stopped"
    detector = Reconnect(enabled=True, interface=interface)
    detector.observe(_LINK[state])
    while active():
        sleep(5)
        if not active():
            break
        if detector.poll(root) and active():
            current = local_source_status(interface, root)
            if current == "up" and active():
                request_wake()
            elif current != "up":
                detector.observe(_LINK.get(current))
    return "stopped"


class Reconnect:
    """Detect local disconnect-to-connect edges; disabled unless opted in.

    observe(state, identity=None) accepts 'connected', 'disconnected', or an
    unknown/no-event value. Unknown clears prior state. If identity was given
    at construction, unrelated identities are ignored, not treated as VPN
    state. set_enabled(False) revokes consent and clears the pending edge.
    poll(root) reads one named interface from an injected sysfs root.
    """

    def __init__(self, enabled=False, identity=None, interface=None):
        self.enabled = enabled is True
        self.identity = identity
        self.interface = interface
        self._state = None

    def set_enabled(self, enabled):
        """Change consent, forgetting prior state on either transition."""
        enabled = enabled is True
        if enabled != self.enabled:
            self._state = None
        self.enabled = enabled

    def observe(self, state, identity=None):
        """Return True once for each observed disconnected-to-connected edge."""
        if not self.enabled:
            return False
        if self.identity is not None and identity != self.identity:
            return False
        previous = self._state
        self._state = state if state in ("connected", "disconnected") else None
        return previous == "disconnected" and self._state == "connected"

    def poll(self, root=None):
        """Feed one operstate read into observe. Disabled or rootless reads nothing."""
        if not self.enabled or self.interface is None or root is None:
            return False
        link = _operstate(self.interface, root)
        return self.observe(None if link is None else _LINK.get(link), identity=self.identity)
