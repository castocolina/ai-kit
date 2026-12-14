"""Offline classifier staging and legacy-path compatibility checks."""

import contextlib
import importlib.util
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
CLASSIFIER = ROOT / "skills" / "decisions-classifier"
LEGACY = ROOT / "skills" / "jev-fast-decision" / "scripts" / "jev_review.py"


class ClassifierStagingTest(unittest.TestCase):
    def test_calibration_respects_disabled_probe_and_invalid_settings(self):
        reference = (CLASSIFIER / "reference.md").read_text(encoding="utf-8")
        calibration = reference.split("## Calibration how-to", 1)[1].split("\n## ", 1)[0]
        self.assertIn("If it says `disabled`, stop", calibration)
        self.assertIn("report `settings.problem` when present", calibration)
        self.assertIn("invalid configuration corrected first", calibration)
        self.assertIn("Never bypass an explicit disable", calibration)
        self.assertIn("only with the owner's explicit authorization", calibration)
        self.assertIn("Never set an override automatically", calibration)
        self.assertNotIn("add `GSD_PATH_JEV=1`", calibration)
        self.assertIn("check that this run printed the 32-case metrics line", calibration)
        self.assertIn("wrote the file you named", calibration)

    def load_script(self, name):
        scripts = CLASSIFIER / "scripts"
        sys.path.insert(0, str(scripts))
        self.addCleanup(sys.path.remove, str(scripts))
        spec = importlib.util.spec_from_file_location(f"classifier_extra_{name}", scripts / name)
        assert spec is not None and spec.loader is not None, f"Cannot load {scripts / name}"
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module

    def test_session_blanket_legacy_default_and_custom_endpoint_no_egress(self):
        client = self.load_script("jev_review.py")
        row = client.row_named("typesafe")
        with tempfile.TemporaryDirectory() as temp:
            env = {
                "HOME": temp,
                "XDG_CONFIG_HOME": str(Path(temp) / "config"),
                "GSD_PATH_JEV": "1",
                "JEV_ALLOW_REMOTE": "1",
            }
            opener = mock.Mock()
            opener.open.side_effect = lambda *args, **kwargs: io.BytesIO(b'{"ok":true}')
            with (
                mock.patch.dict(os.environ, env, clear=True),
                mock.patch.object(client, "_exchange", return_value=contextlib.nullcontext(opener)),
            ):
                result, _ = client._send(row, {}, 1)
                self.assertTrue(result["ok"])
                self.assertEqual(opener.open.call_count, 1)
                os.environ["JEV_TYPESAFE_URL"] = "https://custom.example/v1/systemone"
                with self.assertRaises(PermissionError):
                    client._send(row, {}, 1)
                self.assertEqual(opener.open.call_count, 1)

    def test_probe_uses_only_authorized_resolved_url(self):
        client = self.load_script("jev_review.py")
        url = mock.Mock(side_effect=[
            ("https://approved.example/v1/systemone", None),
            ("https://different.example/v1/systemone", None),
        ])
        row = {**client.row_named("typesafe"), "url": url, "key": lambda: ("key", None)}
        opener = mock.MagicMock()
        opener.open.return_value.__enter__.return_value.status = 200
        with (
            tempfile.TemporaryDirectory() as temp,
            mock.patch.dict(os.environ, {
                "HOME": temp,
                "XDG_CONFIG_HOME": str(Path(temp) / "config"),
                "JEV_ALLOW_REMOTE": "typesafe",
                "JEV_APPROVED_HOST": "approved.example",
            }, clear=True),
            mock.patch.object(client, "_exchange", return_value=contextlib.nullcontext(opener)),
        ):
            self.assertIsNone(client._row_probe(row))
        url.assert_called_once_with()
        request = opener.open.call_args.args[0]
        self.assertEqual(request.full_url, "https://approved.example/v1/models")
        self.assertEqual(request.get_method(), "GET")

    def test_invalid_endpoints_never_open_exchange(self):
        client = self.load_script("jev_review.py")
        row = client.row_named("typesafe")
        with tempfile.TemporaryDirectory() as temp:
            env = {
                "HOME": temp,
                "XDG_CONFIG_HOME": str(Path(temp) / "config"),
                "GSD_PATH_JEV": "1",
                "JEV_ALLOW_REMOTE": "1",
                "JEV_APPROVED_HOST": "approved.example",
            }
            with (
                mock.patch.dict(os.environ, env, clear=True),
                mock.patch.object(client, "_exchange") as exchange,
            ):
                for url in (
                    "https://[broken",
                    "https://user:password@approved.example/v1/systemone",
                ):
                    with self.subTest(url=url):
                        os.environ["JEV_TYPESAFE_URL"] = url
                        with self.assertRaises(PermissionError):
                            client._send(row, {}, 1)
                exchange.assert_not_called()

    def test_client_cli_delegates_host(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            script = CLASSIFIER / "scripts" / "jev_review.py"
            env = {
                "PATH": os.environ.get("PATH", ""),
                "HOME": temp,
                "XDG_CONFIG_HOME": str(root / "config"),
                "JEV_TYPESAFE_URL": "https://chosen.example/v1/systemone",
                "JEV_APPROVED_HOST": "wrong.example",
            }
            result = subprocess.run(
                [
                    sys.executable,
                    "-B",
                    str(script),
                    "consent",
                    "grant",
                    "typesafe",
                    "--client",
                    str(script),
                    "--host",
                    "chosen.example",
                ],
                cwd=root,
                env=env,
                capture_output=True,
                text=True,
                check=True,
            )
            self.assertTrue(json.loads(result.stdout)["ok"], result.stdout)
            record = root / "config" / "ai-kit" / "jev-consent.json"
            self.assertEqual(json.loads(record.read_text())["typesafe"]["host"], "chosen.example")

    def test_delegation_passes_host_only_for_grant_and_rejects_old_grant(self):
        ladder = self.load_script("jev_ladder.py")
        with tempfile.TemporaryDirectory() as temp:
            client = Path(temp) / "client.py"
            env = {"HOME": temp, "JEV_ALLOW_REMOTE": "1", "JEV_APPROVED_HOST": "ambient.example"}
            run = mock.Mock(return_value=subprocess.CompletedProcess([], 0, '{"ok":true}'))
            seams = ladder.Seams(env=env, run=run)
            client.write_text("CLIENT_PROTOCOL = 2\nHOST_BOUND_CONSENT = 1\n")
            result = ladder.consent(seams, "grant", "typesafe", str(client), "chosen.example")
            self.assertTrue(result["ok"])
            child = run.call_args.kwargs["env"]
            self.assertEqual(child["JEV_APPROVED_HOST"], "chosen.example")
            self.assertNotIn("JEV_ALLOW_REMOTE", child)
            client.write_text("CLIENT_PROTOCOL = 2\n")
            run.reset_mock()
            self.assertEqual(
                ladder.consent(seams, "grant", "typesafe", str(client), "chosen.example"),
                {"ok": False, "reason": "incompatible_client"},
            )
            run.assert_not_called()
            for action in ("show", "revoke"):
                with self.subTest(action=action):
                    self.assertTrue(ladder.consent(seams, action, "typesafe", str(client))["ok"])
                    self.assertEqual(run.call_args.args[0][-3:], ["consent", action, "typesafe"])
                    self.assertNotIn("JEV_APPROVED_HOST", run.call_args.kwargs["env"])
                    self.assertNotIn("JEV_ALLOW_REMOTE", run.call_args.kwargs["env"])

    def test_ladder_child_strips_session_consent_controls(self):
        ladder = self.load_script("jev_ladder.py")
        env = {
            "HOME": str(CLASSIFIER),
            "JEV_ALLOW_REMOTE": "1",
            "JEV_APPROVED_HOST": "approved.example",
            "JEV_TYPESAFE_URL": "https://example.test",
            "GSD_PATH_JEV": "1",
        }
        child = ladder.child_env(ladder.Seams(env=env, run=mock.Mock()), 1)
        self.assertNotIn("JEV_ALLOW_REMOTE", child)
        self.assertNotIn("JEV_APPROVED_HOST", child)
        self.assertEqual(child["JEV_TYPESAFE_URL"], env["JEV_TYPESAFE_URL"])
        self.assertEqual(child["GSD_PATH_JEV"], "1")

    def test_remote_gate_binds_approved_host_and_grant_checks_it(self):
        client = self.load_script("jev_review.py")
        row = client.row_named("typesafe")
        env = {
            "JEV_ALLOW_REMOTE": "typesafe",
            "JEV_APPROVED_HOST": "approved.example",
            "JEV_TYPESAFE_URL": "https://different.example/v1/systemone",
        }
        with (
            tempfile.TemporaryDirectory() as temp,
            mock.patch.dict(
                os.environ,
                {**env, "HOME": temp, "XDG_CONFIG_HOME": str(Path(temp) / "config")},
                clear=True,
            ),
        ):
            self.assertFalse(client._remote_allowed(row))
            with self.assertRaisesRegex(PermissionError, "consent_required"):
                client._send(row, {}, 1)
            self.assertFalse(client.consent_command("grant", "typesafe")["ok"])
            self.assertFalse(Path(temp, "config").exists())
            os.environ["JEV_TYPESAFE_URL"] = "https://approved.example/v1/systemone"
            self.assertTrue(client._remote_allowed(row))
            self.assertTrue(client.consent_command("grant", "typesafe")["ok"])
            os.environ.pop("JEV_ALLOW_REMOTE")
            os.environ["JEV_TYPESAFE_URL"] = "https://different.example/v1/systemone"
            self.assertFalse(client._remote_allowed(row))

    def test_dispatch_requires_matching_host_or_saved_grant(self):
        client = self.load_script("jev_review.py")
        row = client.row_named("typesafe")
        env = {
            "HOME": "",
            "GSD_PATH_JEV": "1",
            "JEV_ALLOW_REMOTE": "typesafe",
            "JEV_APPROVED_HOST": "approved.example",
            "JEV_TYPESAFE_URL": "https://approved.example/v1/systemone",
        }
        with tempfile.TemporaryDirectory() as temp:
            env.update(HOME=temp, XDG_CONFIG_HOME=str(Path(temp) / "config"))
            opener = mock.Mock()
            opener.open.side_effect = lambda *args, **kwargs: io.BytesIO(b'{"ok": true}')
            with (
                mock.patch.dict(os.environ, env, clear=True),
                mock.patch.object(client, "_exchange", return_value=contextlib.nullcontext(opener)),
            ):
                result, _ = client._send(row, {"synthetic": True}, 1)
                self.assertTrue(result["ok"])
                self.assertEqual(opener.open.call_count, 1)
                os.environ["JEV_TYPESAFE_URL"] = "https://different.example/v1/systemone"
                with self.assertRaisesRegex(PermissionError, "consent_required"):
                    client._send(row, {"synthetic": True}, 1)
                self.assertEqual(opener.open.call_count, 1)
                os.environ["JEV_TYPESAFE_URL"] = "https://approved.example/v1/systemone"
                self.assertTrue(client.consent_command("grant", "typesafe")["ok"])
                del os.environ["JEV_ALLOW_REMOTE"]
                del os.environ["JEV_APPROVED_HOST"]
                client._send(row, {"synthetic": True}, 1)
                self.assertEqual(opener.open.call_count, 2)
                os.environ["JEV_TYPESAFE_URL"] = "https://different.example/v1/systemone"
                with self.assertRaisesRegex(PermissionError, "consent_required"):
                    client._send(row, {"synthetic": True}, 1)
                self.assertEqual(opener.open.call_count, 2)

    def test_grant_host_cli_mismatch_preserves_existing_record(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            record = root / "config" / "ai-kit" / "jev-consent.json"
            record.parent.mkdir(parents=True)
            original = b'{"typesafe":{"host":"old.example","granted":"2026-01-01"}}\n'
            record.write_bytes(original)
            env = {
                "PATH": os.environ.get("PATH", ""),
                "HOME": temp,
                "XDG_CONFIG_HOME": str(root / "config"),
                "JEV_TYPESAFE_URL": "https://approved.example/v1/systemone",
            }
            command = [
                sys.executable,
                "-B",
                str(CLASSIFIER / "scripts" / "jev_review.py"),
                "consent",
                "grant",
                "typesafe",
                "--host",
            ]
            denied = subprocess.run(
                [*command, "different.example"],
                cwd=root,
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertTrue(denied.stdout, denied.stderr)
            self.assertFalse(json.loads(denied.stdout)["ok"])
            self.assertEqual(record.read_bytes(), original)
            granted = subprocess.run(
                [*command, "approved.example"],
                cwd=root,
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertTrue(json.loads(granted.stdout)["ok"])
            self.assertEqual(json.loads(record.read_text())["typesafe"]["host"], "approved.example")

    def test_legacy_points_to_single_implementation(self):
        canonical = CLASSIFIER / "scripts" / "jev_review.py"
        self.assertTrue(LEGACY.is_symlink())
        self.assertEqual(LEGACY.resolve(), canonical.resolve())
        with tempfile.TemporaryDirectory() as temp:
            env = {
                "PATH": os.environ.get("PATH", ""),
                "HOME": temp,
                "XDG_CONFIG_HOME": str(Path(temp) / "config"),
                "GSD_PATH_JEV": "0",
            }
            outputs = []
            for script in (canonical, LEGACY):
                result = subprocess.run(
                    [sys.executable, "-B", str(script), "detect"],
                    cwd=temp,
                    env=env,
                    capture_output=True,
                    text=True,
                    check=True,
                )
                outputs.append(json.loads(result.stdout))
            self.assertEqual(outputs[0], outputs[1])

    def test_symlinked_skill_runs_canonical_client(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            skills = root / "skills"
            skills.mkdir()
            (skills / "decisions-classifier").symlink_to(CLASSIFIER, target_is_directory=True)
            script = skills / "decisions-classifier" / "scripts" / "jev_review.py"
            env = {
                "PATH": os.environ.get("PATH", ""),
                "HOME": temp,
                "XDG_CONFIG_HOME": str(root / "config"),
                "GSD_PATH_JEV": "0",
            }
            result = subprocess.run(
                [sys.executable, "-B", str(script), "detect"],
                cwd=root,
                env=env,
                capture_output=True,
                text=True,
                check=True,
            )
            self.assertEqual(
                Path(json.loads(result.stdout)["client"]["path"]).resolve(),
                (CLASSIFIER / "scripts" / "jev_review.py").resolve(),
            )

    def test_standalone_ladder_finds_its_own_client(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            skill = root / "skills" / "decisions-classifier"
            shutil.copytree(CLASSIFIER, skill)
            env = {
                "PATH": os.environ.get("PATH", ""),
                "HOME": temp,
                "XDG_CONFIG_HOME": str(root / "config"),
                "XDG_STATE_HOME": str(root / "state"),
                "GSD_PATH_JEV": "0",
            }
            result = subprocess.run(
                [sys.executable, "-B", str(skill / "scripts" / "jev_review.py"), "detect"],
                cwd=root,
                env=env,
                capture_output=True,
                text=True,
                check=True,
            )
            data = json.loads(result.stdout)
            self.assertEqual(Path(data["client"]["path"]), skill / "scripts" / "jev_review.py")
            self.assertFalse((root / "config").exists())
            self.assertFalse((root / "state").exists())


if __name__ == "__main__":
    unittest.main()
