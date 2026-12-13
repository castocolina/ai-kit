#!/usr/bin/env python3
"""Confirm generated CI include wiring. Does not run project commands."""
import pathlib
import sys

here = pathlib.Path(__file__).resolve()
root = here.parents[1] if here.parent.name == "scripts" else here.parents[2]
include = root / ".aikit" / "ci.mk"
text = include.read_text(encoding="utf-8") if include.is_file() else ""
text = "\n" + text
missing = [name for name in ("\nvalidate:", "\ntest:", "\narch-test:") if name not in text]
if missing:
    print("CI include missing: " + ", ".join(missing), file=sys.stderr)
    sys.exit(1)
print("ci wiring present")
