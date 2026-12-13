import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

MODULE = (
    Path(__file__).resolve().parents[1] / "skills/ai-kit-project-rules/scripts/area_container.py"
)
spec = importlib.util.spec_from_file_location("area_container", MODULE)
assert spec is not None and spec.loader is not None
area_container = importlib.util.module_from_spec(spec)
spec.loader.exec_module(area_container)

HELP = '--tag\n--format json\n--wait\nDocker Compose version v2\n'
SERVICE = (
    '{"services":{"app":{"healthcheck":{"test":["CMD","true"]}}}}'
)


def _binary(root, name, body):
    path = root / name
    path.write_text("#!/bin/sh\n" + body)
    path.chmod(0o755)
    return path


def _write(root, result):
    for proposal in result["proposals"]:
        path = root / proposal["path"]
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(proposal["content"])


class ContainerProposalTests(unittest.TestCase):
    def test_no_runtime_emits_no_runbook(self):
        with tempfile.TemporaryDirectory() as directory, patch.dict(
            os.environ, {"PATH": directory}
        ):
            result = area_container.propose(Path(directory))
        self.assertEqual(result["proposals"], [])
        self.assertTrue(any("runtime" in item.lower() for item in result["unresolved"]))
        self.assertFalse(any("verified backend" in item for item in result["checks"]))

    def test_unavailable_daemon_emits_no_runbook(self):
        for name in ("docker", "podman", "container"):
            with self.subTest(runtime=name), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                _binary(root, name, "exit 1\n")
                with patch.dict(os.environ, {"PATH": directory}, clear=True):
                    result = area_container.propose(root, runtime=name)
                self.assertEqual(result["proposals"], [])
                self.assertTrue(any("daemon" in item.lower() for item in result["unresolved"]))
                self.assertFalse(
                    any(f"verified backend: {name}" in item for item in result["checks"])
                )

    def test_runtime_without_compose_names_only_verified_capabilities(self):
        for name in ("docker", "podman", "container"):
            with self.subTest(runtime=name), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                _binary(root, name, 'case "$1" in info|build) echo "--tag";; *) exit 1;; esac\n')
                with patch.dict(os.environ, {"PATH": directory}, clear=True):
                    result = area_container.propose(root, runtime=name)
                runbook = next(p for p in result["proposals"] if p["path"].endswith("container.md"))
                self.assertIn(f"Verified runtime: **{name}**.", runbook["content"])
                self.assertIn("build", runbook["content"])
                self.assertNotIn("compose up", runbook["content"].split("pending", 1)[0])
                self.assertTrue(
                    any(f"{name} compose pending" in item for item in result["unresolved"])
                )
                script = next(p for p in result["proposals"] if p["path"].endswith(".py"))
                self.assertIn(f'BACKEND = "{name}"', script["content"])
                line = script["content"].split("CAPABILITIES = ", 1)[1].split("\n", 1)[0]
                self.assertNotIn("compose", line)

    def test_help_without_advertised_flag_is_not_verified(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            _binary(root, "docker", 'echo "Usage: docker"; exit 0\n')
            with patch.dict(os.environ, {"PATH": directory}, clear=True):
                result = area_container.propose(root, runtime="docker")
            self.assertTrue(
                any("build pending (unsupported)" in item for item in result["unresolved"])
            )
            runbook = next(p for p in result["proposals"] if p["path"].endswith("container.md"))
            self.assertIn("Verified capabilities: none.", runbook["content"])

    def test_probe_timeout_emits_no_runbook(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            _binary(root, "docker", "while :; do :; done\n")
            with (
                patch.dict(os.environ, {"PATH": directory}, clear=True),
                patch.object(area_container, "TIMEOUT", 0.05),
            ):
                result = area_container.propose(root)
            self.assertEqual(result["proposals"], [])
            self.assertTrue(any("timed out" in item for item in result["unresolved"]))

    def _ready(self, root, name, extra):
        _binary(
            root,
            name,
            'printf "%s\\n" "$*" >> "$FAKE_LOG"\n'
            'case "$*" in *"--help"*) echo "--tag --format json --wait"; exit 0;; '
            '"compose version") echo "Docker Compose version v2"; exit 0;; esac\n'
            + extra,
        )

    def test_generated_lifecycle_builds_before_up_and_cleans_labeled_ids_only(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            log = root / "calls"
            self._ready(
                root,
                "docker",
                'case "$*" in "compose config --format json") printf "%s" "$FAKE_CONFIG";; '
                '*" ps --format json"*) printf "%s" "$FAKE_PS";; esac\n',
            )
            env = dict(
                os.environ, PATH=str(root), FAKE_LOG=str(log), FAKE_CONFIG=SERVICE, FAKE_PS="[]"
            )
            with patch.dict(os.environ, env, clear=True):
                result = area_container.propose(root, runtime="docker")
            _write(root, result)
            proc = subprocess.run(
                [sys.executable, str(root / "scripts/check-container.py"), "up"],
                cwd=root, env=env, capture_output=True, text=True, check=False,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            project = (root / ".aikit" / "container-run").read_text().strip()
            env["FAKE_PS"] = json.dumps([
                {
                    "ID": "owned1",
                    "Labels": {"com.docker.compose.project": project},
                    "State": "running",
                    "Health": "healthy",
                }
            ])
            for action in ("health", "logs", "stop", "clean"):
                proc = subprocess.run(
                    [sys.executable, str(root / "scripts/check-container.py"), action],
                    cwd=root, env=env, capture_output=True, text=True, check=False,
                )
                self.assertEqual(proc.returncode, 0, proc.stderr)
            calls = log.read_text().splitlines()
            build_at = next(i for i, line in enumerate(calls) if line.endswith(" build"))
            up_at = next(i for i, line in enumerate(calls) if " up -d --wait" in line)
            self.assertLess(build_at, up_at)
            self.assertTrue(any(line == "rm -f owned1" for line in calls))
            banned = ("prune", "--volumes", "remove-orphans")
            self.assertFalse(any(any(word in line for word in banned) for line in calls))

    def test_ndjson_ps_and_podman_and_apple(self):
        for name in ("podman", "container"):
            with self.subTest(runtime=name), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                log = root / "calls"
                body = 'case "$*" in *" ps --format json"*) printf "%s" "$FAKE_PS";; esac\n'
                self._ready(root, name, body)
                env = dict(os.environ, PATH=str(root), FAKE_LOG=str(log), FAKE_PS="")
                with patch.dict(os.environ, env, clear=True):
                    result = area_container.propose(root, runtime=name)
                _write(root, result)
                state = root / ".aikit" / "container-run"
                state.parent.mkdir(parents=True, exist_ok=True)
                state.write_text("aikit-" + "ab" * 16 + "\n")
                row = {
                    "ID": "c1",
                    "Labels": "com.docker.compose.project=aikit-" + "ab" * 16,
                    "State": "running",
                    "Health": "healthy",
                }
                env["FAKE_PS"] = json.dumps(row) + "\n" + json.dumps(row) + "\n"
                proc = subprocess.run(
                    [sys.executable, str(root / "scripts/check-container.py"), "health"],
                    cwd=root, env=env, capture_output=True, text=True, check=False,
                )
                self.assertEqual(proc.returncode, 0, proc.stderr)

    def test_failed_build_does_not_start_services(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            log = root / "calls"
            self._ready(root, "docker", '*" build") exit 42;; esac\n')
            env = dict(os.environ, PATH=str(root), FAKE_LOG=str(log))
            with patch.dict(os.environ, env, clear=True):
                result = area_container.propose(root, runtime="docker")
            _write(root, result)
            proc = subprocess.run(
                [sys.executable, str(root / "scripts/check-container.py"), "up"],
                cwd=root, env=env, capture_output=True, text=True, check=False,
            )
            self.assertNotEqual(proc.returncode, 0)
            self.assertFalse(any(" up -d" in line for line in log.read_text().splitlines()))

    def test_foreign_label_symlink_and_foreign_runbook_are_refused(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            log = root / "calls"
            self._ready(root, "docker", '*" ps --format json"*) printf "%s" "$FAKE_PS";; esac\n')
            foreign = json.dumps(
                [{
                    "ID": "other",
                    "Labels": {"com.docker.compose.project": "someone-else"},
                    "State": "running",
                    "Health": "healthy",
                }]
            )
            env = dict(os.environ, PATH=str(root), FAKE_LOG=str(log), FAKE_PS=foreign)
            with patch.dict(os.environ, env, clear=True):
                result = area_container.propose(root, runtime="docker")
            _write(root, result)
            state = root / ".aikit" / "container-run"
            state.parent.mkdir(parents=True, exist_ok=True)
            state.write_text("aikit-" + "cd" * 16 + "\n")
            proc = subprocess.run(
                [sys.executable, str(root / "scripts/check-container.py"), "clean"],
                cwd=root, env=env, capture_output=True, text=True, check=False,
            )
            self.assertNotEqual(proc.returncode, 0)
            self.assertFalse(any(line.startswith("rm ") for line in log.read_text().splitlines()))
            self.assertTrue(state.is_file())
            state.unlink()
            outside = root / "outside-project"
            outside.write_text("aikit-" + "cd" * 16 + "\n")
            state.symlink_to(outside)
            proc = subprocess.run(
                [sys.executable, str(root / "scripts/check-container.py"), "clean"],
                cwd=root, env=env, capture_output=True, text=True, check=False,
            )
            self.assertNotEqual(proc.returncode, 0)
            self.assertTrue(outside.is_file())
            self.assertFalse(any(line.startswith("rm ") for line in log.read_text().splitlines()))

    def test_symlink_runbook_is_not_owned(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            outside = Path(directory + "-foreign")
            outside.mkdir()
            target = outside / "container.md"
            target.write_text("owner notes\n")
            path = root / "docs/run-book/container.md"
            path.parent.mkdir(parents=True)
            path.symlink_to(target)
            _binary(root, "docker", 'echo "--tag"\n')
            with patch.dict(os.environ, {"PATH": directory}, clear=True):
                result = area_container.propose(root, runtime="docker")
            proposal = next(p for p in result["proposals"] if p["path"].endswith("container.md"))
            self.assertFalse(proposal["owned"])
            self.assertEqual(target.read_text(), "owner notes\n")
            outside_left = list(outside.iterdir())
            self.assertEqual(outside_left, [target])


if __name__ == "__main__":
    unittest.main()
