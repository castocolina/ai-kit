"""Build non-destructive container workflow proposals from read-only probes."""

from __future__ import annotations

import hashlib
import os
import shutil
import subprocess
from pathlib import Path

ASSETS = Path(__file__).resolve().parent.parent / "assets" / "area-container"
TIMEOUT = 2
RUNTIMES = ("docker", "podman", "container")
# Each capability is verified only when the probe succeeds AND its token is in the
# output. A binary name or a zero exit is never enough.
PROBES = (
    ("build", ("build", "--help"), "--tag"),
    ("compose", ("compose", "version"), "Docker Compose"),
    ("wait", ("compose", "up", "--help"), "--wait"),
    ("health", ("compose", "ps", "--help"), "--format"),
)
MARKER = "# ai-kit:container sha256={digest}"
RUNBOOK_MARKER = "<!-- ai-kit:runbook topic=container sha256={digest} -->"


def _probe(argv):
    try:
        result = subprocess.run(
            argv, capture_output=True, text=True, timeout=TIMEOUT, check=False
        )
        return result.returncode == 0, result.stdout + result.stderr
    except (OSError, subprocess.TimeoutExpired) as exc:
        return False, str(exc)


def _safe(root: Path, relative: str) -> Path | None:
    """Return the path only when no symlink sits between root and the file."""
    path = root / relative
    if path.is_symlink() or any(parent.is_symlink() for parent in path.parents if parent != root):
        return None
    try:
        path.resolve().relative_to(root)
    except (OSError, ValueError):
        return None
    return path


def _proposal(root, relative, body):
    path = _safe(root, relative)
    digest = None
    owned = path is not None
    if path is not None and path.exists():
        if not path.is_file():
            owned = False
        else:
            raw = path.read_bytes()
            digest = hashlib.sha256(raw).hexdigest()
            header, separator, old_body = raw.partition(b"\n")
            expected = hashlib.sha256(old_body).hexdigest()
            owned = bool(
                separator and header.decode("utf-8", "replace") == MARKER.format(digest=expected)
            )
    marker = hashlib.sha256(body.encode()).hexdigest()
    return {
        "path": relative,
        "original_sha256": digest,
        "content": f"{MARKER.format(digest=marker)}\n{body}",
        "owned": owned,
    }


def _order(preferred):
    names = list(RUNTIMES)
    if preferred and preferred not in names:
        return None, (
            f"Configured runtime {preferred!r} is unsupported; choose docker, podman or container."
        )
    if preferred:
        names.remove(preferred)
        names.insert(0, preferred)
    return names, None


def _capabilities(name, binary, checks, unresolved):
    found = {}
    for capability, args, token in PROBES:
        ok, output = _probe([binary, *args])
        verified = ok and (not token or token in output)
        found[capability] = verified
        status = "verified" if verified else "unknown" if not ok else "unsupported"
        checks.append(f"{name} {capability}: {status}")
        if not verified:
            unresolved.append(f"{name} {capability} pending ({status}): enable it and retry.")
    return found


def _select(preferred, checks, unresolved):
    names, error = _order(preferred)
    if error:
        unresolved.append(error)
        return None
    for name in names or []:
        binary = shutil.which(name)
        if not binary:
            checks.append(f"{name}: executable unavailable")
            continue
        ready, reason = _probe([binary, "info"])
        if not ready:
            detail = reason.strip() or "info failed"
            unresolved.append(
                f"{name}: daemon or runtime unavailable ({detail}); start it and retry."
            )
            continue
        checks.append(f"verified backend: {name} (info only)")
        return name, binary
    unresolved.append(
        "Container runtime pending: install and start a supported runtime, then retry."
    )
    return None


def _owned_runbook(path):
    if path is None:
        return None, False
    if path.exists() and not path.is_file():
        return None, False
    if not path.is_file():
        return None, True
    raw = path.read_bytes()
    header, sep, old = raw.partition(b"\n")
    expected = hashlib.sha256(old).hexdigest()
    stamp = RUNBOOK_MARKER.format(digest=expected)
    owned = bool(sep and header.decode("utf-8", "replace") == stamp)
    return hashlib.sha256(raw).hexdigest(), owned


def _runbook(root, runtime, verified):
    body = (ASSETS / "container.md").read_text(encoding="utf-8")
    named = ", ".join(verified) or "none"
    body = body.replace("__RUNTIME__", runtime).replace("__CAPABILITIES__", named)
    digest = hashlib.sha256(body.encode()).hexdigest()
    relative = "docs/run-book/container.md"
    original, owned = _owned_runbook(_safe(root, relative))
    return {
        "path": relative,
        "original_sha256": original,
        "content": f"{RUNBOOK_MARKER.format(digest=digest)}\n{body}",
        "owned": owned,
    }


def propose(root: Path, *, kind: str = "cli", runtime: str | None = None) -> dict:
    """Inspect installed runtimes. Emit a runbook only for a verified runtime."""
    del kind
    root = Path(root).resolve()
    checks, unresolved = [], []
    preferred = runtime or os.environ.get("AIKIT_CONTAINER_RUNTIME")
    selected = _select(preferred, checks, unresolved)
    if not selected:
        # Criterion 10: an unverified runtime gets no runbook and no inferred steps.
        return {"proposals": [], "checks": checks, "unresolved": unresolved}
    capabilities = _capabilities(*selected, checks, unresolved)
    verified = [key for key, ok in capabilities.items() if ok]
    proposals = []
    for relative, asset in (
        (".aikit/container.mk", "container.mk"),
        ("scripts/check-container.py", "check-container.py"),
    ):
        body = (ASSETS / asset).read_text(encoding="utf-8")
        if asset == "check-container.py":
            body = body.replace("__BACKEND__", selected[0])
            body = body.replace("__CAPABILITIES__", " ".join(verified))
        proposals.append(_proposal(root, relative, body))
    proposals.append(_runbook(root, selected[0], verified))
    return {"proposals": proposals, "checks": checks, "unresolved": unresolved}
