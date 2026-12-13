"""gsd-docs: tagged-docs sources and the update offer, with fake fetch, run and scratch HOME."""
import contextlib
import email.message
import io
import json
import os
import sys
import tempfile
import unittest
import urllib.error
from unittest import mock

sys.path.insert(
    0, os.path.join(os.path.dirname(__file__), "..", "skills", "ai-kit-gsd-curated-config"),
)
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "skills", "ai-kit-spec-review"))

from ai_kit_gsd_curated_config import cli, followups, gsd_catalog, gsd_docs

from tests.test_curated_config_inventory import FakeRun, make_gsd_install

JEV = gsd_catalog.load_ai_kit_spec_module("jev_names")
assert JEV is not None
TICK = "`"
CHANGELOG_OFFER = "\n".join([
    "# Changelog", "## [Unreleased]", "## [1.23.0] - 2026-11-23", "### Fixed",
    f"- **Profile overrides reach the verifier**: project {TICK}model_profile{TICK} "
    "and overrides now apply (#1).",
    "- **Guide typo fixed**: the user guide spelled a word wrong (#2).",
    "## [1.22.0] - 2026-11-19", "### Added", "- **Old entry**: not in range (#3).", "",
])
CHANGELOG_DOCS_ONLY = "\n".join(
    line for line in CHANGELOG_OFFER.split("\n") if "model_profile" not in line
)


class FakeFetch:
    def __init__(self, answers: dict):
        self.answers = answers
        self.calls: list[str] = []

    def __call__(self, url):
        self.calls.append(url)
        if url in self.answers:
            return self.answers[url]
        raise urllib.error.HTTPError(url, 404, "Not Found", email.message.Message(), None)


def answers(installed="1.22.0", latest="1.23.0", changelog_text=CHANGELOG_OFFER) -> dict:
    return {
        gsd_docs.tag_url(installed, "CHANGELOG.md"): b"# Changelog\n",
        gsd_docs.tag_url(installed, "docs/CONFIGURATION.md"):
            ("| " + TICK + "granularity" + TICK + " | string |\n").encode("utf-8"),
        gsd_docs.REGISTRY_LATEST_URL: json.dumps({"version": latest}).encode("utf-8"),
        gsd_docs.tag_url(latest, "CHANGELOG.md"): changelog_text.encode("utf-8"),
    }


def make_project(tmp, version: str | None = "1.22.0") -> tuple[str, dict, str]:
    project = os.path.join(tmp, "project")
    if version is not None:
        make_gsd_install(os.path.join(project, ".claude", "gsd-core"), version=version)
    else:
        os.makedirs(project)
    home = os.path.join(tmp, "home")
    for relative in ((".claude", "settings.json"), (".gsd", "defaults.json")):
        path = os.path.join(home, *relative)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as handle:
            handle.write("{}")
    return project, {"HOME": home, "GSD_HOME": os.path.join(tmp, "gsd_home"),
                     "XDG_CACHE_HOME": os.path.join(tmp, "xdg"), "PATH": ""}, home


def tree(root) -> dict:
    result = {}
    for directory, _, files in os.walk(root):
        for name in files:
            path = os.path.join(directory, name)
            st = os.stat(path)
            result[os.path.relpath(path, root)] = (st.st_size, st.st_mtime_ns)
    return result


def run_docs(argv, env, fetch, run=None, jev=None):
    with contextlib.ExitStack() as stack:
        stack.enter_context(mock.patch.object(cli, "_DOCS_FETCH", fetch))
        stack.enter_context(mock.patch.object(JEV, "find_jev", return_value=(
            None if jev is None else "fake-jev-entry")))
        if jev is not None and jev != "adapter":
            stack.enter_context(mock.patch.object(JEV, "ask_items", side_effect=jev))
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = cli.main(
                ["gsd-docs", *argv],
                which_fn=lambda name, **_kw: "node" if name == "node" else None,
                env_fn=lambda: dict(env), run_fn=run if run is not None else FakeRun(),
            )
    raw = out.getvalue().strip()
    return code, json.loads(raw) if raw else None, err.getvalue()


class TestGsdDocsTracer(unittest.TestCase):
    def test_offer_run_prints_pinned_followup_and_caches(self):
        with tempfile.TemporaryDirectory() as tmp:
            project, env, _home = make_project(tmp)
            fetch = FakeFetch(answers())
            code, out, err = run_docs(["--project-dir", project, "--host", "claude"], env, fetch)
            self.assertEqual(code, 0, err)
            assert out is not None
            self.assertEqual(out["installed"], "1.22.0")
            self.assertIsNone(out["installed_reason"])
            self.assertEqual(out["host"], "claude")
            self.assertEqual(out["gitignore_hint"], ".aikit/")
            self.assertEqual([r["path"] for r in out["docs"]],
                             ["CHANGELOG.md", "docs/CONFIGURATION.md"])
            for row in out["docs"]:
                self.assertEqual(row["source"], gsd_docs.SOURCE_TAGGED)
                self.assertEqual(row["status"], "fetched")
                self.assertNotIn("text", row)
                self.assertIsNone(row["note"])
            self.assertEqual(out["latest"]["version"], "1.23.0")
            upd = out["update"]
            self.assertTrue(upd["offer"])
            self.assertEqual(upd["reason"], "high or medium entries")
            self.assertEqual(upd["counts"], {"high": 1, "medium": 0, "low": 1})
            self.assertEqual(upd["decided_by"], "default")
            self.assertEqual([e["label"] for e in upd["entries"]], ["high"])
            self.assertEqual(upd["changelog"]["source"], gsd_docs.SOURCE_TAGGED)
            self.assertIsNone(upd["followup_reason"])
            row = upd["followup"]
            self.assertEqual(row["id"], "gsd_core_update")
            self.assertEqual(row["argv"], followups.installer_argv("1.23.0", "claude"))
            self.assertEqual(row["argv"][4], "@opengsd/gsd-core@1.23.0")
            self.assertEqual(row["argv"][-1], "--local")
            self.assertEqual(row["cwd"], project)
            self.assertEqual(row["fingerprint"], followups.block_fingerprint(
                [{k: v for k, v in row.items() if k != "fingerprint"}]))
            self.assertEqual(upd["disclosures"], followups.disclosures())
            self.assertTrue(any("defaults.json" in line for line in upd["disclosures"]))
            for version, path in (("1.22.0", "CHANGELOG.md"),
                                  ("1.22.0", "docs/CONFIGURATION.md"),
                                  ("1.23.0", "CHANGELOG.md")):
                self.assertTrue(os.path.isfile(
                    os.path.join(project, ".aikit", "gsd-docs", version, path)))
            self.assertEqual(sorted(set(fetch.calls)), sorted(answers()))

    def test_offer_is_printed_never_run(self):
        with tempfile.TemporaryDirectory() as tmp:
            project, env, home = make_project(tmp)
            fake = FakeRun()
            before = tree(home)
            self.assertEqual(len(before), 2)
            code, out, err = run_docs(["--project-dir", project, "--host", "claude"], env,
                                      FakeFetch(answers()), run=fake)
            self.assertEqual(code, 0, err)
            assert out is not None
            self.assertIsNotNone(out["update"]["followup"])
            for argv in fake.argv_log:
                for part in argv:
                    self.assertNotEqual(part, "npx")
                    self.assertNotEqual(part, "update")
                    self.assertFalse(str(part).startswith("@opengsd/gsd-core@"))
            self.assertEqual(tree(home), before)


class TestNoOffer(unittest.TestCase):
    def test_docs_only_entries_offer_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            project, env, _ = make_project(tmp)
            code, out, err = run_docs(["--project-dir", project, "--host", "claude"], env,
                                      FakeFetch(answers(changelog_text=CHANGELOG_DOCS_ONLY)))
            self.assertEqual(code, 0, err)
            assert out is not None
            update = out["update"]
            self.assertFalse(update["offer"])
            self.assertEqual(update["reason"], "only low entries")
            self.assertEqual(update["entries"], [])
            self.assertIsNone(update["followup"])

    def test_latest_equal_to_installed_offers_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            project, env, _ = make_project(tmp)
            fetch = FakeFetch(answers(latest="1.22.0"))
            code, out, err = run_docs(["--project-dir", project, "--host", "claude"], env, fetch)
            self.assertEqual(code, 0, err)
            assert out is not None
            self.assertEqual(out["update"]["reason"], "installed is the latest")
            self.assertIsNone(out["update"]["changelog"])
            self.assertEqual(fetch.calls, [gsd_docs.tag_url("1.22.0", path)
                                           for path in gsd_docs.DOC_PATHS]
                             + [gsd_docs.REGISTRY_LATEST_URL])

    def test_installed_newer_than_latest_offers_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            project, env, _ = make_project(tmp, "1.24.0")
            fetch = FakeFetch(answers(installed="1.24.0", latest="1.23.0"))
            code, out, err = run_docs(["--project-dir", project, "--host", "claude"], env, fetch)
            self.assertEqual(code, 0, err)
            assert out is not None
            self.assertEqual(out["update"]["reason"], "installed is newer than the latest")
            self.assertNotIn(gsd_docs.tag_url("1.23.0", "CHANGELOG.md"), fetch.calls)
            self.assertIsNone(out["update"]["followup"])


class TestOffline(unittest.TestCase):
    def test_offline_reads_nothing_and_labels_the_installed_copy(self):
        with tempfile.TemporaryDirectory() as tmp:
            project, env, _ = make_project(tmp)
            root = os.path.join(project, ".claude", "gsd-core")
            for path, text in (("references/planning-config.md", "| " + TICK +
                                "workflow.mvp_mode" + TICK + " | boolean |\n"),
                               ("workflows/settings.md", TICK + "workflow.ui_review" + TICK +
                                " (default: true)\n")):
                target = os.path.join(root, path)
                os.makedirs(os.path.dirname(target), exist_ok=True)
                with open(target, "w", encoding="utf-8") as handle:
                    handle.write(text)
            fetch = FakeFetch(answers())
            code, out, err = run_docs(["--project-dir", project, "--host", "claude", "--offline"],
                                      env, fetch)
            self.assertEqual(code, 0, err)
            assert out is not None
            self.assertEqual(fetch.calls, [])
            rows = {row["path"]: row for row in out["docs"]}
            self.assertEqual(rows["CHANGELOG.md"]["source"], gsd_docs.SOURCE_UNVERIFIED)
            self.assertEqual(rows["CHANGELOG.md"]["status"], "no_installed_copy")
            self.assertEqual(rows["docs/CONFIGURATION.md"]["source"], gsd_docs.SOURCE_INSTALLED)
            self.assertEqual(out["latest"], {"version": None, "source": gsd_docs.SOURCE_UNVERIFIED,
                                             "status": "offline"})
            self.assertFalse(out["update"]["offer"])
            self.assertEqual(out["update"]["reason"], "latest unknown")
            self.assertFalse(os.path.exists(os.path.join(project, ".aikit", "gsd-docs")))


class TestNoInstalledVersion(unittest.TestCase):
    def test_no_gsd_core_reads_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            project, env, _ = make_project(tmp, None)
            fetch = FakeFetch(answers())
            code, out, err = run_docs(["--project-dir", project, "--host", "claude"], env, fetch)
            self.assertEqual(code, 0, err)
            assert out is not None
            self.assertIsNone(out["installed"])
            self.assertEqual(out["installed_reason"], "no gsd-core found")
            self.assertEqual(out["docs"], [])
            self.assertEqual(out["latest"]["status"], "skipped")
            self.assertEqual(out["update"]["reason"], "no installed version")
            self.assertIsNone(out["update"]["followup"])
            self.assertEqual(fetch.calls, [])

    def test_empty_version_reads_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            project, env, _ = make_project(tmp, "")
            fetch = FakeFetch(answers())
            code, out, err = run_docs(["--project-dir", project, "--host", "claude"], env, fetch)
            self.assertEqual(code, 0, err)
            assert out is not None
            self.assertEqual(out["installed_reason"], "VERSION empty or invalid")
            self.assertEqual(fetch.calls, [])

    def test_a_global_only_gsd_core_reads_nothing_and_offers_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            project, env, home = make_project(tmp, None)
            make_gsd_install(os.path.join(home, ".claude", "gsd-core"), version="1.22.0")
            fetch = FakeFetch(answers())
            code, out, err = run_docs(["--project-dir", project, "--host", "claude"], env, fetch)
            self.assertEqual(code, 0, err)
            assert out is not None
            self.assertIsNone(out["installed"])
            self.assertEqual(out["installed_reason"], "gsd-core not project-local")
            self.assertEqual(out["docs"], [])
            self.assertEqual(out["latest"]["status"], "skipped")
            self.assertIsNone(out["update"]["followup"])
            self.assertEqual(fetch.calls, [])
            self.assertFalse(os.path.exists(os.path.join(project, ".aikit")))


class TestBuildSuffixLatest(unittest.TestCase):
    def test_build_suffixed_latest_gets_no_followup_row(self):
        with tempfile.TemporaryDirectory() as tmp:
            project, env, _ = make_project(tmp)
            fetch = FakeFetch(answers(latest="1.23.0+build.5"))
            code, out, err = run_docs(["--project-dir", project, "--host", "claude"], env, fetch)
            self.assertEqual(code, 0, err)
            assert out is not None
            self.assertTrue(out["update"]["offer"])
            self.assertIsNone(out["update"]["followup"])
            self.assertEqual(out["update"]["followup_reason"],
                             "latest version not installable by pinned form")


class TestCachedSecondRun(unittest.TestCase):
    def test_second_run_reads_the_cache(self):
        with tempfile.TemporaryDirectory() as tmp:
            project, env, _ = make_project(tmp)
            fetch = FakeFetch(answers())
            argv = ["--project-dir", project, "--host", "claude"]
            code, _, err = run_docs(argv, env, fetch)
            self.assertEqual(code, 0, err)
            first = len(fetch.calls)
            code, out, err = run_docs(argv, env, fetch)
            self.assertEqual(code, 0, err)
            assert out is not None
            self.assertEqual(fetch.calls[first:], [gsd_docs.REGISTRY_LATEST_URL])
            for row in out["docs"]:
                self.assertEqual(row["source"], gsd_docs.SOURCE_CACHED)
                self.assertEqual(row["status"], "cached")
            self.assertEqual(out["update"]["changelog"]["status"], "cached")
            self.assertTrue(out["update"]["offer"])


class TestJevDecides(unittest.TestCase):
    def test_confident_jev_labels_say_jev(self):
        with tempfile.TemporaryDirectory() as tmp:
            project, env, _ = make_project(tmp)
            jev = lambda entry, items, env, run=None, strict=False: {
                item["id"]: ("high", 0.95, "") for item in items}
            code, out, err = run_docs(["--project-dir", project, "--host", "claude"], env,
                                      FakeFetch(answers()), jev=jev)
            self.assertEqual(code, 0, err)
            assert out is not None
            self.assertEqual(out["update"]["decided_by"], "jev")
            self.assertEqual(out["update"]["counts"]["high"], 2)
            self.assertTrue(all(row["decided_by"] == "jev" for row in out["update"]["entries"]))

    def test_absent_jev_says_default(self):
        with tempfile.TemporaryDirectory() as tmp:
            project, env, _ = make_project(tmp)
            code, out, err = run_docs(["--project-dir", project, "--host", "claude"], env,
                                      FakeFetch(answers()))
            self.assertEqual(code, 0, err)
            assert out is not None
            self.assertEqual(out["update"]["decided_by"], "default")


class TestRefusals(unittest.TestCase):
    def test_missing_project_dir_exits_2(self):
        with tempfile.TemporaryDirectory() as tmp:
            _, env, _ = make_project(tmp)
            fetch = FakeFetch(answers())
            code, out, err = run_docs(["--project-dir", os.path.join(tmp, "missing"),
                                       "--host", "claude"], env, fetch)
            self.assertEqual(code, 2)
            self.assertIn("is not a directory", err)
            self.assertIsNone(out)

    def test_undetected_host_exits_2(self):
        with tempfile.TemporaryDirectory() as tmp:
            project, env, _ = make_project(tmp)
            fetch = FakeFetch(answers())
            code, _, err = run_docs(["--project-dir", project], env, fetch)
            self.assertEqual(code, 2)
            self.assertIn("could not detect the host CLI", err)
            self.assertEqual(fetch.calls, [])

    def test_gsd_docs_has_no_approve_flag(self):
        with tempfile.TemporaryDirectory() as tmp:
            project, env, _home = make_project(tmp)
            fetch = FakeFetch(answers())
            fake = FakeRun()
            with self.assertRaises(SystemExit) as caught:
                run_docs(["--project-dir", project, "--host", "claude", "--approve"],
                         env, fetch, run=fake)
            self.assertEqual(caught.exception.code, 2)
            self.assertEqual(fake.argv_log, [])
            self.assertEqual(fetch.calls, [])


class TestCacheConfinement(unittest.TestCase):
    def test_linked_docs_folder_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            project, env, _home = make_project(tmp)
            outside = os.path.join(tmp, "outside")
            os.makedirs(outside)
            vdir = os.path.join(project, ".aikit", "gsd-docs", "1.22.0")
            os.makedirs(vdir)
            os.symlink(outside, os.path.join(vdir, "docs"))
            code, out, err = run_docs(["--project-dir", project, "--host", "claude"], env,
                                      FakeFetch(answers()))
            self.assertEqual(code, 0, err)
            assert out is not None
            row = next(row for row in out["docs"] if row["path"] == "docs/CONFIGURATION.md")
            self.assertEqual(row["source"], gsd_docs.SOURCE_TAGGED)
            self.assertEqual(row["status"], "fetched")
            self.assertIsNone(row["cache_path"])
            self.assertEqual(row["note"], "cache refused")
            self.assertEqual(os.listdir(outside), [])


class TestOfflineWarmCache(unittest.TestCase):
    def test_offline_after_an_online_run_keeps_the_cached_label(self):
        with tempfile.TemporaryDirectory() as tmp:
            project, env, _home = make_project(tmp)
            argv = ["--project-dir", project, "--host", "claude"]
            code, _, err = run_docs(argv, env, FakeFetch(answers()))
            self.assertEqual(code, 0, err)
            fetch = FakeFetch(answers())
            code, out, err = run_docs([*argv, "--offline"], env, fetch)
            self.assertEqual(code, 0, err)
            assert out is not None
            self.assertEqual(fetch.calls, [])
            self.assertEqual(len(out["docs"]), 2)
            for row in out["docs"]:
                self.assertEqual(row["source"], gsd_docs.SOURCE_CACHED)
                self.assertEqual(row["status"], "cached")
            self.assertEqual(out["latest"]["status"], "offline")
            self.assertEqual(out["update"]["reason"], "latest unknown")
            self.assertIsNone(out["update"]["followup"])
            self.assertEqual(out["update"]["disclosures"], [])


class TestLatestChangelogUnreadable(unittest.TestCase):
    def test_missing_latest_changelog_is_visible(self):
        with tempfile.TemporaryDirectory() as tmp:
            project, env, _home = make_project(tmp)
            table = answers()
            del table[gsd_docs.tag_url("1.23.0", "CHANGELOG.md")]
            code, out, err = run_docs(["--project-dir", project, "--host", "claude"], env,
                                      FakeFetch(table))
            self.assertEqual(code, 0, err)
            assert out is not None
            update = out["update"]
            self.assertEqual(update["changelog"]["source"], gsd_docs.SOURCE_UNVERIFIED)
            self.assertEqual(update["changelog"]["status"], "not_found_at_tag")
            self.assertFalse(update["offer"])
            self.assertEqual(update["reason"], "changelog not read (not_found_at_tag)")
            self.assertEqual(update["unread_headings"], 0)
            self.assertIsNone(update["followup"])
            self.assertEqual(update["disclosures"], [])

    def test_a_failed_latest_changelog_read_names_its_cause(self):
        with tempfile.TemporaryDirectory() as tmp:
            project, env, _home = make_project(tmp)
            table = answers()
            table[gsd_docs.tag_url("1.23.0", "CHANGELOG.md")] = b"\xff\xfe not utf-8"
            code, out, err = run_docs(["--project-dir", project, "--host", "claude"], env,
                                      FakeFetch(table))
            self.assertEqual(code, 0, err)
            assert out is not None
            update = out["update"]
            self.assertEqual(update["changelog"]["note"], "bad_encoding")
            self.assertEqual(update["reason"], "changelog not read (bad_encoding)")
            self.assertFalse(update["offer"])


class TestChangelogHeadings(unittest.TestCase):
    def run_with(self, text):
        with tempfile.TemporaryDirectory() as tmp:
            project, env, _home = make_project(tmp)
            code, out, err = run_docs(["--project-dir", project, "--host", "claude"], env,
                                      FakeFetch(answers(changelog_text=text)))
        self.assertEqual(code, 0, err)
        assert out is not None
        return out["update"]

    def test_a_yanked_security_release_still_offers(self):
        update = self.run_with("## [1.23.0] - 2026-11-23 (yanked)\n### Security\n"
                               "- **Tighter path handling in the installer**: (#1).\n")
        self.assertEqual(update["reason"], "high or medium entries")
        self.assertTrue(update["offer"])
        self.assertEqual(update["unread_headings"], 0)

    def test_an_unreadable_newest_heading_is_reported_not_up_to_date(self):
        update = self.run_with("## 1.23.0 - 2026-11-23\n### Security\n- **Path fix**: (#1).\n"
                               "## [1.22.0] - 2026-11-19\n### Fixed\n- **Old**: (#2).\n")
        self.assertEqual(update["reason"], "changelog headings not understood")
        self.assertFalse(update["offer"])
        self.assertEqual(update["unread_headings"], 1)


class TestJevRunsInTheProject(unittest.TestCase):
    def test_jev_call_gets_the_project_cwd(self):
        with tempfile.TemporaryDirectory() as tmp:
            project, env, _home = make_project(tmp)
            fake = FakeRun()
            code, out, err = run_docs(["--project-dir", project, "--host", "claude"], env,
                                      FakeFetch(answers()), run=fake, jev="adapter")
            self.assertEqual(code, 0, err)
            assert out is not None
            indexes = [i for i, argv in enumerate(fake.argv_log)
                       if len(argv) >= 3 and argv[1] == "fake-jev-entry" and argv[2] == "ladder"]
            self.assertEqual(len(indexes), 1)
            self.assertEqual(fake.kw_log[indexes[0]]["cwd"], project)
            self.assertEqual(out["update"]["decided_by"], "default")


class TestNonClaudeOffer(unittest.TestCase):
    def test_opencode_offer_carries_the_disclosures(self):
        with tempfile.TemporaryDirectory() as tmp:
            project, env, _home = make_project(tmp, None)
            make_gsd_install(os.path.join(project, ".opencode", "gsd-core"), version="1.22.0")
            code, out, err = run_docs(["--project-dir", project, "--host", "opencode"], env,
                                      FakeFetch(answers()))
            self.assertEqual(code, 0, err)
            assert out is not None
            self.assertEqual(out["host"], "opencode")
            update = out["update"]
            self.assertEqual(update["followup"]["argv"],
                             followups.installer_argv("1.23.0", "opencode"))
            self.assertIn("--opencode", update["followup"]["argv"])
            self.assertEqual(update["disclosures"], followups.disclosures())
            self.assertTrue(any("--no-legacy-cleanup" in line for line in update["disclosures"]))


if __name__ == "__main__":
    unittest.main()
