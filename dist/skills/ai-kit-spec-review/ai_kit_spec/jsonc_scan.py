"""Offset-preserving JSONC scanning for standalone consumers."""

KIND_CODE = "code"
KIND_STRING = "string"
KIND_COMMENT = "comment"


def _classify_in_string(text, kinds, i, mode):
    c = text[i]
    kinds[i] = KIND_STRING
    if mode["escaped"]:
        mode["escaped"] = False
        return i + 1
    if c == "\\":
        mode["escaped"] = True
    elif c == '"':
        mode["in_string"] = False
    return i + 1


def _classify_in_line(text, kinds, i, mode):
    kinds[i] = KIND_COMMENT
    if text[i] == "\n":
        mode["in_line"] = False
    return i + 1


def _classify_in_block(text, kinds, i, n, mode):
    kinds[i] = KIND_COMMENT
    if text[i] == "*" and i + 1 < n and text[i + 1] == "/":
        kinds[i + 1] = KIND_COMMENT
        mode["in_block"] = False
        return i + 2
    return i + 1


def _classify_in_code(text, kinds, i, n, mode):
    c = text[i]
    if c == "/" and i + 1 < n and text[i + 1] == "/":
        kinds[i] = KIND_COMMENT
        kinds[i + 1] = KIND_COMMENT
        mode["in_line"] = True
        return i + 2
    if c == "/" and i + 1 < n and text[i + 1] == "*":
        kinds[i] = KIND_COMMENT
        kinds[i + 1] = KIND_COMMENT
        mode["in_block"] = True
        return i + 2
    if c == '"':
        kinds[i] = KIND_STRING
        mode["in_string"] = True
        return i + 1
    kinds[i] = KIND_CODE
    return i + 1


def _classify_step(text, kinds, i, n, mode):
    """Single-character JSONC scanner step; mutates ``mode`` and ``kinds``."""
    if mode["in_string"] or mode["escaped"]:
        return _classify_in_string(text, kinds, i, mode)
    if mode["in_line"]:
        return _classify_in_line(text, kinds, i, mode)
    if mode["in_block"]:
        return _classify_in_block(text, kinds, i, n, mode)
    return _classify_in_code(text, kinds, i, n, mode)


def _classify(text: str) -> list[str]:
    """Classify every character from offset 0 (neutral seed)."""
    n = len(text)
    kinds = [KIND_CODE] * n
    mode = {
        "in_string": False,
        "escaped": False,
        "in_line": False,
        "in_block": False,
    }
    i = 0
    while i < n:
        i = _classify_step(text, kinds, i, n, mode)
    return kinds


def clean_jsonc(text: str) -> str:
    """Mask comments and trailing commas without changing character offsets."""
    kinds = _classify(text)
    chars = list(text)
    i = 0
    while i < len(text):
        if kinds[i] != KIND_COMMENT:
            i += 1
            continue
        if text.startswith("/*", i):
            end = text.find("*/", i + 2)
            if end == -1:
                break
            end += 2
        else:
            end = text.find("\n", i)
            if end == -1:
                end = len(text)
        while i < end:
            if text[i] not in "\r\n":
                chars[i] = " "
            i += 1
        if i < len(text) and text[i] == "\n":
            i += 1
    return strip_trailing_commas("".join(chars))


def strip_jsonc_comments(text: str) -> str:
    """Replace comment characters with spaces; leave strings and code intact."""
    kinds = _classify(text)
    chars = list(text)
    for i, kind in enumerate(kinds):
        if kind == KIND_COMMENT and text[i] != "\n":
            chars[i] = " "
    return "".join(chars)


def strip_trailing_commas(text: str) -> str:
    """Replace trailing commas before ``}`` or ``]`` with a space."""
    kinds = _classify(text)
    # String characters count as the next token, so `["a", "b"]` keeps its comma.
    tokens = [i for i, kind in enumerate(kinds) if kind != KIND_COMMENT and not text[i].isspace()]
    chars = list(text)
    for pos, i in enumerate(tokens):
        if kinds[i] != KIND_CODE or text[i] != ",":
            continue
        if pos + 1 >= len(tokens):
            continue
        nxt = tokens[pos + 1]
        if kinds[nxt] == KIND_CODE and text[nxt] in "}]":
            chars[i] = " "
    return "".join(chars)
