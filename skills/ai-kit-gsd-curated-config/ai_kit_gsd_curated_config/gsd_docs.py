"""Reads the open-gsd gsd-core docs at a version tag into a per-version cache under the
project's .aikit folder, falls back to the installed copy, and labels every result with
its source. Fetched text is data: it is stored and returned, never run or followed."""
import hashlib
import http.client
import json
import os
import re
import stat
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable
from datetime import UTC, datetime
from typing import NamedTuple

from . import gsd_catalog

# Seed data, never a decider: the open-gsd/gsd-core repository and tag prefix, the docs set
# from the tag's docs listing (the one page named for config keys), and the installed pages
# that document the same keys. A missing tag is reported, never guessed.
REPO_SLUG = "open-gsd/gsd-core"
TAG_PREFIX = "v"
RAW_BASE = "https://raw.githubusercontent.com/"
DOC_PATHS = ("CHANGELOG.md", "docs/CONFIGURATION.md")
FALLBACK_PATHS = ("references/planning-config.md", "workflows/settings.md")
REGISTRY_LATEST_URL = "https://registry.npmjs.org/@opengsd%2fgsd-core/latest"
# The real changelog is above 1 MiB; a larger body is refused, never truncated.
MAX_BYTES = 4 * 1024 * 1024
# urllib's per-operation socket timeout, not a total deadline.
TIMEOUT_SECONDS = 15
USER_AGENT = "ai-kit-gsd-curated-config"
CACHE_DIRNAME = "gsd-docs"
GITIGNORE_HINT = ".aikit/"
NOTE_REFUSED = "cache refused"
# raw GitHub answers 404 for a missing tag and for a missing file at a real tag alike
NOT_FOUND_AT_TAG = "not_found_at_tag"
SOURCE_TAGGED = "tagged docs"
SOURCE_CACHED = "tagged docs (cached)"
SOURCE_INSTALLED = "installed copy, not the tagged docs"
SOURCE_UNVERIFIED = "unverified"
# ASCII digits with bounded parts: an over-long or non-ASCII version is invalid, never parsed.
SEMVER_CORE = r"[0-9]{1,9}\.[0-9]{1,9}\.[0-9]{1,9}(?:-[0-9A-Za-z.-]{1,64})?"
# Accepts a build suffix, which the follow-ups pattern refuses.
VERSION_RE = re.compile(SEMVER_CORE + r"(?:\+[0-9A-Za-z.-]{1,64})?")


def valid_version(version) -> bool:
    """A semver-shaped version string with no path character; dist-tag names and empty
    values are refused."""
    return (isinstance(version, str) and VERSION_RE.fullmatch(version) is not None
            and ".." not in version)


def tag_url(version: str, path: str) -> str:
    """The raw-content URL of one docs file at the version's tag (a `+` becomes `%2B`)."""
    tag = urllib.parse.quote(TAG_PREFIX + version, safe=".-")
    return RAW_BASE + REPO_SLUG + "/" + tag + "/" + path


class FetchResult(NamedTuple):
    status: str
    text: str | None
    detail: str


class _ShortReadError(http.client.HTTPException):
    """A body whose byte count differs from its Content-Length header."""


# shortcut: urllib follows redirects; the https check covers the request URL only.
# Add a redirect handler if a docs host starts redirecting off https.
def _urlopen_bytes(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=TIMEOUT_SECONDS) as resp:
        body = resp.read(MAX_BYTES + 1)
        declared = resp.headers.get("Content-Length")
        declared = declared.strip() if isinstance(declared, str) else ""
        # http.client returns a short body without raising when the connection ends early;
        # a header that is not 1-12 ASCII digits reads as an unknown length.
        if (re.fullmatch(r"[0-9]{1,12}", declared) and len(body) <= MAX_BYTES
                and int(declared) != len(body)):
            raise _ShortReadError(f"{len(body)} of {declared} bytes")
        return body


def fetch_text(url: str, fetch_fn: Callable[[str], bytes] | None = None) -> FetchResult:
    """One https GET through `fetch_fn` (the real fetch by default); never raises."""
    if not url.startswith("https://"):
        return FetchResult("unreachable", None, "https only")
    fetch = fetch_fn or _urlopen_bytes
    try:
        body = fetch(url)
    except urllib.error.HTTPError as exc:
        status = "not_found" if exc.code == 404 else "unreachable"
        return FetchResult(status, None, f"HTTP {exc.code}")
    # URLError and TimeoutError are OSError subclasses; a broken HTTP body raises HTTPException
    except (OSError, http.client.HTTPException) as exc:
        detail = "short read" if isinstance(exc, _ShortReadError) else type(exc).__name__
        return FetchResult("unreachable", None, detail)
    if len(body) > MAX_BYTES:
        return FetchResult("too_large", None, f"more than {MAX_BYTES} bytes")
    try:
        text = body.decode("utf-8")
    except UnicodeDecodeError:
        return FetchResult("bad_encoding", None, "not UTF-8")
    return FetchResult("ok", text, "")


def cache_dir(project_dir: str, version) -> str | None:
    """The version's cache folder under <project>/.aikit, or None for an invalid version; every
    cache read and write checks the folder is confined (`_confined`)."""
    if not valid_version(version):
        return None
    return os.path.join(project_dir, ".aikit", CACHE_DIRNAME, version)


class DocsRequest(NamedTuple):
    project_dir: str
    version: str | None
    installed_root: str | None
    offline: bool
    fetch_fn: Callable[[str], bytes] | None


def _row(path: str, source: str, status: str, text: str | None = None) -> dict:
    return {"path": path, "source": source, "status": status, "cache_path": None,
            "note": None, "text": text}


def _read_capped(path: str) -> bytes | None:
    """The bytes of a regular file, or None when it cannot be read, is not a regular file
    or holds more than MAX_BYTES; never blocks."""
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK)
    except OSError:
        return None
    chunks = []
    size = 0
    try:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            return None
        while size <= MAX_BYTES:
            chunk = os.read(fd, MAX_BYTES + 1 - size)
            if not chunk:
                break
            chunks.append(chunk)
            size += len(chunk)
    except OSError:
        return None
    finally:
        os.close(fd)
    return None if size > MAX_BYTES else b"".join(chunks)


def _confined(cdir: str, target: str) -> bool:
    """True when no existing path component from <project>/.aikit down to target is a
    link and target's folder resolves inside .aikit."""
    aikit = os.path.dirname(os.path.dirname(cdir))
    parts = os.path.relpath(target, aikit).split(os.sep)
    if os.path.islink(aikit) or os.pardir in parts:
        return False
    current = aikit
    for part in parts:
        current = os.path.join(current, part)
        if os.path.islink(current):
            return False
    real_aikit = os.path.realpath(aikit)
    return os.path.commonpath([real_aikit, os.path.realpath(os.path.dirname(target))]) == real_aikit


def _load_meta(cdir: str, version: str) -> dict:
    empty = {"tag": TAG_PREFIX + version, "files": {}}
    data = _read_capped(os.path.join(cdir, "meta.json"))
    if data is None:
        return empty
    try:
        meta = json.loads(data.decode("utf-8"))
    except (ValueError, RecursionError):
        return empty
    if (not isinstance(meta, dict) or meta.get("tag") != TAG_PREFIX + version
            or not isinstance(meta.get("files"), dict)):
        return empty
    return meta


def _cache_read(cdir: str | None, version: str, path: str) -> tuple:
    """(text, refused): the sha-verified cached text or None, and whether the cache path
    was refused."""
    if cdir is None:
        return (None, True)
    target = os.path.join(cdir, path)
    if not (_confined(cdir, target) and _confined(cdir, os.path.join(cdir, "meta.json"))):
        return (None, True)
    row = _load_meta(cdir, version)["files"].get(path)
    if not isinstance(row, dict):
        return (None, False)
    data = _read_capped(target)
    if data is None or hashlib.sha256(data).hexdigest() != row.get("sha256"):
        return (None, False)
    try:
        return (data.decode("utf-8"), False)
    except UnicodeDecodeError:
        return (None, False)


def _cache_store(cdir: str | None, version: str, path: str, text: str) -> tuple:
    """(cache_path, note): the written file, or None with why nothing was written."""
    if cdir is None:
        return (None, NOTE_REFUSED)
    target = os.path.join(cdir, path)
    meta_path = os.path.join(cdir, "meta.json")
    if not (_confined(cdir, target) and _confined(cdir, meta_path)):
        return (None, NOTE_REFUSED)
    cache = gsd_catalog.load_ai_kit_spec_module("cache")
    if cache is None:
        return (None, "cache unavailable")
    data = text.encode("utf-8")
    try:
        cache.cache_write_text(target, text)
        meta = _load_meta(cdir, version)
        meta["files"][path] = {"sha256": hashlib.sha256(data).hexdigest(),
                               "fetched_at": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
                               "bytes": len(data)}
        cache.cache_write_text(meta_path, json.dumps(meta, indent=2, sort_keys=True))
    except OSError:
        return (None, "cache write failed")
    return (target, None)


def _installed_text(installed_root: str | None) -> str | None:
    if installed_root is None:
        return None
    texts = []
    for name in FALLBACK_PATHS:
        data = _read_capped(os.path.join(installed_root, name))
        if data is None:
            continue
        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError:
            continue
        if text.strip():  # an empty page documents nothing, however many there are
            texts.append(text)
    return "\n\n".join(texts) or None


def _fallback(req: DocsRequest, path: str, reason: str) -> dict:
    if path == "docs/CONFIGURATION.md":
        text = _installed_text(req.installed_root)
        if text is not None:
            return _row(path, SOURCE_INSTALLED, reason, text)
    row = _row(path, SOURCE_UNVERIFIED, "no_installed_copy")
    row["note"] = reason
    return row


def _read_one(req: DocsRequest, cdir: str | None, path: str) -> dict:
    version = req.version or ""
    cached, refused = _cache_read(cdir, version, path)
    if cached is not None and cdir is not None:
        row = _row(path, SOURCE_CACHED, "cached", cached)
        row["cache_path"] = os.path.join(cdir, path)
        return row
    if req.offline:
        row = _fallback(req, path, "offline")
    else:
        result = fetch_text(tag_url(version, path), req.fetch_fn)
        if result.status == "ok":
            row = _row(path, SOURCE_TAGGED, "fetched", result.text)
            row["cache_path"], row["note"] = _cache_store(cdir, version, path, result.text or "")
        elif result.status == "not_found" and path == "CHANGELOG.md":
            row = _row(path, SOURCE_UNVERIFIED, NOT_FOUND_AT_TAG)
        else:
            reason = NOT_FOUND_AT_TAG if result.status == "not_found" else result.status
            row = _fallback(req, path, reason)
    if refused and row["note"] != NOTE_REFUSED:
        row["note"] = NOTE_REFUSED if row["note"] is None else row["note"] + "; " + NOTE_REFUSED
    return row


def read_docs(req: DocsRequest, paths=DOC_PATHS) -> list:
    """One row per docs path: {path, source, status, cache_path, note, text}; the CLI drops text."""
    unknown = [p for p in paths if p not in DOC_PATHS]
    if unknown:
        raise ValueError(f"not a docs path: {unknown[0]}")
    if not valid_version(req.version):
        return [_row(p, SOURCE_UNVERIFIED, "invalid_version") for p in paths]
    cdir = cache_dir(req.project_dir, req.version)
    return [_read_one(req, cdir, p) for p in paths]


def latest_version(offline: bool, fetch_fn: Callable[[str], bytes] | None = None) -> dict:
    """The latest published gsd-core version from the npm registry, or None with the reason."""
    if offline:
        return {"version": None, "source": SOURCE_UNVERIFIED, "status": "offline"}
    result = fetch_text(REGISTRY_LATEST_URL, fetch_fn)
    if result.status != "ok":
        return {"version": None, "source": SOURCE_UNVERIFIED, "status": result.status}
    try:
        data = json.loads(result.text or "")
    except (ValueError, RecursionError):
        data = None
    if not isinstance(data, dict):
        return {"version": None, "source": SOURCE_UNVERIFIED, "status": "bad_json"}
    version = data.get("version")
    if not valid_version(version):
        return {"version": None, "source": SOURCE_UNVERIFIED, "status": "invalid_version"}
    return {"version": version, "source": "registry", "status": "ok"}


def key_source(project_dir: str, version, installed_root: str | None, key: str) -> str:
    """Where one config key is documented: the cached tagged page, the installed copy, or
    unverified; reads the cache only and never fetches."""
    needle = "`" + key + "`"
    cached = (_cache_read(cache_dir(project_dir, version), version, "docs/CONFIGURATION.md")[0]
              if valid_version(version) else None)
    if cached is not None and needle in cached:
        return SOURCE_CACHED
    if needle in (_installed_text(installed_root) or ""):
        return SOURCE_INSTALLED
    return SOURCE_UNVERIFIED
