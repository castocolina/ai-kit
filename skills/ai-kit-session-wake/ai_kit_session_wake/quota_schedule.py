"""Durable quota slots backed only by fresh trusted evidence.

The dispatcher must call delivery_valid and revalidate the arm under its session
lock immediately before resume. The default evidence seam cannot deliver.
"""

import fcntl
import hashlib
import json
import os
import re
import sys
from contextlib import contextmanager, suppress
from datetime import UTC, datetime

from . import grid, quota_policy, units
from .hosts import HOSTS
from .state import SESSION_ID_RE, state_dir, write_json_atomic, write_text_atomic

_HEX = re.compile(r"[0-9a-f]{64}")
_ARM = re.compile(r"[0-9a-f]{16}")
_KEYS = ("source", "account_id", "window_id")


def _hash(value):
    data = json.dumps(value, separators=(",", ":"), ensure_ascii=True).encode()
    return hashlib.sha256(data).hexdigest()


def _epoch(value):
    if not isinstance(value, int) or isinstance(value, bool) or value < 0:
        return False
    try:
        datetime.fromtimestamp(value, UTC)
    except (ValueError, OverflowError, OSError):
        return False
    return True


def _evidence(seams):
    now = int(seams.now())
    evidence = seams.quota_evidence()
    if not quota_policy.eligible(evidence, now):
        return None
    anchor = evidence.get("first_window_at")
    if (
        not isinstance(evidence.get("window_hours"), int)
        or isinstance(evidence.get("window_hours"), bool)
        or evidence["window_hours"] != 5
        or not _epoch(anchor)
        or not 0 <= now - anchor <= grid.HORIZON_S
    ):
        return None
    return evidence


def _valid_member(member):
    return (
        isinstance(member, dict)
        and isinstance(member.get("host"), str)
        and member["host"] in HOSTS
        and isinstance(member.get("session_id"), str)
        and SESSION_ID_RE.fullmatch(member["session_id"]) is not None
        and isinstance(member.get("arm_id"), str)
        and _ARM.fullmatch(member["arm_id"]) is not None
    )


def _validate(registry):
    # pylint: disable=too-many-boolean-expressions
    if (
        not isinstance(registry, dict)
        or not isinstance(registry.get("anchors"), dict)
        or not isinstance(registry.get("slots"), dict)
    ):
        raise ValueError("invalid quota registry")
    anchors = registry["anchors"]
    for key, anchor in anchors.items():
        if not isinstance(key, str) or not _HEX.fullmatch(key) or not _epoch(anchor):
            raise ValueError("invalid quota anchor")
    for slot, record in registry["slots"].items():
        if (
            not isinstance(slot, str)
            or not _HEX.fullmatch(slot)
            or not isinstance(record, dict)
            or not isinstance(record.get("binding"), str)
            or record["binding"] not in anchors
            or not _epoch(record.get("at"))
            or not isinstance(record.get("consumed"), bool)
            or not isinstance(record.get("installed"), bool)
            or not isinstance(record.get("pending", False), bool)
            or not isinstance(record.get("members"), list)
            or not all(_valid_member(m) for m in record["members"])
            or record.get("kind") not in ("grid", "deadline")
            or not isinstance(record.get("identity"), dict)
            or not all(
                isinstance(record["identity"].get(k), str) and record["identity"][k].strip()
                for k in _KEYS
            )
            or _hash([record["identity"][k] for k in _KEYS]) != record["binding"]
        ):
            raise ValueError("invalid quota slot")
        if record["kind"] == "deadline":
            if (
                not _epoch(record.get("deadline"))
                or len(record["members"]) > 1
                or record["deadline"] != record["at"] + grid.DEADLINE_MARGIN_S
            ):
                raise ValueError("invalid quota deadline")
            if record["members"]:
                member = record["members"][0]
                expected = _hash(
                    [
                        record["binding"],
                        "deadline",
                        record["at"],
                        member["host"],
                        member["session_id"],
                    ]
                )
                if slot != expected:
                    raise ValueError("invalid quota slot identity")
        elif slot != _hash([record["binding"], "grid", record["at"]]):
            raise ValueError("invalid quota slot identity")


@contextmanager
def _registry(seams, create=True):
    directory = state_dir(seams.env)
    path = os.path.join(directory, "quota-grid.json")
    if not create and not os.path.exists(path):
        yield path, None
        return
    os.makedirs(directory, mode=0o700, exist_ok=True)
    fd = os.open(
        os.path.join(directory, "quota-grid.lock"),
        os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW | os.O_CLOEXEC,
        0o600,
    )
    try:
        os.fchmod(fd, 0o600)
        fcntl.flock(fd, fcntl.LOCK_EX)
        try:
            with open(path, encoding="utf-8") as stream:
                registry = json.load(stream)
        except FileNotFoundError:
            registry = {"anchors": {}, "slots": {}} if create else None
        if registry is not None:
            _validate(registry)
        yield path, registry
    finally:
        os.close(fd)


def _systemctl(seams, *args):
    result = units.systemctl(seams, *args)
    if result.returncode:
        raise RuntimeError(f"quota systemctl {' '.join(args)} failed: {result.stderr.strip()}")


def _install(slot, when, seams, shim_path):
    timer, service = units.render_quota_units(slot, when, sys.executable, shim_path, seams.env)
    stem = f"{units.UNIT_PREFIX}-quota-{slot}"
    directory = units.unit_dir(seams.env)
    write_text_atomic(os.path.join(directory, stem + ".service"), service)
    write_text_atomic(os.path.join(directory, stem + ".timer"), timer)
    _systemctl(seams, "daemon-reload")
    _systemctl(seams, "enable", "--now", stem + ".timer")


def _retire(slot, seams):
    stem = f"{units.UNIT_PREFIX}-quota-{slot}"
    _systemctl(seams, "disable", "--now", stem + ".timer")
    for suffix in (".timer", ".service"):
        with suppress(FileNotFoundError):
            os.unlink(os.path.join(units.unit_dir(seams.env), stem + suffix))
    _systemctl(seams, "daemon-reload")


def _deadline_valid(deadline, host, session_id, now, actual):
    return (
        isinstance(deadline, dict)
        and deadline.get("host") == host
        and deadline.get("session_id") == session_id
        and isinstance(deadline.get("deadline"), int)
        and not isinstance(deadline.get("deadline"), bool)
        and deadline["deadline"] == actual
        and isinstance(deadline.get("observed_at"), int)
        and not isinstance(deadline.get("observed_at"), bool)
        and 0 <= now - deadline["observed_at"] <= grid.DEADLINE_MAX_AGE_S
        and now < actual
    )


def delivery_valid(delivery, seams):
    """Check fresh matching evidence and, for deadlines, the exact session deadline."""
    if not _valid_member(delivery) or delivery.get("kind") not in ("grid", "deadline"):
        return False
    evidence = _evidence(seams)
    if evidence is None or not quota_policy.matches(
        evidence, delivery.get("binding"), int(seams.now())
    ):
        return False
    if delivery["kind"] == "deadline":
        return _deadline_valid(
            evidence.get("session_deadline"),
            delivery["host"],
            delivery["session_id"],
            int(seams.now()),
            delivery.get("deadline"),
        )
    return True


def schedule(host, session_id, arm_id, seams, shim_path):
    # pylint: disable=too-many-locals,too-many-branches,too-many-statements,unsubscriptable-object
    """Add or refresh an exact arm; failed installs remain retryable."""
    member = {"host": host, "session_id": session_id, "arm_id": arm_id}
    if not _valid_member(member):
        raise ValueError("invalid quota subscriber")
    if not os.path.isabs(shim_path):
        raise ValueError("shim path must be absolute")
    with _registry(seams, create=False) as (path, registry):
        evidence = _evidence(seams)
        if registry is None and evidence is None:
            return []
    with _registry(seams) as (path, registry):
        if registry is None:
            raise RuntimeError("quota registry unavailable")
        evidence = _evidence(seams)
        now = int(seams.now())
        identity = {k: evidence[k] for k in _KEYS} if evidence else None
        key = _hash(list(identity.values())) if identity else None
        # Remove only the exact subscriber without evidence; a proven account change
        # may retire subscriptions for the old account from the same source.
        for slot, record in registry["slots"].items():
            old = record["identity"]
            different_account = (
                identity
                and old["source"] == identity["source"]
                and old["account_id"] != identity["account_id"]
            )
            remove_exact = identity is None or record["binding"] != key
            record["members"] = [
                m
                for m in record["members"]
                if not (
                    different_account
                    or (remove_exact and m["host"] == host and m["session_id"] == session_id)
                )
            ]
            if not record["members"] and not record["consumed"]:
                record["consumed"] = True
                write_json_atomic(path, registry)
            if record["consumed"] and (record["installed"] or record.get("pending", False)):
                _retire(slot, seams)
                record["installed"] = False
                record["pending"] = False
                write_json_atomic(path, registry)
        if evidence is None:
            write_json_atomic(path, registry)
            return []
        anchor = registry["anchors"].setdefault(key, evidence["first_window_at"])
        times = [("grid", at, None) for at in grid.slots(anchor, now)]
        deadline = evidence.get("session_deadline")
        if (
            isinstance(deadline, dict)
            and deadline.get("host") == host
            and deadline.get("session_id") == session_id
        ):
            actual = deadline.get("deadline")
            at = grid.pre_expiry_wake(actual, now, deadline.get("observed_at"))
            if isinstance(at, int) and not isinstance(at, bool) and _epoch(actual):
                times.append(("deadline", at, actual))
        result = []
        for kind, at, actual in times:
            slot = _hash([key, kind, at, *([host, session_id] if kind == "deadline" else [])])
            record = registry["slots"].setdefault(
                slot,
                {
                    "binding": key,
                    "identity": identity,
                    "kind": kind,
                    "at": at,
                    "deadline": actual,
                    "members": [],
                    "consumed": False,
                    "installed": False,
                },
            )
            if record["consumed"]:
                continue
            record["members"] = [
                m
                for m in record["members"]
                if not (m["host"] == host and m["session_id"] == session_id)
            ]
            record["members"].append(member)
            write_json_atomic(path, registry)
            if not record["installed"]:
                record["pending"] = True
                write_json_atomic(path, registry)
                _install(slot, at, seams, shim_path)
                record["installed"] = True
                record["pending"] = False
                write_json_atomic(path, registry)
            result.append(slot)
        return result


def pending_times(host, session_id, arm_id, seams):
    """Upcoming installed times for this exact arm, or None without trusted 5h evidence."""
    member = {"host": host, "session_id": session_id, "arm_id": arm_id}
    if not _valid_member(member):
        return None
    with _registry(seams, create=False) as (_path, registry):
        evidence = _evidence(seams)
        if registry is None or evidence is None:
            return None
        slots: dict = registry.get("slots", {})
        now = int(seams.now())
        times = []
        for record in slots.values():
            if (
                record["consumed"]
                or not record["installed"]
                or record["at"] < now
                or not quota_policy.matches(evidence, record["identity"], now)
                or member not in record["members"]
            ):
                continue
            if record["kind"] == "deadline" and not _deadline_valid(
                evidence.get("session_deadline"), host, session_id, now, record["deadline"]
            ):
                continue
            times.append((record["kind"], record["at"]))
        return tuple(sorted(times, key=lambda item: item[1]))


def due(slot_id, seams):
    """Consume a registered slot once, retiring it even when evidence is revoked."""
    # pylint: disable=unsubscriptable-object
    if not isinstance(slot_id, str) or not _HEX.fullmatch(slot_id):
        raise ValueError("invalid slot id")
    with _registry(seams, create=False) as (path, registry):
        if registry is None:
            return []
        record = registry["slots"].get(slot_id)
        if record is None:
            return []
        if record["consumed"]:
            if record["installed"] or record.get("pending", False):
                _retire(slot_id, seams)
                record["installed"] = False
                record["pending"] = False
                write_json_atomic(path, registry)
            return []
        now = int(seams.now())
        evidence = _evidence(seams)
        matching = evidence is not None and quota_policy.matches(evidence, record["identity"], now)
        if matching and now < record["at"]:
            return []
        record["consumed"] = True
        write_json_atomic(path, registry)
        if record["installed"] or record.get("pending", False):
            _retire(slot_id, seams)
            record["installed"] = False
            record["pending"] = False
            write_json_atomic(path, registry)
        if not matching or evidence is None:
            return []
        deliveries = [
            {
                **m,
                "binding": record["identity"].copy(),
                "kind": record["kind"],
                "at": record["at"],
                "deadline": record["deadline"],
            }
            for m in record["members"]
        ]
        if record["kind"] == "deadline":
            deliveries = [
                d
                for d in deliveries
                if _deadline_valid(
                    evidence.get("session_deadline"), d["host"], d["session_id"], now, d["deadline"]
                )
            ]
        return deliveries
