#!/usr/bin/env python3
"""Validate and restore the existing injection for a same-task fix round."""

import json
import sys


def safe_string(value):
    return isinstance(value, str) and not any(ord(c) < 32 or ord(c) == 127 for c in value)


def main():
    usage = "usage: reuse-fix-injection.py <path> <present> <last> <scalars>"
    if sys.argv[1:] == ["--help"]:
        print(usage)
        return
    if len(sys.argv) != 5:
        sys.exit(usage)
    path, present, last, scalars = sys.argv[1:]
    try:
        with open(path, encoding="utf-8") as f:
            inj = json.load(f)
        mode, key, runtime, model = (inj[n] for n in ("mode", "key", "runtime", "model"))
        if not present or mode not in ("native", "external_cli"):
            raise ValueError("invalid mode, fields, or last dispatched key")
        if not safe_string(key) or not safe_string(last) or key != last:
            raise ValueError("invalid mode, fields, or last dispatched key")
        if (runtime is not None and not safe_string(runtime)) or not safe_string(model):
            raise ValueError("invalid mode, fields, or last dispatched key")
        if mode == "external_cli" and not all(
            value and value.strip() for value in (key, runtime, model)
        ):
            raise ValueError("invalid mode, fields, or last dispatched key")
        for name in ("effort", "service_tier", "pool", "fallback"):
            value = inj.get(name)
            if value is not None and not safe_string(value):
                raise ValueError(f"invalid {name}")
        if "ladder_keys" in inj and (
            not isinstance(inj["ladder_keys"], list)
            or not all(safe_string(item) for item in inj["ladder_keys"])
        ):
            raise ValueError("invalid ladder_keys")
        lines = f"INJECTION_MODE={mode}\nINJECTION_KEY={key}\nINJECTION_RUNTIME={runtime or ''}\n"
        with open(scalars, "a", encoding="utf-8") as f:
            f.write(lines)
    except (OSError, ValueError, TypeError, KeyError) as e:
        sys.exit(f"ERROR: cannot reuse task injection at {path}: {e} -- STOP and tell the owner")
    print(lines, end="")


if __name__ == "__main__":
    main()
