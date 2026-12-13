#!/usr/bin/env python3
"""Build a manifest-owned distribution without overwriting unowned files.

The provisional manifest has a ``skills`` list of source-relative skill roots
and a ``vendors`` list of {source, destination} mappings. Vendor sources may
be files or directories; destinations are relative to the output directory.
"""
import argparse
import hashlib
import json
import os
import shutil
import stat
import sys
import tempfile
from pathlib import Path, PurePosixPath

RECORD = ".dist-manifest.json"
EXCLUDED = {"evals", "tests", "test", "__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache"}
ROOT = Path(__file__).resolve().parents[1]


def relative(value):
    if not isinstance(value, str) or not value or "\\" in value:
        raise ValueError(f"invalid path: {value!r}")
    path = PurePosixPath(value)
    if path.is_absolute() or any(part in (".", "..") for part in value.split("/")):
        raise ValueError(f"unsafe path: {value}")
    return path


def no_symlink_parents(path):
    for parent in (path, *path.parents):
        if parent.is_symlink():
            raise ValueError(f"symlinked output path: {parent}")


def source_path(root, name):
    path = root.joinpath(*relative(name).parts)
    try:
        resolved = path.resolve(strict=True)
    except (OSError, RuntimeError) as exc:
        raise ValueError(f"invalid source path: {name}") from exc
    if not resolved.is_relative_to(root):
        raise ValueError(f"source escapes root: {name}")
    return resolved


def collect(root, manifest):
    entries = {}
    directories = set()

    def add(source, destination, ancestry=()):
        try:
            resolved = source.resolve(strict=True)
        except (OSError, RuntimeError) as exc:
            raise ValueError(f"invalid source: {source}") from exc
        if not resolved.is_relative_to(root):
            raise ValueError(f"source escapes root: {source}")
        if resolved in ancestry:
            raise ValueError(f"cyclic source: {source}")
        if resolved.is_dir():
            if destination in entries:
                raise ValueError(f"destination collision: {destination}")
            directories.add(destination)
            for child in sorted(resolved.iterdir(), key=lambda item: item.name):
                if child.name in EXCLUDED or child.suffix in {".pyc", ".pyo"}:
                    continue
                add(child, destination / child.name, (*ancestry, resolved))
        elif resolved.is_file():
            if destination in entries or destination in directories:
                raise ValueError(f"destination collision: {destination}")
            entries[destination] = (resolved.read_bytes(), stat.S_IMODE(resolved.stat().st_mode))
        else:
            raise ValueError(f"unsupported source type: {source}")

    skills = manifest.get("skills")
    vendors = manifest.get("vendors", [])
    if not isinstance(skills, list) or not isinstance(vendors, list):
        raise ValueError("invalid manifest")
    names = set()
    for item in skills:
        path = relative(item)
        name = path.name
        if name in names or name in {"_shared", RECORD}:
            raise ValueError(f"duplicate or reserved skill: {name}")
        names.add(name)
        source = source_path(root, item)
        if not source.is_dir() or not (source / "SKILL.md").is_file():
            raise ValueError(f"not a skill: {item}")
        add(source, PurePosixPath(name))
    for item in vendors:
        if not isinstance(item, dict) or set(item) != {"source", "destination"}:
            raise ValueError("invalid vendor mapping")
        dest = relative(item["destination"])
        if dest.parts[0] not in names or len(dest.parts) < 2:
            raise ValueError(f"invalid vendor destination: {dest}")
        add(source_path(root, item["source"]), dest)
    for path in entries:
        if any(parent in entries for parent in path.parents):
            raise ValueError(f"destination collision: {path}")
        directories.update(parent for parent in path.parents if str(parent) != ".")
    if any(directory in entries for directory in directories):
        raise ValueError("file and directory destination collision")
    return entries, directories


def snapshot(root):
    result = {}
    if not root.exists():
        return result
    if not root.is_dir() or root.is_symlink():
        raise ValueError(f"invalid output: {root}")
    for path in sorted(root.rglob("*")):
        name = path.relative_to(root).as_posix()
        if path.is_symlink():
            result[name] = {"type": "symlink", "target": os.readlink(path)}
        elif path.is_dir():
            result[name] = {"type": "directory", "mode": stat.S_IMODE(path.stat().st_mode)}
        elif path.is_file():
            result[name] = {"type": "file", "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                            "mode": stat.S_IMODE(path.stat().st_mode)}
        else:
            result[name] = {"type": "special"}
    return result


def materialize(path, entries, directories):
    for directory in sorted(directories, key=lambda p: (len(p.parts), str(p))):
        target = path / str(directory)
        target.mkdir(parents=True, exist_ok=True)
        target.chmod(0o755)
    for dest, (data, mode) in sorted(entries.items()):
        target = path / str(dest)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        target.chmod(mode)
    record = json.dumps(snapshot(path), indent=2, sort_keys=True) + "\n"
    (path / RECORD).write_text(record, encoding="utf-8")
    (path / RECORD).chmod(0o644)


def differences(expected, actual):
    return sorted(
        name for name in expected.keys() | actual.keys() if expected.get(name) != actual.get(name)
    )


def validate_owned(output):
    actual = snapshot(output)
    if not actual:
        return
    record_path = output / RECORD
    if not record_path.is_file() or record_path.is_symlink():
        raise ValueError("missing ownership record")
    try:
        data = record_path.read_bytes()
        record = json.loads(data)
        if not isinstance(record, dict) or RECORD in record:
            raise ValueError("invalid ownership record")
        if data != (json.dumps(record, indent=2, sort_keys=True) + "\n").encode():
            raise ValueError("noncanonical ownership record")
        for name in record:
            relative(name)
        record_info = actual.pop(RECORD)
        expected_info = {"type": "file", "sha256": hashlib.sha256(data).hexdigest(), "mode": 0o644}
        if record_info != expected_info:
            raise ValueError("modified ownership record")
        drift = differences(record, actual)
        if drift:
            raise ValueError("unowned or modified output: " + ", ".join(drift))
    except (json.JSONDecodeError, UnicodeError, TypeError) as exc:
        raise ValueError("corrupt ownership record") from exc


def validate_destination(args):
    if not args.check:
        validate_owned(args.output)
        if not args.output.parent.is_dir():
            raise ValueError("output parent does not exist")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=ROOT)
    parser.add_argument("--manifest", type=Path, default=ROOT / "tools/dist_manifest.json")
    parser.add_argument("--output", type=Path, default=ROOT / "dist/skills")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    try:
        root = args.source.resolve(strict=True)
        if not root.is_dir():
            raise ValueError("source root is not a directory")
        no_symlink_parents(args.output.absolute())
        entries, directories = collect(root, json.loads(args.manifest.read_text(encoding="utf-8")))
        validate_destination(args)
        temporary = Path(tempfile.mkdtemp(dir=None if args.check else args.output.parent,
                                          prefix=".dist-build-"))
        preserve_backup = False
        try:
            stage = temporary / "tree"
            stage.mkdir()
            materialize(stage, entries, directories)
            if args.check:
                drift = differences(snapshot(stage), snapshot(args.output))
                if drift:
                    raise ValueError("distribution drift: " + ", ".join(drift))
            else:
                # Recheck immediately before moving the original aside.
                validate_owned(args.output)
                backup = Path(temporary) / "previous"
                had_output = args.output.exists()
                if had_output:
                    os.replace(args.output, backup)
                try:
                    os.replace(stage, args.output)
                except BaseException:
                    if had_output:
                        try:
                            os.replace(backup, args.output)
                        except BaseException:
                            preserve_backup = True
                            print(f"build_dist: original preserved at {backup}", file=sys.stderr)
                            raise
                    raise
        finally:
            if not preserve_backup:
                shutil.rmtree(temporary)
        return 0
    except (OSError, ValueError, TypeError, KeyError, json.JSONDecodeError) as exc:
        print(f"build_dist: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
