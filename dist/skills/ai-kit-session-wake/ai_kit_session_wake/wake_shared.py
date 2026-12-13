"""Shared, host-neutral wake evidence and state paths."""

import contextlib
import hashlib
import json
import os
import re
import shutil
import stat
import subprocess
import uuid
from collections.abc import Mapping
from datetime import UTC, datetime
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

_SESSION = re.compile(r"[A-Za-z0-9_-]{1,128}\Z")
_OVERRIDES = (
    "ANTHROPIC_API_KEY",
    "ANTHROPIC_AUTH_TOKEN",
    "ANTHROPIC_BASE_URL",
    "ANTHROPIC_CUSTOM_HEADERS",
    "CLAUDE_CODE_OAUTH_TOKEN",
    "HTTP_PROXY",
    "HTTPS_PROXY",
    "ALL_PROXY",
    "http_proxy",
    "https_proxy",
    "all_proxy",
    "CLAUDE_CODE_USE_BEDROCK",
    "CLAUDE_CODE_USE_VERTEX",
    "CLAUDE_CODE_USE_FOUNDRY",
    "ANTHROPIC_PROFILE",
    "ANTHROPIC_FEDERATION_RULE_ID",
    "CLAUDE_CODE_REMOTE",
    "CLAUDE_CODE_REMOTE_SESSION_ID",
    "ANTHROPIC_BEDROCK_BASE_URL",
    "ANTHROPIC_VERTEX_BASE_URL",
    "ANTHROPIC_FOUNDRY_BASE_URL",
    "CLAUDE_CODE_API_KEY_HELPER_TTL_MS",
    "CLAUDE_CODE_USE_ANTHROPIC_AWS",
    "CLAUDE_CODE_USE_ANTHROPIC_GOOGLE_CLOUD",
    "CLAUDE_CODE_USE_MANTLE",
    "CLAUDE_CODE_PROVIDER_MANAGED_BY_HOST",
)


def _directory(env, create=False):
    path = os.path.abspath(os.path.join(state_dir(env), "evidence"))
    fd = os.open("/", os.O_RDONLY | os.O_DIRECTORY)
    try:
        for part in path.split("/")[1:]:
            if create:
                with contextlib.suppress(FileExistsError):
                    os.mkdir(part, 0o700, dir_fd=fd)
            child = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=fd)
            os.close(fd)
            fd = child
        info = os.fstat(fd)
        if info.st_uid != os.geteuid() or info.st_mode & 0o077:
            raise OSError("unsafe directory")
        return fd
    except BaseException:
        os.close(fd)
        raise


def _valid_auth(data, plan):
    if not isinstance(data, dict):
        return False
    identity = (
        data.get("loggedIn") is True
        and data.get("authMethod") == "claude.ai"
        and data.get("apiProvider") == "firstParty"
    )
    subscription = data.get("subscriptionType")
    if not identity or not isinstance(subscription, str) or subscription.lower() != plan.lower():
        return False
    if data.get("apiKeySource") or data.get("organizationSignInOrgId"):
        return False
    return _valid_expiry(data)


def _valid_expiry(data):
    expiry = data.get("loginExpiresAt")
    if expiry is not None:
        if not isinstance(expiry, str):
            return False
        instant = datetime.fromisoformat(expiry)
        if instant.utcoffset() is None or instant <= datetime.now(UTC):
            return False
    return True


def _auth_identity(data, plan):
    if not _valid_auth(data, plan):
        return None
    org = str(uuid.UUID(data["orgId"]))
    stored = data.get("storedLoginOrganizationUuid")
    if stored and str(uuid.UUID(stored)) != org:
        return None
    return hashlib.sha256(org.encode()).hexdigest()


def _auth(env, plan):
    if any(env.get(key) for key in _OVERRIDES):
        return None
    home = env.get("HOME", "")
    config = env.get("CLAUDE_CONFIG_DIR")
    if not os.path.isabs(home) or (
        config and os.path.normpath(config) != os.path.join(os.path.normpath(home), ".claude")
    ):
        return None
    executable = shutil.which("claude", path=env.get("PATH", ""))
    if not executable or not os.path.isabs(executable):
        return None
    try:
        child_env = {
            **env,
            "DISABLE_TELEMETRY": "1",
            "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC": "1",
        }
        proc = subprocess.run(
            [executable, "auth", "status", "--json"],
            env=child_env,
            cwd=home,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            timeout=2,
            check=False,
        )
        if not proc.returncode and len(proc.stdout) <= 65536:
            return _auth_identity(json.loads(proc.stdout), plan)
        return None
    except (OSError, ValueError, TypeError, KeyError, subprocess.SubprocessError):
        return None


def _write_attestation(dfd, name, record):
    try:
        info = os.stat(name, dir_fd=dfd, follow_symlinks=False)
        if not stat.S_ISREG(info.st_mode) or info.st_uid != os.geteuid() or info.st_nlink != 1:
            return False
    except FileNotFoundError:
        pass
    temp = "." + uuid.uuid4().hex
    fd = os.open(temp, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600, dir_fd=dfd)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as out:
            json.dump(record, out)
            out.flush()
            os.fsync(out.fileno())
        os.replace(temp, name, src_dir_fd=dfd, dst_dir_fd=dfd)
    finally:
        with contextlib.suppress(FileNotFoundError):
            os.unlink(temp, dir_fd=dfd)
    return True


def enroll(env, session_id, org_id, attestation, now):
    """Store an owner attestation only after independent live auth corroboration."""
    try:
        plan = attestation["plan"]
        observed, reset = attestation["observed"], attestation["reset"]
        deadline = attestation.get("deadline")
        valid_time = 0 <= now - observed <= 300 and observed < reset <= observed + 18000
        if not _SESSION.fullmatch(session_id) or plan not in ("Pro", "Max", "Ultra"):
            return False
        if not valid_time or now > reset + 60 or (deadline is not None and deadline <= now):
            return False
        digest = hashlib.sha256(str(uuid.UUID(org_id)).encode()).hexdigest()
        if _auth(env, plan) != digest:
            return False
        record = {
            "account": digest,
            "plan": plan,
            "observed": observed,
            "reset": reset,
            "deadline": deadline,
        }
        dfd = _directory(env, create=True)
        try:
            return _write_attestation(dfd, session_id + ".json", record)
        finally:
            os.close(dfd)
    except (OSError, ValueError, TypeError, AttributeError):
        return False


def revoke_evidence(env, session_id):
    try:
        if not _SESSION.fullmatch(session_id):
            return False
        dfd = _directory(env)
        try:
            info = os.stat(session_id + ".json", dir_fd=dfd, follow_symlinks=False)
            if not stat.S_ISREG(info.st_mode) or info.st_uid != os.geteuid() or info.st_nlink != 1:
                return False
            os.unlink(session_id + ".json", dir_fd=dfd)
            return True
        finally:
            os.close(dfd)
    except (OSError, TypeError):
        return False


def _valid_record(record, env, now):
    observed, reset = record["observed"], record["reset"]
    if record["plan"] not in ("Pro", "Max", "Ultra"):
        return False
    if not all(isinstance(x, int) and not isinstance(x, bool) for x in (observed, reset, now)):
        return False
    if not 0 <= now - observed <= 300 or now > reset + 60:
        return False
    if not observed < reset <= observed + 18000:
        return False
    account = record["account"]
    return (
        isinstance(account, str)
        and re.fullmatch(r"[0-9a-f]{64}", account) is not None
        and _auth(env, record["plan"]) == account
    )


def quota_evidence(host=None, session_id=None, env=None, now=None) -> object:
    """Read an exact-session attestation and recheck first-party authentication."""
    if host != "claude" or not isinstance(session_id, str) or not _SESSION.fullmatch(session_id):
        return None
    try:
        dfd = _directory(env)
        try:
            fd = os.open(
                session_id + ".json", os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=dfd
            )
            with os.fdopen(fd, "r", encoding="utf-8") as stream:
                info = os.fstat(stream.fileno())
                if (
                    not stat.S_ISREG(info.st_mode)
                    or info.st_uid != os.geteuid()
                    or info.st_nlink != 1
                    or info.st_mode & 0o077
                    or info.st_size > 4096
                ):
                    return None
                record = json.load(stream)
        finally:
            os.close(dfd)
        if not _valid_record(record, env, now):
            return None
        observed, reset, account = record["observed"], record["reset"], record["account"]
        result = {
            "session_id": session_id,
            "verified": True,
            "account_type": "personal",
            "window_type": "personal",
            "source": "claude-owner-attestation",
            "account_id": account,
            "window_account_id": account,
            "window_id": "five-hour-series",
            "observed_at": observed,
            "expires_at": reset + 60,
            "reset_at": reset,
            "window_hours": 5,
            "first_window_at": reset - 18000,
        }
        deadline = record.get("deadline")
        if (isinstance(deadline, int) and not isinstance(deadline, bool)
                and isinstance(now, int) and deadline > now):
            result["session_deadline"] = {
                "host": host,
                "session_id": session_id,
                "deadline": deadline,
                "observed_at": observed,
            }
        return result
    except (OSError, ValueError, TypeError, KeyError, AttributeError):
        return None


def matches_event(event, evidence):
    """Corroborate the observed five-hour message without trusting it as evidence."""
    if not isinstance(event, dict) or not isinstance(evidence, dict):
        return False
    if (
        event.get("hook_event_name") != "StopFailure"
        or event.get("error") != "rate_limit"
        or event.get("session_id") != evidence.get("session_id")
    ):
        return False
    text = event.get("last_assistant_message")
    if not isinstance(text, str):
        return False
    match = re.fullmatch(
        r"You've hit your 5-hour limit · resets (\d{1,2})(?::(\d{2}))?(am|pm) "
        r"\(([^()]+)\)(?: · progress saved)?",
        text,
    )
    if not match:
        return False
    try:
        hour, minute, suffix, zone = match.groups()
        local = datetime.fromtimestamp(evidence["reset_at"], UTC).astimezone(ZoneInfo(zone))
        return (
            int(hour) == (local.hour % 12 or 12)
            and int(minute or "0") == local.minute
            and suffix == ("am" if local.hour < 12 else "pm")
        )
    except (ValueError, TypeError, KeyError, OSError, OverflowError, ZoneInfoNotFoundError):
        return False


def state_dir(env: Mapping[str, str]) -> str:
    """`${XDG_STATE_HOME:-$HOME/.local/state}/ai-kit/session-wake` (D-05)."""
    home = env.get("HOME", "")
    base = env.get("XDG_STATE_HOME") or os.path.join(home, ".local", "state")
    if os.path.isabs(home) and os.path.isabs(base):
        home = os.path.normpath(home)
        base = os.path.normpath(base)
        if os.path.commonpath((home, base)) == home:
            base = os.path.join(os.path.realpath(home), os.path.relpath(base, home))
    return os.path.join(base, "ai-kit", "session-wake")


def eligible(evidence: object, now: int) -> bool:
    """Accept only a fresh, verified personal account and its matching window."""
    if not isinstance(evidence, dict) or not isinstance(now, int) or isinstance(now, bool):
        return False
    observed = evidence.get("observed_at")
    expires = evidence.get("expires_at")
    account = evidence.get("account_id")
    return (
        evidence.get("verified") is True
        and evidence.get("account_type") == "personal"
        and evidence.get("window_type") == "personal"
        and all(
            isinstance(evidence.get(k), str) and bool(evidence[k].strip())
            for k in ("source", "account_id", "window_id")
        )
        and evidence.get("window_account_id") == account
        and isinstance(observed, int)
        and not isinstance(observed, bool)
        and isinstance(expires, int)
        and not isinstance(expires, bool)
        and 0 <= now - observed <= 300
        and now <= expires
    )
