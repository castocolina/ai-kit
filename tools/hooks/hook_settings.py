"""Layered `[hooks]` settings for the dispatcher (Phase 49 D-01, D-02, D-03).

Stdlib `tomllib` only. A copy of the path and project-over-user rule in
`ai_kit_spec.config_io`; tools/ does not import that package. Missing files
are empty. A malformed file, or a project file whose real path leaves
`.aikit/`, fails open: built-in defaults, and nothing is written. A project
file is untrusted data: a project alone never authorizes a command.
"""

import os
import re
import stat
import tempfile

try:
    import tomllib
except ModuleNotFoundError:  # pragma: no cover - Python 3.11+ ships tomllib
    tomllib = None  # type: ignore[assignment]

# Dotted keys and inline tables. The line splicer only edits a [hooks.enabled] header.
_DOTTED_ENABLED = re.compile(
    r"""(?:^|\.)\s*["']?hooks["']?\s*\.\s*["']?enabled["']?\b"""
)
_INLINE_ENABLED = re.compile(r"""\b["']?hooks["']?\s*=\s*\{[^}\n]*\benabled\b""")

# Registry defaults (D-03). The guard is off until a settings opt-in.
BUILTIN_DEFAULTS = {
    "session-briefing": True,
    "tool-advisor": True,
    "tool-reminder": True,
    "decision-probe": False,
    "precompact": False,
    "session-wake": False,
    "wake-capture": False,
    "guard": False,
}


def user_config_path(env):
    """`${XDG_CONFIG_HOME:-$HOME/.config}/ai-kit/config.toml`.

    Absolute `XDG_CONFIG_HOME` wins after surrounding whitespace is removed.
    A relative or blank one is ignored. HOME comes from `env` only. No absolute
    home returns "".
    """
    env = env or {}
    xdg = env.get("XDG_CONFIG_HOME", "").strip()
    if os.path.isabs(xdg):
        base = os.path.join(xdg, "ai-kit")
    else:
        home = env.get("HOME", "")
        if not os.path.isabs(home):
            return ""
        base = os.path.join(home, ".config", "ai-kit")
    return os.path.join(base, "config.toml")


def project_config_path(cwd):
    """`{cwd}/.aikit/config.toml`."""
    return os.path.join(cwd or "", ".aikit", "config.toml")


def _read_table(path):
    """The parsed document, or None when the file is missing or unusable.

    None means fail open. A missing file is the empty document, returned as {}.
    """
    if tomllib is None or not path:
        return None
    try:
        with open(path, "rb") as handle:
            raw = handle.read()
    except FileNotFoundError:
        return {}
    except OSError:
        return None
    if not raw.strip():
        return {}
    try:
        doc = tomllib.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, tomllib.TOMLDecodeError):
        return None
    return doc if isinstance(doc, dict) else None


def _hooks_table(doc):
    """The `[hooks]` table, or {} when that key is absent or not a table."""
    if not isinstance(doc, dict):
        return {}
    hooks = doc.get("hooks")
    return hooks if isinstance(hooks, dict) else {}


def project_config_trusted(path):
    """False when the project file's real path leaves its own `.aikit/` directory.

    A symlink (the file, or `.aikit/` itself) that resolves elsewhere is ignored.
    The user file is never trusted through a project path.
    """
    if not path:
        return True
    if os.path.islink(os.path.dirname(path)):
        return False
    if not os.path.lexists(path):
        return True
    folder = os.path.realpath(os.path.dirname(path))
    real = os.path.realpath(path)
    if os.path.basename(folder) != ".aikit":
        return False
    return os.path.dirname(real) == folder


def _merge_hooks(base, over):
    """Per key, including `enabled`: project booleans replace user booleans, other keys stay."""
    merged = dict(base)
    for key, value in over.items():
        if key == "enabled" and isinstance(value, dict):
            prior = merged.get("enabled")
            merged["enabled"] = {**(prior if isinstance(prior, dict) else {}), **value}
        else:
            merged[key] = value
    return merged


def layered_hooks(cwd, env):
    """`[hooks]`, project keys over user keys. Unusable layers contribute nothing."""
    user = _read_table(user_config_path(env))
    project_path = project_config_path(cwd)
    project = (
        _read_table(project_path)
        if cwd != os.devnull and project_config_trusted(project_path)
        else {}
    )
    if user is None or project is None:
        return {}
    return _merge_hooks(_hooks_table(user), _hooks_table(project))


def personal_hooks(env):
    """Read only personal hook settings, never project authorization."""
    return _hooks_table(_read_table(user_config_path(env)))


def personal_enabled(hook_id, env):
    """Require an affirmative personal setting."""
    return _bool_at(personal_hooks(env), hook_id) is True


def project_hooks(cwd):
    """Read a trusted project hooks table as data."""
    path = project_config_path(cwd)
    return _hooks_table(_read_table(path)) if project_config_trusted(path) else {}


def _bool_at(table, key):
    """A boolean stored flat or under `enabled`, else None (unknown shapes ignored)."""
    flags = table.get("enabled")
    if isinstance(flags, dict) and isinstance(flags.get(key), bool):
        return flags[key]
    value = table.get(key)
    return value if isinstance(value, bool) else None


def enabled(hook_id, default=None, cwd=None, env=None):
    """Whether `hook_id` is on. An explicit boolean wins; otherwise the built-in default.

    `default` is the registry row's default when the caller has one. With no
    `cwd` the project layer is the process cwd. `env` defaults to `os.environ`.
    """
    table = layered_hooks(os.getcwd() if cwd is None else cwd, os.environ if env is None else env)
    value = _bool_at(table, hook_id)
    if value is not None:
        return value
    # A caller that passed default= chose it. Otherwise the built-in applies,
    # and an unknown id stays on.
    if default is None:
        return BUILTIN_DEFAULTS.get(hook_id, True)
    return default


def _dump_bool(value):
    return "true" if value else "false"


def _toml_key(hook_id):
    """A bare key for a registry id; anything else is quoted."""
    bare = hook_id.replace("-", "").replace("_", "")
    return hook_id if bare.isalnum() else '"' + hook_id + '"'


def _enabled_span(lines):
    """Line indexes of `[hooks.enabled]`: (header, end). end is the next table or the file end.

    None when that table is absent. An inline or dotted `hooks.enabled` assignment is
    not a table this writer can edit without rewriting other bytes, so it raises.
    """
    header = None
    in_hooks = False
    for index, line in enumerate(lines):
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if stripped.startswith("[") and stripped.endswith("]"):
            in_hooks = stripped == "[hooks]" or stripped.startswith("[hooks.")
            if stripped == "[hooks.enabled]":
                header = index
                break
            continue
        if in_hooks and (_DOTTED_ENABLED.search(stripped) or _INLINE_ENABLED.search(stripped)):
            raise ValueError(
                "hooks.enabled is an inline or dotted key; rewrite it as a [hooks.enabled] table"
            )
    if header is None:
        return None
    end = len(lines)
    for index in range(header + 1, len(lines)):
        stripped = lines[index].strip()
        if stripped.startswith("[") and stripped.endswith("]"):
            return header, index
    return header, end


def _splice_enabled(text, hook_id, value):
    """Set `[hooks].enabled.<hook_id>` and leave every other line untouched.

    An existing assignment of that key is replaced in place. A missing
    `[hooks.enabled]` table is appended.
    """
    key = _toml_key(hook_id)
    dumped = _dump_bool(value)
    lines = text.splitlines(keepends=True)
    span = _enabled_span(lines)
    if span is None:
        gap = "" if not text else "\n"
        suffix = "" if (not text or text.endswith("\n")) else "\n"
        return f"{text}{suffix}{gap}[hooks.enabled]\n{key} = {dumped}\n"
    _header, end = span
    for index in range(span[0] + 1, end):
        stripped = lines[index].lstrip()
        if stripped.startswith(key + " =") or stripped.startswith(key + "="):
            indent = lines[index][: len(lines[index]) - len(stripped)]
            nl = "\r\n" if lines[index].endswith("\r\n") else "\n"
            lines[index] = f"{indent}{key} = {dumped}{nl}"
            return "".join(lines)
    lines.insert(end, f"{key} = {dumped}\n")
    return "".join(lines)


def _atomic_write(path, text):
    """Write `text` via a sibling temp file. A new file is mode 0o600."""
    if tomllib is not None:
        tomllib.loads(text)
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    target = os.path.realpath(path)
    dirname = os.path.dirname(target) or "."
    mode = stat.S_IMODE(os.stat(target).st_mode) if os.path.isfile(target) else 0o600
    fd, tmp = tempfile.mkstemp(dir=dirname, suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(text)
            handle.flush()
            os.fsync(handle.fileno())
        os.chmod(tmp, mode)
        os.replace(tmp, target)
    except OSError:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise
    try:
        dir_fd = os.open(dirname, os.O_RDONLY)
        try:
            os.fsync(dir_fd)
        finally:
            os.close(dir_fd)
    except OSError:
        pass


def write_enabled(path, hook_id, value):
    """Set one `[hooks].enabled` boolean. A missing file is created.

    Returns False, writing nothing, when the existing file is malformed or not
    a regular file inside its own directory (a link that leaves the folder).
    """
    if (not isinstance(value, bool) or not hook_id or os.path.islink(path)
            or (os.path.basename(os.path.dirname(path)) == '.aikit'
                and not project_config_trusted(path))):
        return False
    if os.path.lexists(path) and os.path.dirname(os.path.realpath(path)) != os.path.realpath(
        os.path.dirname(path)
    ):
        return False
    try:
        with open(path, encoding="utf-8") as handle:
            text = handle.read()
    except FileNotFoundError:
        text = ""
    except (OSError, UnicodeDecodeError):
        return False
    parsed = _read_table(path) if text.strip() else {}
    if parsed is None:
        return False
    try:
        new_text = _splice_enabled(text, hook_id, value)
        _atomic_write(path, new_text)
    except (OSError, ValueError):
        return False
    return True
