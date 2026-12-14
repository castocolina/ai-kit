"""Ownership-checked distribution skill copies.

Pass SyncContext to sync; stage(host, names, destination) must populate
 destination/name for each requested name. inventory(host) returns eligible names.
 atomic_json(path, object) must atomically replace a JSON file or raise.
"""

from __future__ import annotations

import contextlib
import fcntl
import hashlib
import json
import os
import re
import shutil
import stat
import tempfile
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Protocol


class SyncPaths(Protocol):
    """Paths supplied by the installer adapter."""

    config_dir: Path
    claude_dir: Path
    pi_dir: Path
    install_dir: Path

HOSTS = ("claude", "opencode", "codex", "cursor", "pi")
RETIRED = frozenset({
    "ai-kit-spec-execute-gsd", "ai-kit-opencode-providers", "ai-kit-commit-fold", "mermaid-audit",
    "jev-fast-decision", *(f"ai-kit-project-rules-{name}" for name in (
        "agents", "all", "arch", "cicd", "docker", "makefile", "precommit")),
})
OLD_EXECUTOR = "ai-kit-spec-execute-superpowers"
EXECUTOR = "ai-kit-spec-execute"
VERSION = 1


@dataclass(frozen=True)
class SyncContext:
    paths: SyncPaths
    home: Path
    inventory: Callable
    stage: Callable
    atomic_json: Callable
    expand: Callable = set


def _name(name):
    if not isinstance(name, str) or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", name):
        raise ValueError(f"unsafe skill name: {name!r}")
    return name


def _selection(value):
    if not isinstance(value, dict) or any(host not in HOSTS for host in value):
        raise ValueError("invalid skills-sync hosts")
    result = {}
    for host, names in value.items():
        if not isinstance(names, (list, tuple, set, frozenset)):
            raise ValueError(f"invalid skill selection for {host}")
        result[host] = sorted({_name(name) for name in names})
    return result


def _regular_or_missing(path):
    try:
        mode = path.lstat().st_mode
    except FileNotFoundError:
        return
    if not stat.S_ISREG(mode):
        raise ValueError(f"not a regular file: {path}")


def _ledger(paths):
    path = Path(paths.config_dir).resolve(strict=False) / "skills-sync.json"
    _regular_or_missing(path)
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        with os.fdopen(fd, encoding="utf-8") as handle:
            if not stat.S_ISREG(os.fstat(handle.fileno()).st_mode):
                raise ValueError(f"not a regular file: {path}")
            data = json.load(handle)
    except FileNotFoundError:
        return {"version": VERSION, "selections": {}, "roots": {}, "entries": {}}
    except (json.JSONDecodeError, UnicodeError) as exc:
        raise ValueError(f"invalid skill ledger {path}: {exc}") from exc
    required = {"version", "selections", "roots", "entries"}
    if (not isinstance(data, dict) or not required <= set(data)
            or set(data) - required - {"pi_exclusions"}):
        raise ValueError(f"invalid skill ledger schema: {path}")
    if (not isinstance(data["version"], int) or isinstance(data["version"], bool)
            or data["version"] != VERSION):
        raise ValueError(f"invalid skill ledger schema: {path}")
    data["selections"] = _selection(data["selections"])
    roots, entries = data["roots"], data["entries"]
    if (not isinstance(roots, dict) or any(h not in HOSTS for h in roots)
            or any(not isinstance(r, str) or not os.path.isabs(r) for r in roots.values())
            or not isinstance(entries, dict)):
        raise ValueError(f"invalid skill ledger roots: {path}")
    for root, skills in entries.items():
        if (not isinstance(root, str) or not os.path.isabs(root)
                or os.path.normpath(root) != root or not isinstance(skills, dict)):
            raise ValueError(f"invalid skill ledger entry root: {root!r}")
        for name, digest in skills.items():
            _name(name)
            if (not isinstance(digest, str) or len(digest) != 64
                    or any(c not in "0123456789abcdef" for c in digest)):
                raise ValueError(f"invalid skill ledger digest: {root}/{name}")
    if "pi_exclusions" in data:
        _validate_pi_ledger(data["pi_exclusions"], path)
    return data


def _validate_pi_ledger(owned, path):
    if (not isinstance(owned, dict) or set(owned) != {"path", "entries"}
            or not isinstance(owned["path"], str) or not os.path.isabs(owned["path"])
            or os.path.normpath(owned["path"]) != owned["path"]):
        raise ValueError(f"invalid Pi exclusions in skill ledger: {path}")
    if (not isinstance(owned["entries"], list)
            or any(not isinstance(item, str) or not item.startswith("-/")
                   or not item.endswith("/SKILL.md") for item in owned["entries"])
            or len(set(owned["entries"])) != len(owned["entries"])):
        raise ValueError(f"invalid Pi exclusions in skill ledger: {path}")


def recorded_selection(paths):
    """Return recorded selections, without consulting or changing the filesystem targets."""
    return _ledger(getattr(paths, "paths", paths))["selections"]


def _roots(paths, home):
    home = Path(home).resolve(strict=False)
    if Path(paths.pi_dir).is_symlink():
        raise ValueError(f"symlinked Pi settings parent: {paths.pi_dir}")
    roots = {
        "claude": Path(paths.claude_dir).resolve(strict=False) / "skills",
        "opencode": home / ".agents" / "skills",
        "codex": home / ".agents" / "skills",
        "cursor": home / ".agents" / "skills",
        "pi": Path(paths.pi_dir).resolve(strict=False) / "skills",
    }
    seen = {}
    for host, root in roots.items():
        # A symlink anywhere in the target path can redirect an otherwise safe copy.
        for part in (root, *root.parents):
            if part.is_symlink():
                raise ValueError(f"symlinked skill root or parent for {host}: {part}")
        physical = os.path.realpath(root)
        prior = seen.get(physical)
        shared = (prior and {prior, host} <= {"opencode", "codex", "cursor"}
                  and roots[prior] == root)
        if prior and not shared:
            raise ValueError(f"aliased skill roots: {prior}, {host}: {root}")
        seen[physical] = host
    return roots


def _generated_cache(path):
    if path.name != "__pycache__" or path.is_symlink() or not path.is_dir():
        return False
    for child in path.iterdir():
        match = re.fullmatch(r"(.+)\.cpython-\d+(?:\.opt-\d+)?\.pyc", child.name)
        if (not match or not stat.S_ISREG(child.lstat().st_mode)
                or not (path.parent / (match.group(1) + ".py")).is_file()
                or (path.parent / (match.group(1) + ".py")).is_symlink()):
            return False
    return True


def _digest(path, *, legacy=False):
    """Hash a skill tree, rejecting links except an explicitly identified legacy leaf."""
    path = Path(path)
    h = hashlib.sha256()

    def visit(node, relative):
        st = node.lstat()
        mode = stat.S_IMODE(st.st_mode)
        if stat.S_ISDIR(st.st_mode):
            kind, payload = b"d", b""
        elif stat.S_ISREG(st.st_mode):
            kind, payload = b"f", node.read_bytes()
        elif stat.S_ISLNK(st.st_mode) and legacy and relative == Path("."):
            kind, payload = b"l", os.fsencode(os.readlink(node))
        else:
            raise ValueError(f"unsupported skill entry: {node}")
        name = os.fsencode(relative)
        for item in (name, kind, str(mode).encode(), payload):
            h.update(len(item).to_bytes(8, "big"))
            h.update(item)
        if kind == b"d":
            for child in sorted(node.iterdir(), key=lambda p: os.fsencode(p.name)):
                if not _generated_cache(child):
                    visit(child, relative / child.name)

    visit(path, Path("."))
    return h.hexdigest()


def _exists(path):
    return os.path.lexists(path)


def _read_bytes(path):
    _regular_or_missing(path)
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        with os.fdopen(fd, "rb") as handle:
            if not stat.S_ISREG(os.fstat(handle.fileno()).st_mode):
                raise ValueError(f"not a regular file: {path}")
            return handle.read()
    except FileNotFoundError:
        return None


def _identity(path):
    try:
        info = path.lstat()
    except FileNotFoundError:
        return None
    return info.st_dev, info.st_ino


def _rollback_bytes(path, before, written, identity=None, attempted=False):
    current = _read_bytes(path)
    if current == before:
        return
    try:
        matches = current is not None and json.loads(current) == written
    except (ValueError, UnicodeError):
        matches = False
    if (not attempted or not matches
            or (identity is not None and _identity(path) != identity)):
        raise OSError(f"unexpected state during rollback: {path}")
    if before is None:
        if identity is None or _read_bytes(path) != current or _identity(path) != identity:
            raise OSError(f"unexpected appeared state during rollback: {path}")
        path.unlink()
        return
    mode = stat.S_IMODE(path.stat().st_mode)
    fd, temp = tempfile.mkstemp(prefix=".skills-sync-restore-", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(before)
            handle.flush()
            os.fsync(handle.fileno())
        os.chmod(temp, mode)
        if _read_bytes(path) != current:
            raise OSError(f"changed during rollback: {path}")
        os.replace(temp, path)
    finally:
        if os.path.exists(temp):
            os.unlink(temp)


def _pi_plan(ctx, selected, data, roots, desired):
    owned = data.get("pi_exclusions")
    path = roots["pi"].parent / "settings.json"
    if "pi" in selected and data["roots"].get("pi", str(roots["pi"])) != str(roots["pi"]):
        raise ValueError(f"unknown previous Pi root: {data['roots']['pi']}")
    if ((owned and owned["path"] != str(path))
            or (owned is not None and data["roots"].get("pi") != str(roots["pi"]))):
        raise ValueError(f"unknown previous Pi settings path: {owned['path']}")
    if "pi" not in selected and owned is None:
        return None
    if not path.parent.is_dir():
        if owned and owned["entries"]:
            raise ValueError(f"previous Pi settings directory missing: {path.parent}")
        if "pi" not in selected:
            return None
    before = _read_bytes(path)
    try:
        settings = {} if before is None else json.loads(before)
    except (ValueError, UnicodeError) as exc:
        raise ValueError(f"invalid Pi settings: {path}") from exc
    if (not isinstance(settings, dict) or not isinstance(settings.get("skills", []), list)
            or any(not isinstance(item, str) for item in settings.get("skills", []))):
        raise ValueError(f"invalid Pi settings skills: {path}")
    current = settings.get("skills", [])
    if owned and any(current.count(item) > 1 for item in owned["entries"]):
        raise ValueError(f"ambiguous owned Pi exclusions: {path}")
    return _pi_exclusions((path, before), settings, owned, roots["codex"], desired)


def _pi_exclusions(source, settings, owned, shared, desired):
    current = settings.get("skills", [])
    wanted = {f"-{shared / name / 'SKILL.md'}" for host in ("codex", "opencode", "cursor")
              for name in desired[host]}
    previous = set(owned["entries"]) if owned else set()
    for item in previous:
        candidate = Path(item[1:])
        if (candidate.parent.parent != shared or candidate.name != "SKILL.md"
                or str(candidate) != item[1:]
                or _name(candidate.parent.name) != candidate.parent.name):
            raise ValueError(f"unknown previous Pi exclusion: {item}")
    remove = previous - wanted
    add = wanted - set(current)
    new_entries = (previous & wanted & set(current)) | add
    result = [item for item in current if item not in remove] + sorted(add)
    if result != current:
        settings = {**settings, "skills": result}
    for item in sorted(add):
        print(f"skills-sync: Pi exclude add {item}")
    for item in sorted(remove & set(current)):
        print(f"skills-sync: Pi exclude remove {item}")
    return *source, settings, sorted(new_entries), result != current


def _legacy_link(path, install_dir, name):
    if not path.is_symlink():
        return False
    target = Path(os.path.abspath(os.path.join(path.parent, os.readlink(path))))
    install = Path(install_dir).absolute()
    return target in (install / "skills" / name, install / "dist" / "skills" / name)


def legacy_executor_link(root, install_dir):
    """Whether a skill root contains the exact installer-owned legacy link."""
    return _legacy_link(Path(root) / OLD_EXECUTOR, install_dir, OLD_EXECUTOR)


def legacy_executor_hosts(paths, home, hosts):
    """Return requested hosts with an exact installer-owned legacy executor link."""
    hosts = _selection({host: [] for host in hosts})
    roots = _roots(paths, home)
    return {host for host in hosts if legacy_executor_link(roots[host], paths.install_dir)}


def _migration_selection(ctx, selected, reconcile, data, planning):
    roots, inventory = planning
    selected = {host: list(names) for host, names in selected.items()}
    for host in HOSTS:
        previous = data["selections"].get(host, ())
        root = roots[host]
        if data["roots"].get(host, str(root)) != str(root):
            if OLD_EXECUTOR in previous:
                raise ValueError(f"unknown previous root for executor migration: {host}")
            continue
        legacy = _legacy_link(root / OLD_EXECUTOR, ctx.paths.install_dir, OLD_EXECUTOR)
        retired = OLD_EXECUTOR not in inventory[host]
        explicitly_removed = reconcile and host in selected and not (
            {OLD_EXECUTOR, EXECUTOR} & set(selected[host]))
        migrating = retired and not explicitly_removed and (
            OLD_EXECUTOR in previous or (host in selected and legacy))
        if reconcile and root not in {roots[chosen] for chosen in selected}:
            migrating = False
        collision = retired and (migrating or (host in selected and (
            (explicitly_removed and OLD_EXECUTOR in previous)
            or bool({OLD_EXECUTOR, EXECUTOR} & set(selected[host])))))
        if (collision and _exists(root / OLD_EXECUTOR) and not legacy
                and OLD_EXECUTOR not in data["entries"].get(str(root), {})):
            raise ValueError(f"foreign legacy skill blocks migration: {root / OLD_EXECUTOR}")
        if migrating:
            if EXECUTOR not in inventory["claude"]:
                raise ValueError("canonical executor missing from distribution")
            if EXECUTOR not in inventory[host]:
                raise ValueError(f"canonical executor not eligible for {host}")
            selected.setdefault(host, list(previous) if reconcile else []).extend(
                ctx.expand({EXECUTOR}))
        if host in selected and retired and OLD_EXECUTOR in selected[host]:
            if EXECUTOR not in inventory[host]:
                raise ValueError(f"canonical executor not eligible for {host}")
            selected[host].remove(OLD_EXECUTOR)
            selected[host].extend(ctx.expand({EXECUTOR}))
        if host in selected:
            selected[host] = sorted(set(selected[host]))
    return selected


def _plan(ctx, selected, reconcile, data, roots):
    inventory = {host: set(_selection({host: list(ctx.inventory(host))})[host]) for host in HOSTS}
    old = data["selections"]
    selected = _migration_selection(ctx, selected, reconcile, data, (roots, inventory))
    desired = {}
    for host in HOSTS:
        prior = set(old.get(host, ()))
        if host in selected:
            prior = set(selected[host]) if reconcile else prior | set(selected[host])
        eligible = inventory[host]
        if reconcile and host not in selected and OLD_EXECUTOR in prior:
            eligible = eligible | {OLD_EXECUTOR}
        desired[host] = sorted(prior & eligible)
    grouped = {}
    for host, root in roots.items():
        for name in desired[host]:
            grouped.setdefault(str(root), {}).setdefault(name, []).append(host)
    retired = (RETIRED | {OLD_EXECUTOR}) - set().union(*inventory.values())
    return desired, _plan_actions(ctx, selected, data, roots, (retired, grouped)), selected


def _plan_actions(ctx, selected, data, roots, planning):
    retired, grouped = planning
    current_roots = {str(root) for root in roots.values()}
    for host, root in data["roots"].items():
        if root != str(roots[host]):
            print(f"skills-sync: preserving previous root for {host}: {root}")
    for root in data["entries"]:
        if root not in current_roots:
            print(f"skills-sync: preserving unknown previous root: {root}")
    actions = []
    selected_roots = {str(roots[host]) for host in selected}
    for root in sorted(current_roots):
        owned = data["entries"].get(root, {})
        wanted = grouped.get(root, {})
        legacy = {name for name in retired if root in selected_roots
                  and _legacy_link(Path(root) / name, ctx.paths.install_dir, name)}
        actions.extend(_root_actions(root, owned, wanted, legacy, ctx.paths.install_dir))
    return actions


def _root_actions(root, owned, wanted, legacy, install_dir):
    actions = []
    for name in sorted(set(owned) | set(wanted) | legacy):
        target = Path(root) / name
        exists = _exists(target)
        if name in owned and exists:
            if target.is_symlink() or not target.is_dir() or _digest(target) != owned[name]:
                raise ValueError(f"modified owned skill blocks sync: {root}/{name}")
        elif exists and name in wanted and not _legacy_link(target, install_dir, name):
            raise ValueError(f"foreign skill blocks sync ({','.join(wanted[name])}): {target}")
        if name in wanted or name in owned or name in legacy:
            actions.append((root, name, tuple(wanted.get(name, ())),
                            _digest(target, legacy=target.is_symlink()) if exists else None))
    return actions


@dataclass(frozen=True)
class _SyncSnapshot:
    data: dict
    roots: dict
    desired: dict
    actions: list
    pi_plan: tuple | None
    selected: dict


@dataclass(frozen=True)
class _TransactionPaths:
    config: Path
    marker: Path
    lock: Path
    ledger: Path


@dataclass
class _Publication:
    copies: dict = field(default_factory=dict)
    journal: list = field(default_factory=list)
    workdirs: list = field(default_factory=list)
    created_roots: list = field(default_factory=list)
    marker_created: bool = False


@dataclass
class _Restores:
    old_ledger: bytes | None = None
    updated: Any = None
    pi_attempted: bool = False
    ledger_attempted: bool = False
    pi_identity: tuple[int, int] | None = None
    ledger_identity: tuple[int, int] | None = None
    pi_restore: tuple | None = None


class _SyncTransaction:
    def __init__(self, ctx, selected, reconcile):
        self.ctx = ctx
        self.selected = selected
        self.reconcile = reconcile
        config = Path(ctx.paths.config_dir).resolve(strict=False)
        self.paths = _TransactionPaths(config, config / "skills-sync.recovery",
                                       config / "skills-sync.lock", config / "skills-sync.json")
        self.plan: Any = None
        self.publication = _Publication()
        self.restores = _Restores()

    def _snapshot(self):
        roots = _roots(self.ctx.paths, self.ctx.home)
        data = _ledger(self.ctx.paths)
        desired, actions, selected = _plan(self.ctx, self.selected, self.reconcile, data, roots)
        pi_plan = _pi_plan(self.ctx, selected, data, roots, desired)
        return _SyncSnapshot(data, roots, desired, actions, pi_plan, selected)

    def _ensure_dir(self, path):
        if path.is_dir():
            return
        self._ensure_dir(path.parent)
        path.mkdir()
        self.publication.created_roots.append(path)

    def _publish_one(self, root, name, hosts, expected):
        if hosts and (root, name) not in self.publication.copies:
            return
        target = Path(root) / name
        self._ensure_dir(target.parent)
        _roots(self.ctx.paths, self.ctx.home)
        work = Path(tempfile.mkdtemp(prefix=".skills-sync-", dir=target.parent.parent))
        self.publication.workdirs.append(work)
        backup = work / "backup"
        new = work / "new"
        entry = [target, backup, False, False]
        self.publication.journal.append(entry)
        if (root, name) in self.publication.copies:
            source, digest = self.publication.copies[(root, name)]
            shutil.copytree(source, new, symlinks=True, copy_function=shutil.copy2)
            if _digest(new) != digest:
                raise OSError(f"copy verification failed: {target}")
        current = None if not _exists(target) else _digest(
            target, legacy=target.is_symlink())
        if current != expected:
            raise OSError(f"skill target changed during sync: {target}")
        if _exists(target):
            os.replace(target, backup)
            entry[2] = True
        if (root, name) in self.publication.copies:
            if _digest(new) != digest:
                raise OSError(
                    f"staged skill changed immediately before publish: {target}")
            os.replace(new, target)
            entry[3] = True

    def _write_pi(self):
        if self.plan.pi_plan:
            pi_path, pi_before, pi_settings, pi_entries, pi_changed = self.plan.pi_plan
            if pi_entries or any(self.plan.desired.values()):
                self.restores.updated["pi_exclusions"] = {
                    "path": str(pi_path), "entries": pi_entries}
            if pi_changed:
                self._ensure_dir(pi_path.parent)
                _roots(self.ctx.paths, self.ctx.home)
                if _read_bytes(pi_path) != pi_before:
                    raise OSError(f"Pi settings changed during sync: {pi_path}")
                self.restores.pi_restore = (pi_path, pi_before, pi_settings)
                self.restores.pi_attempted = True
                self.ctx.atomic_json(pi_path, pi_settings)
                self.restores.pi_identity = _identity(pi_path)

    def _write_ledger(self):
        entries = {root: dict(skills) for root, skills in self.plan.data["entries"].items()}
        for root, name, hosts, _ in self.plan.actions:
            skills = entries.setdefault(root, {})
            if not hosts:
                skills.pop(name, None)
            elif (root, name) in self.publication.copies:
                skills[name] = self.publication.copies[(root, name)][1]
            if not skills:
                entries.pop(root, None)
        self.restores.updated = {"version": VERSION, "selections": self.plan.desired,
                   "roots": {host: str(root) for host, root in self.plan.roots.items()},
                   "entries": entries}
        self._write_pi()
        if _read_bytes(self.paths.ledger) != self.restores.old_ledger:
            raise OSError(f"skill ledger changed during sync: {self.paths.ledger}")
        self.restores.ledger_attempted = True
        self.ctx.atomic_json(self.paths.ledger, self.restores.updated)
        self.restores.ledger_identity = _identity(self.paths.ledger)

    def _rollback_targets(self, failures):
        for target, backup, backed_up, published in reversed(self.publication.journal):
            try:
                if published:
                    expected_new = self.publication.copies[(str(target.parent), target.name)][1]
                    if (not target.is_dir() or target.is_symlink()
                            or _digest(target) != expected_new):
                        raise OSError(f"unexpected target during rollback: {target}")
                    shutil.rmtree(target)
                if backed_up:
                    if _exists(target):
                        raise OSError(f"occupied target during rollback: {target}")
                    os.replace(backup, target)
            except OSError as rollback_error:
                failures.append(str(rollback_error))

    def _rollback(self, exc):
        failures = []
        self._rollback_targets(failures)
        restores: list[tuple[Path, bytes | None, object, tuple[int, int] | None, bool]] = [
            (self.paths.ledger, self.restores.old_ledger, self.restores.updated,
             self.restores.ledger_identity, self.restores.ledger_attempted),
        ]
        if self.restores.pi_restore is not None:
            restores.append((*self.restores.pi_restore, self.restores.pi_identity,
                             self.restores.pi_attempted))
        for path, before, written, identity, attempted in restores:
            try:
                _rollback_bytes(path, before, written, identity, attempted)
            except (OSError, ValueError) as rollback_error:
                failures.append(str(rollback_error))
        if failures:
            message = f"skill sync recovery required: {self.paths.marker}: {'; '.join(failures)}"
            raise OSError(message) from exc
        for work in self.publication.workdirs:
            shutil.rmtree(work)
        for root in reversed(self.publication.created_roots):
            with contextlib.suppress(OSError):
                root.rmdir()
        if self.publication.marker_created and _exists(self.paths.marker):
            self.paths.marker.unlink()

    def _publish(self):
        try:
            # Marker is created exclusively and kept if rollback cannot complete.
            marker_flags = os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_WRONLY
            marker_fd = os.open(self.paths.marker, marker_flags, 0o600)
            self.publication.marker_created = True
            with os.fdopen(marker_fd, "w", encoding="utf-8") as handle:
                handle.write(
                    "Skill sync interrupted. Inspect sibling .skills-sync-* "
                    "directories before recovery.\n")
                handle.flush()
                os.fsync(handle.fileno())
            for action in self.plan.actions:
                self._publish_one(*action)
            self._write_ledger()
        except BaseException as exc:
            self._rollback(exc)
            raise
        for work in self.publication.workdirs:
            shutil.rmtree(work)
        self.paths.marker.unlink()

    def run(self, dry):
        _regular_or_missing(self.paths.marker)
        _regular_or_missing(self.paths.lock)
        if _exists(self.paths.marker):
            raise OSError(f"skill sync recovery required: {self.paths.marker}")
        self.plan = self._snapshot()
        data, desired, actions, pi_plan = (self.plan.data, self.plan.desired,
                                           self.plan.actions, self.plan.pi_plan)
        for root, name, hosts, _ in actions:
            print(f"skills-sync: {','.join(hosts) or 'remove'} {root}/{name}")
        changed = bool(actions or desired != {h: data["selections"].get(h, []) for h in HOSTS}
                       or (pi_plan and (pi_plan[4] or (data.get("pi_exclusions") or {}).get(
                           "entries", []) != pi_plan[3])))
        if dry or not changed:
            return changed
        self.paths.config.mkdir(parents=True, exist_ok=True)
        _regular_or_missing(self.paths.marker)
        if _exists(self.paths.marker):
            raise OSError(f"skill sync recovery required: {self.paths.marker}")
        with tempfile.TemporaryDirectory(
                prefix="skills-sync-stage-", dir=self.paths.config) as temp:
            self.publication.copies = _stage_copies(self.ctx, self.plan.selected, actions, temp)
            self._lock_and_run()
        return changed

    def _lock_and_run(self):
        _regular_or_missing(self.paths.lock)
        fd = os.open(self.paths.lock, os.O_CREAT | os.O_NOFOLLOW | os.O_RDWR | os.O_NONBLOCK, 0o600)
        with os.fdopen(fd, "r+") as lock:
            if not stat.S_ISREG(os.fstat(lock.fileno()).st_mode):
                raise ValueError(f"not a regular file: {self.paths.lock}")
            fcntl.flock(lock, fcntl.LOCK_EX)
            self._run_locked()

    def _run_locked(self):
        _regular_or_missing(self.paths.marker)
        if _exists(self.paths.marker):
            raise OSError(f"skill sync recovery required: {self.paths.marker}")
        if self._snapshot() != self.plan:
            raise OSError("skill sync changed during staging; retry")
        for source, digest in self.publication.copies.values():
            if _digest(source) != digest:
                raise OSError(f"staged skill changed: {source}")
        self.restores.old_ledger = _read_bytes(self.paths.ledger)
        self._publish()


def sync(paths, selected, *, dry=False, reconcile=False, capture=False):
    """Synchronize selected hosts using a SyncContext; return whether a change is planned.

    capture is reserved for the caller's diagnostics policy; diagnostics go to stdout.
    A recovery marker blocks subsequent runs if a process stops during publication.
    """
    del capture
    if not isinstance(paths, SyncContext):
        raise ValueError("sync requires a SyncContext adapter")
    return _SyncTransaction(paths, _selection(selected), reconcile).run(dry)


def _stage_copies(ctx, selected, actions, temp):
    staged = {}
    for host in selected:
        names = [name for _, name, hosts, _ in actions if host in hosts]
        if not names:
            continue
        destination = Path(temp) / host
        destination.mkdir()
        ctx.stage(host, names, destination)
        for name in names:
            source = destination / name
            if source.is_symlink() or not source.is_dir():
                raise ValueError(f"missing staged skill for {host}: {source}")
            staged[(host, name)] = (source, _digest(source))
    copies = {}
    for root, name, hosts, old_digest in actions:
        candidates = [staged[(h, name)] for h in hosts if (h, name) in staged]
        if candidates:
            if len({digest for _, digest in candidates}) != 1:
                raise ValueError(f"staged hosts disagree for {root}/{name}: {hosts}")
            copies[(root, name)] = candidates[0]
        elif hosts and old_digest is None:
            raise ValueError(f"no selected host can stage {root}/{name}: {hosts}")
    return copies
