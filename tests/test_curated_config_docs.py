"""Tagged docs read and per-version cache, through fake fetchers only."""
import email.message
import hashlib
import http.client
import io
import json
import os
import shutil
import sys
import tempfile
import unittest
import urllib.error
from unittest import mock

sys.path.insert(
    0,
    os.path.join(os.path.dirname(__file__), "..", "skills", "ai-kit-gsd-curated-config"),
)
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "skills", "ai-kit-spec-review"))

from ai_kit_gsd_curated_config import gsd_catalog, gsd_docs
from ai_kit_spec import cache

CHANGELOG = (
    "# Changelog\n\n## [1.22.0] - 2000-01-01\n### Fixed\n"
    "- **A fix** — détails and ünïcode.\n"
)
CONFIG = "# Configuration\n\n| `workflow.mvp_mode` | boolean | `false` |\n"


class Fetcher:
    def __init__(self, bodies=None, error=None):
        self.bodies = bodies or {}
        self.error = error
        self.calls = []

    def __call__(self, url):
        self.calls.append(url)
        if self.error is not None:
            raise self.error
        return self.bodies[url]


def no_fetch(url):
    raise AssertionError(f"unexpected fetch {url}")


def bodies(version):
    return {
        gsd_docs.tag_url(version, "CHANGELOG.md"): CHANGELOG.encode("utf-8"),
        gsd_docs.tag_url(version, "docs/CONFIGURATION.md"): CONFIG.encode("utf-8"),
    }


class _ProjectCase(unittest.TestCase):
    def setUp(self):
        self.project = tempfile.mkdtemp(prefix="aikit-docs-")
        self.addCleanup(shutil.rmtree, self.project)

    def read(self, version, fetch_fn, offline=False, installed_root=None):
        return gsd_docs.read_docs(
            gsd_docs.DocsRequest(self.project, version, installed_root, offline, fetch_fn))


class TestReadDocsTracer(_ProjectCase):
    def test_tag_url_is_the_raw_github_tag(self):
        self.assertEqual(
            gsd_docs.tag_url("1.22.0", "CHANGELOG.md"),
            "https://raw.githubusercontent.com/open-gsd/gsd-core/v1.22.0/CHANGELOG.md")

    def test_first_run_fetches_and_caches(self):
        fetcher = Fetcher(bodies("1.22.0"))
        rows = self.read("1.22.0", fetcher)
        fixtures = {"CHANGELOG.md": CHANGELOG, "docs/CONFIGURATION.md": CONFIG}
        self.assertEqual(len(rows), 2)
        for row in rows:
            self.assertEqual(row["source"], gsd_docs.SOURCE_TAGGED)
            self.assertEqual(row["status"], "fetched")
            self.assertEqual(row["text"], fixtures[row["path"]])
            cache_path = os.path.join(
                self.project, ".aikit", "gsd-docs", "1.22.0", row["path"])
            self.assertEqual(row["cache_path"], cache_path)
            with open(cache_path, "rb") as handle:
                self.assertEqual(handle.read(), fixtures[row["path"]].encode("utf-8"))
        self.assertEqual(fetcher.calls, [gsd_docs.tag_url("1.22.0", p) for p in gsd_docs.DOC_PATHS])
        meta_path = os.path.join(self.project, ".aikit", "gsd-docs", "1.22.0", "meta.json")
        with open(meta_path, encoding="utf-8") as handle:
            meta = json.load(handle)
        self.assertEqual(meta["tag"], "v1.22.0")
        for path, text in fixtures.items():
            data = text.encode("utf-8")
            self.assertEqual(meta["files"][path]["sha256"], hashlib.sha256(data).hexdigest())
            self.assertEqual(meta["files"][path]["bytes"], len(data))
            self.assertRegex(meta["files"][path]["fetched_at"],
                             r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")

    def test_second_run_reads_the_cache_and_fetches_nothing(self):
        self.read("1.22.0", Fetcher(bodies("1.22.0")))
        rows = self.read("1.22.0", no_fetch)
        fixtures = {"CHANGELOG.md": CHANGELOG, "docs/CONFIGURATION.md": CONFIG}
        for row in rows:
            self.assertEqual(row["source"], gsd_docs.SOURCE_CACHED)
            self.assertEqual(row["status"], "cached")
            self.assertEqual(row["text"], fixtures[row["path"]])

    def test_another_version_uses_its_own_folder(self):
        self.read("1.22.0", Fetcher(bodies("1.22.0")))
        fetcher = Fetcher(bodies("1.23.0"))
        self.read("1.23.0", fetcher)
        self.assertEqual(fetcher.calls, [gsd_docs.tag_url("1.23.0", p) for p in gsd_docs.DOC_PATHS])
        root = os.path.join(self.project, ".aikit", "gsd-docs")
        self.assertTrue(os.path.isdir(os.path.join(root, "1.22.0")))
        self.assertTrue(os.path.isdir(os.path.join(root, "1.23.0")))

    def test_offline_without_cache_falls_back_and_fetches_nothing(self):
        root = os.path.join(self.project, "installed")
        os.makedirs(os.path.join(root, "references"))
        os.makedirs(os.path.join(root, "workflows"))
        with open(os.path.join(root, "references", "planning-config.md"), "w",
                  encoding="utf-8") as handle:
            handle.write("planning text")
        with open(os.path.join(root, "workflows", "settings.md"), "w",
                  encoding="utf-8") as handle:
            handle.write("settings text")
        rows = {row["path"]: row for row in self.read(
            "1.22.0", no_fetch, offline=True, installed_root=root)}
        changelog = rows["CHANGELOG.md"]
        self.assertEqual(changelog["source"], gsd_docs.SOURCE_UNVERIFIED)
        self.assertEqual(changelog["status"], "no_installed_copy")
        self.assertEqual(changelog["note"], "offline")
        self.assertIsNone(changelog["text"])
        config = rows["docs/CONFIGURATION.md"]
        self.assertEqual(config["source"], gsd_docs.SOURCE_INSTALLED)
        self.assertEqual(config["status"], "offline")
        self.assertIn("planning text", config["text"])
        self.assertIn("settings text", config["text"])
        self.assertFalse(os.path.exists(os.path.join(self.project, ".aikit")))

    def test_empty_installed_pages_read_as_no_installed_copy(self):
        for count in (1, 2):
            with self.subTest(empty_pages=count):
                root = os.path.join(self.project, f"installed-{count}")
                for name in gsd_docs.FALLBACK_PATHS[:count]:
                    os.makedirs(os.path.dirname(os.path.join(root, name)), exist_ok=True)
                    with open(os.path.join(root, name), "w", encoding="utf-8"):
                        pass
                rows = {row["path"]: row for row in self.read(
                    "1.22.0", no_fetch, offline=True, installed_root=root)}
                config = rows["docs/CONFIGURATION.md"]
                self.assertEqual(
                    (config["source"], config["status"], config["note"], config["text"]),
                    (gsd_docs.SOURCE_UNVERIFIED, "no_installed_copy", "offline", None))


SHORT = b"HTTP/1.1 200 OK\r\nContent-Length: 10\r\n\r\nabc"
FULL = b"HTTP/1.1 200 OK\r\nContent-Length: 3\r\n\r\nabc"


class _Sock:
    def __init__(self, raw):
        self.raw = raw

    def makefile(self, *_args):
        return io.BytesIO(self.raw)


def http_response(raw: bytes) -> http.client.HTTPResponse:
    response = http.client.HTTPResponse(_Sock(raw))  # pyright: ignore[reportArgumentType]
    response.begin()
    return response


class TestCacheConfinement(_ProjectCase):
    def outside(self):
        path = tempfile.mkdtemp(prefix="aikit-out-")
        self.addCleanup(shutil.rmtree, path)
        return path

    def version_dir(self):
        path = os.path.join(self.project, ".aikit", "gsd-docs", "1.22.0")
        os.makedirs(path, exist_ok=True)
        return path

    def test_linked_aikit_is_refused(self):
        out = self.outside()
        os.symlink(out, os.path.join(self.project, ".aikit"))
        rows = self.read("1.22.0", Fetcher(bodies("1.22.0")))
        self.assertEqual(len(rows), 2)
        for row in rows:
            self.assertEqual(row["status"], "fetched")
            self.assertIsNone(row["cache_path"])
            self.assertEqual(row["note"], gsd_docs.NOTE_REFUSED)
        self.assertEqual(os.listdir(out), [])

    def test_linked_gsd_docs_folder_is_refused(self):
        out = self.outside()
        os.makedirs(os.path.join(self.project, ".aikit"))
        os.symlink(out, os.path.join(self.project, ".aikit", "gsd-docs"))
        rows = self.read("1.22.0", Fetcher(bodies("1.22.0")))
        self.assertEqual(len(rows), 2)
        for row in rows:
            self.assertEqual(row["note"], gsd_docs.NOTE_REFUSED)
        self.assertEqual(os.listdir(out), [])

    def test_a_valid_cache_behind_a_linked_folder_is_never_read(self):
        source = self.outside()
        gsd_docs.read_docs(gsd_docs.DocsRequest(
            source, "1.22.0", None, False, Fetcher(bodies("1.22.0"))))
        for rel in (".aikit", os.path.join(".aikit", "gsd-docs")):
            with self.subTest(linked=rel):
                project = self.outside()
                os.makedirs(os.path.dirname(os.path.join(project, rel)), exist_ok=True)
                os.symlink(os.path.join(source, rel), os.path.join(project, rel))
                self.assertEqual(
                    gsd_docs.key_source(project, "1.22.0", None, "workflow.mvp_mode"),
                    gsd_docs.SOURCE_UNVERIFIED)
                fetcher = Fetcher(bodies("1.22.0"))
                rows = gsd_docs.read_docs(
                    gsd_docs.DocsRequest(project, "1.22.0", None, False, fetcher))
                self.assertEqual([row["status"] for row in rows], ["fetched", "fetched"])
                self.assertEqual({row["note"] for row in rows}, {gsd_docs.NOTE_REFUSED})
                self.assertEqual(len(fetcher.calls), 2)

    def test_linked_docs_subfolder_is_refused(self):
        out = self.outside()
        vdir = self.version_dir()
        os.symlink(out, os.path.join(vdir, "docs"))
        rows = {row["path"]: row for row in self.read("1.22.0", Fetcher(bodies("1.22.0")))}
        config = rows["docs/CONFIGURATION.md"]
        self.assertEqual(config["status"], "fetched")
        self.assertIsNone(config["cache_path"])
        self.assertEqual(config["note"], gsd_docs.NOTE_REFUSED)
        changelog = rows["CHANGELOG.md"]
        self.assertEqual(changelog["status"], "fetched")
        self.assertEqual(changelog["cache_path"], os.path.join(vdir, "CHANGELOG.md"))
        self.assertEqual(os.listdir(out), [])
        self.assertTrue(os.path.islink(os.path.join(vdir, "docs")))

    def test_linked_meta_json_is_refused(self):
        out = self.outside()
        vdir = self.version_dir()
        sentinel = os.path.join(out, "meta.json")
        with open(sentinel, "w", encoding="utf-8") as handle:
            handle.write("sentinel")
        os.symlink(sentinel, os.path.join(vdir, "meta.json"))
        rows = self.read("1.22.0", Fetcher(bodies("1.22.0")))
        self.assertEqual(len(rows), 2)
        for row in rows:
            self.assertEqual(row["status"], "fetched")
            self.assertIsNone(row["cache_path"])
            self.assertEqual(row["note"], gsd_docs.NOTE_REFUSED)
        with open(sentinel, encoding="utf-8") as handle:
            self.assertEqual(handle.read(), "sentinel")
        self.assertTrue(os.path.islink(os.path.join(vdir, "meta.json")))
        self.assertFalse(os.path.exists(os.path.join(vdir, "CHANGELOG.md")))

    def test_linked_target_file_is_refused_on_write_and_read(self):
        out = self.outside()
        vdir = self.version_dir()
        sentinel = os.path.join(out, "CHANGELOG.md")
        with open(sentinel, "wb") as handle:
            handle.write(CHANGELOG.encode("utf-8"))
        os.symlink(sentinel, os.path.join(vdir, "CHANGELOG.md"))
        digest = hashlib.sha256(CHANGELOG.encode("utf-8")).hexdigest()
        meta = {"tag": "v1.22.0", "files": {"CHANGELOG.md": {
            "sha256": digest, "fetched_at": "2000-01-01T00:00:00Z",
            "bytes": len(CHANGELOG.encode("utf-8"))}}}
        with open(os.path.join(vdir, "meta.json"), "w", encoding="utf-8") as handle:
            handle.write(json.dumps(meta))
        rows = {row["path"]: row for row in self.read("1.22.0", no_fetch, offline=True)}
        changelog = rows["CHANGELOG.md"]
        self.assertEqual(changelog["source"], gsd_docs.SOURCE_UNVERIFIED)
        self.assertEqual(changelog["status"], "no_installed_copy")
        self.assertEqual(changelog["note"], "offline; cache refused")
        rows = {row["path"]: row for row in self.read("1.22.0", Fetcher(bodies("1.22.0")))}
        changelog = rows["CHANGELOG.md"]
        self.assertEqual(changelog["status"], "fetched")
        self.assertIsNone(changelog["cache_path"])
        self.assertEqual(changelog["note"], gsd_docs.NOTE_REFUSED)
        self.assertTrue(os.path.islink(os.path.join(vdir, "CHANGELOG.md")))
        with open(sentinel, encoding="utf-8") as handle:
            self.assertEqual(handle.read(), CHANGELOG)
        config = rows["docs/CONFIGURATION.md"]
        self.assertEqual(config["status"], "fetched")
        self.assertIsNotNone(config["cache_path"])

    def test_only_docs_paths_are_read(self):
        out = self.outside()
        request = gsd_docs.DocsRequest(self.project, "1.22.0", None, False, no_fetch)
        with self.assertRaises(ValueError):
            gsd_docs.read_docs(request, ("../outside.md",))
        with self.assertRaises(ValueError):
            gsd_docs.read_docs(request, ("references/planning-config.md",))
        offline = gsd_docs.DocsRequest(self.project, "1.22.0", None, True, no_fetch)
        rows = gsd_docs.read_docs(offline, ("CHANGELOG.md",))
        self.assertEqual([row["path"] for row in rows], ["CHANGELOG.md"])
        self.assertEqual(os.listdir(out), [])


class TestReadBounds(_ProjectCase):
    def test_short_body_is_a_short_read_and_never_cached(self):
        with mock.patch("urllib.request.urlopen", return_value=http_response(SHORT)):
            self.assertEqual(
                gsd_docs.fetch_text("https://example.invalid/x"),
                gsd_docs.FetchResult("unreachable", None, "short read"))
        with mock.patch("urllib.request.urlopen",
                        side_effect=[http_response(SHORT), http_response(SHORT)]):
            rows = self.read("1.22.0", None)
        self.assertEqual(len(rows), 2)
        for row in rows:
            self.assertEqual(row["status"], "no_installed_copy")
            self.assertEqual(row["note"], "unreachable")
            self.assertIsNone(row["text"])
        self.assertFalse(os.path.exists(
            os.path.join(self.project, ".aikit", "gsd-docs", "1.22.0")))

    def test_full_body_passes_and_an_over_cap_body_stays_too_large(self):
        with mock.patch("urllib.request.urlopen", return_value=http_response(FULL)):
            self.assertEqual(
                gsd_docs.fetch_text("https://example.invalid/x"),
                gsd_docs.FetchResult("ok", "abc", ""))
        with (mock.patch.object(gsd_docs, "MAX_BYTES", 2),
              mock.patch("urllib.request.urlopen", return_value=http_response(FULL))):
            result = gsd_docs.fetch_text("https://example.invalid/x")
        self.assertEqual(result.status, "too_large")
        self.assertNotEqual(result.detail, "short read")

    @unittest.skipUnless(hasattr(os, "mkfifo"), "needs mkfifo")
    def test_fifo_meta_json_is_a_miss_without_blocking(self):
        self.read("1.22.0", Fetcher(bodies("1.22.0")))
        meta = os.path.join(self.project, ".aikit", "gsd-docs", "1.22.0", "meta.json")
        os.remove(meta)
        os.mkfifo(meta)
        rows = self.read("1.22.0", no_fetch, offline=True)
        self.assertEqual(len(rows), 2)
        for row in rows:
            self.assertEqual(row["status"], "no_installed_copy")
            self.assertEqual(row["note"], "offline")


def http_error(code, reason):
    return urllib.error.HTTPError(
        "https://example.invalid/x", code, reason, email.message.Message(), None)


class TestValidVersion(unittest.TestCase):
    def test_accepts_release_prerelease_and_build(self):
        for version in ("1.22.0", "1.7.0-rc.6", "1.2.3+build.5", "123456789.0.0"):
            with self.subTest(version=version):
                self.assertTrue(gsd_docs.valid_version(version))

    def test_refuses_path_characters_dist_tags_and_empty(self):
        for version in ("", None, "../x", "1.2.3/x", "1.2.3\x00", "1.2.3-..", "latest", "next",
                        "1.2", "1" * 5000 + ".2.3", "1234567890.2.3", "١.2.3",
                        "1.2.3-" + "a" * 65):
            with self.subTest(version=version[:12] if isinstance(version, str) else version):
                self.assertFalse(gsd_docs.valid_version(version))

    def test_an_over_long_registry_version_is_invalid_not_a_traceback(self):
        url = gsd_docs.REGISTRY_LATEST_URL
        for version in ("9" * 5000 + ".0.0", "١.2.3"):
            with self.subTest(version=version[:12]):
                body = json.dumps({"version": version}).encode("utf-8")
                got = gsd_docs.latest_version(False, Fetcher(bodies={url: body}))
                self.assertEqual((got["version"], got["status"]), (None, "invalid_version"))

    def test_tag_url_quotes_a_build_suffix(self):
        url = gsd_docs.tag_url("1.2.3+build.5", "CHANGELOG.md")
        self.assertTrue(url.endswith("/v1.2.3%2Bbuild.5/CHANGELOG.md"))


class TestFetchText(unittest.TestCase):
    def test_https_only(self):
        self.assertEqual(
            gsd_docs.fetch_text("http://example.invalid/x", no_fetch),
            gsd_docs.FetchResult("unreachable", None, "https only"))

    def test_404_is_not_found(self):
        result = gsd_docs.fetch_text(
            "https://example.invalid/x", Fetcher(error=http_error(404, "Not Found")))
        self.assertEqual(result.status, "not_found")

    def test_other_http_error_is_unreachable(self):
        result = gsd_docs.fetch_text(
            "https://example.invalid/x", Fetcher(error=http_error(500, "Server Error")))
        self.assertEqual(result, gsd_docs.FetchResult("unreachable", None, "HTTP 500"))

    def test_network_error_is_unreachable(self):
        for error in (urllib.error.URLError("down"), TimeoutError()):
            with self.subTest(error=type(error).__name__):
                result = gsd_docs.fetch_text("https://example.invalid/x", Fetcher(error=error))
                self.assertEqual(result.status, "unreachable")

    def test_broken_response_is_unreachable(self):
        result = gsd_docs.fetch_text(
            "https://example.invalid/x",
            Fetcher(error=http.client.IncompleteRead(b"")))
        self.assertEqual(result, gsd_docs.FetchResult("unreachable", None, "IncompleteRead"))

    def test_over_cap_is_refused_not_truncated(self):
        url = "https://example.invalid/x"
        body = b"x" * (gsd_docs.MAX_BYTES + 1)
        result = gsd_docs.fetch_text(url, Fetcher(bodies={url: body}))
        self.assertEqual(result.status, "too_large")
        self.assertIsNone(result.text)

    def test_large_body_under_the_cap_passes(self):
        url = "https://example.invalid/x"
        body = b"a" * 1_200_000
        result = gsd_docs.fetch_text(url, Fetcher(bodies={url: body}))
        self.assertEqual(result.status, "ok")
        text = result.text
        assert text is not None
        self.assertEqual(len(text), 1200000)

    def test_undecodable_body_is_bad_encoding(self):
        result = gsd_docs.fetch_text(
            "https://example.invalid/x",
            Fetcher(bodies={"https://example.invalid/x": b"\xff\xfe\xfa"}))
        self.assertEqual(result.status, "bad_encoding")

    def test_default_fetch_sends_the_user_agent_and_caps_the_read(self):
        seen = {}

        class _Response:
            headers = {"Content-Length": "2"}

            def __enter__(self):
                return self

            def __exit__(self, *_args):
                return False

            def read(self, n):
                seen["n"] = n
                return b"ok"

        def fake_urlopen(req, timeout=None):
            seen["req"] = req
            seen["timeout"] = timeout
            return _Response()

        with mock.patch("urllib.request.urlopen", fake_urlopen):
            result = gsd_docs.fetch_text("https://example.invalid/x")
        self.assertEqual(result, gsd_docs.FetchResult("ok", "ok", ""))
        req = seen["req"]
        self.assertEqual(req.full_url, "https://example.invalid/x")
        self.assertEqual(req.get_header("User-agent"), gsd_docs.USER_AGENT)
        self.assertEqual(seen["timeout"], gsd_docs.TIMEOUT_SECONDS)
        self.assertEqual(seen["n"], gsd_docs.MAX_BYTES + 1)

    def test_a_malformed_content_length_reads_as_unknown_length(self):
        def opener(declared, body):
            class _Response:
                headers = {"Content-Length": declared}

                def __enter__(self):
                    return self

                def __exit__(self, *_args):
                    return False

                def read(self, n):
                    return body[:n]

            return lambda req, timeout=None: _Response()

        for declared in ("²", "9" * 5000, "-5", "junk", "١"):
            with self.subTest(declared=declared[:8]):
                with mock.patch("urllib.request.urlopen", opener(declared, b"ok")):
                    try:
                        result = gsd_docs.fetch_text("https://example.invalid/x")
                    except ValueError as exc:
                        self.fail(f"fetch_text raised {exc!r}")
                self.assertEqual(result, gsd_docs.FetchResult("ok", "ok", ""))
        big = b"x" * (gsd_docs.MAX_BYTES + 1)
        with mock.patch("urllib.request.urlopen", opener("²", big)):
            self.assertEqual(gsd_docs.fetch_text("https://example.invalid/x").status, "too_large")


class TestReadDocsRows(_ProjectCase):
    def test_invalid_version_reads_nothing(self):
        for version in ("", None, "../x", "1.2.3/x", "latest"):
            with self.subTest(version=version):
                project = tempfile.mkdtemp(prefix="aikit-docs-")
                self.addCleanup(shutil.rmtree, project)
                rows = gsd_docs.read_docs(
                    gsd_docs.DocsRequest(project, version, None, False, no_fetch))
                self.assertEqual(len(rows), 2)
                for row in rows:
                    self.assertEqual(row["source"], gsd_docs.SOURCE_UNVERIFIED)
                    self.assertEqual(row["status"], "invalid_version")
                    self.assertIsNone(row["text"])
                self.assertFalse(os.path.exists(os.path.join(project, ".aikit")))

    def test_missing_tag_is_reported_not_guessed(self):
        fetcher = Fetcher(error=http_error(404, "Not Found"))
        rows = {row["path"]: row for row in self.read("1.99.0", fetcher)}
        self.assertEqual(len(rows), 2)
        changelog = rows["CHANGELOG.md"]
        self.assertEqual((changelog["source"], changelog["status"]),
                         (gsd_docs.SOURCE_UNVERIFIED, "not_found_at_tag"))
        config = rows["docs/CONFIGURATION.md"]
        self.assertEqual((config["source"], config["status"], config["note"]),
                         (gsd_docs.SOURCE_UNVERIFIED, "no_installed_copy", "not_found_at_tag"))
        for row in rows.values():
            self.assertIsNone(row["text"])
        self.assertEqual(len(fetcher.calls), 2)
        for url in fetcher.calls:
            self.assertIn("/v1.99.0/", url)
        self.assertFalse(os.path.exists(os.path.join(self.project, ".aikit")))

    def test_a_page_missing_at_a_real_tag_falls_back_to_the_installed_copy(self):
        root = os.path.join(self.project, "installed")
        os.makedirs(os.path.join(root, "references"))
        os.makedirs(os.path.join(root, "workflows"))
        with open(os.path.join(root, "references", "planning-config.md"), "w",
                  encoding="utf-8") as handle:
            handle.write("planning text")
        with open(os.path.join(root, "workflows", "settings.md"), "w",
                  encoding="utf-8") as handle:
            handle.write("settings text")

        def only_the_changelog(url):
            if url == gsd_docs.tag_url("1.22.0", "CHANGELOG.md"):
                return CHANGELOG.encode("utf-8")
            raise http_error(404, "Not Found")

        rows = {row["path"]: row for row in self.read("1.22.0", only_the_changelog,
                                                       installed_root=root)}
        self.assertEqual(rows["CHANGELOG.md"]["status"], "fetched")
        config = rows["docs/CONFIGURATION.md"]
        self.assertEqual((config["source"], config["status"], config["text"]),
                         (gsd_docs.SOURCE_INSTALLED, "not_found_at_tag",
                          "planning text\n\nsettings text"))
        missing = {row["path"]: row for row in self.read(
            "1.99.0", Fetcher(error=http_error(404, "Not Found")), installed_root=root)}
        self.assertEqual(missing["CHANGELOG.md"]["status"], "not_found_at_tag")
        self.assertEqual((missing["docs/CONFIGURATION.md"]["source"],
                          missing["docs/CONFIGURATION.md"]["status"]),
                         (gsd_docs.SOURCE_INSTALLED, "not_found_at_tag"))

    def test_offline_with_a_warm_cache_reads_the_cache(self):
        self.read("1.22.0", Fetcher(bodies("1.22.0")))
        rows = self.read("1.22.0", no_fetch, offline=True)
        self.assertEqual(len(rows), 2)
        for row in rows:
            self.assertEqual(row["source"], gsd_docs.SOURCE_CACHED)
            self.assertEqual(row["status"], "cached")

    def test_unreachable_falls_back_with_its_reason(self):
        root = os.path.join(self.project, "installed")
        os.makedirs(os.path.join(root, "references"))
        os.makedirs(os.path.join(root, "workflows"))
        with open(os.path.join(root, "references", "planning-config.md"), "w",
                  encoding="utf-8") as handle:
            handle.write("planning text")
        with open(os.path.join(root, "workflows", "settings.md"), "w",
                  encoding="utf-8") as handle:
            handle.write("settings text")
        fetcher = Fetcher(error=urllib.error.URLError("down"))
        rows = {row["path"]: row for row in self.read("1.22.0", fetcher, installed_root=root)}
        changelog = rows["CHANGELOG.md"]
        self.assertEqual(changelog["status"], "no_installed_copy")
        self.assertEqual(changelog["note"], "unreachable")
        config = rows["docs/CONFIGURATION.md"]
        self.assertEqual(config["source"], gsd_docs.SOURCE_INSTALLED)
        self.assertEqual(config["status"], "unreachable")

    def test_over_cap_and_bad_encoding_fall_back_and_cache_nothing(self):
        over = b"x" * (gsd_docs.MAX_BYTES + 1)
        first = Fetcher({url: over for url in bodies("1.22.0")})
        rows = {row["path"]: row for row in self.read("1.22.0", first)}
        self.assertEqual(rows["CHANGELOG.md"]["status"], "no_installed_copy")
        self.assertEqual(rows["CHANGELOG.md"]["note"], "too_large")
        self.assertFalse(os.path.exists(
            os.path.join(self.project, ".aikit", "gsd-docs", "1.22.0")))
        project = tempfile.mkdtemp(prefix="aikit-docs-")
        self.addCleanup(shutil.rmtree, project)
        bad = b"\xff\xfe\xfa"
        second = Fetcher({url: bad for url in bodies("1.22.0")})
        rows = {row["path"]: row for row in gsd_docs.read_docs(
            gsd_docs.DocsRequest(project, "1.22.0", None, False, second))}
        self.assertEqual(rows["CHANGELOG.md"]["status"], "no_installed_copy")
        self.assertEqual(rows["CHANGELOG.md"]["note"], "bad_encoding")
        self.assertFalse(os.path.exists(
            os.path.join(project, ".aikit", "gsd-docs", "1.22.0")))

    def test_no_installed_root_leaves_config_unverified(self):
        rows = {row["path"]: row for row in self.read(
            "1.22.0", no_fetch, offline=True, installed_root=None)}
        config = rows["docs/CONFIGURATION.md"]
        self.assertEqual(config["source"], gsd_docs.SOURCE_UNVERIFIED)
        self.assertEqual(config["status"], "no_installed_copy")
        self.assertEqual(config["note"], "offline")

    def test_one_installed_page_is_enough(self):
        root = os.path.join(self.project, "installed")
        os.makedirs(os.path.join(root, "references"))
        page = "one page"
        with open(os.path.join(root, "references", "planning-config.md"), "w",
                  encoding="utf-8") as handle:
            handle.write(page)
        rows = {row["path"]: row for row in self.read(
            "1.22.0", no_fetch, offline=True, installed_root=root)}
        config = rows["docs/CONFIGURATION.md"]
        self.assertEqual(config["source"], gsd_docs.SOURCE_INSTALLED)
        self.assertEqual(config["text"], page)

    def test_prerelease_and_build_versions_get_their_own_tag_and_folder(self):
        prerelease = Fetcher(bodies("1.7.0-rc.6"))
        self.read("1.7.0-rc.6", prerelease)
        self.assertEqual(prerelease.calls, [
            gsd_docs.tag_url("1.7.0-rc.6", "CHANGELOG.md"),
            gsd_docs.tag_url("1.7.0-rc.6", "docs/CONFIGURATION.md")])
        for url in prerelease.calls:
            self.assertTrue(url.endswith("/v1.7.0-rc.6/" + url.rsplit("/v1.7.0-rc.6/", 1)[1]))
        self.assertTrue(os.path.isdir(
            os.path.join(self.project, ".aikit", "gsd-docs", "1.7.0-rc.6")))
        build = Fetcher(bodies("1.2.3+build.5"))
        self.read("1.2.3+build.5", build)
        self.assertEqual(len(build.calls), 2)
        for url in build.calls:
            self.assertIn("/v1.2.3%2Bbuild.5/", url)
        self.assertTrue(os.path.isdir(
            os.path.join(self.project, ".aikit", "gsd-docs", "1.2.3+build.5")))

    def test_utf8_text_round_trips(self):
        self.read("1.22.0", Fetcher(bodies("1.22.0")))
        cached = os.path.join(self.project, ".aikit", "gsd-docs", "1.22.0", "CHANGELOG.md")
        with open(cached, "rb") as handle:
            self.assertEqual(handle.read(), CHANGELOG.encode("utf-8"))
        rows = {row["path"]: row for row in self.read("1.22.0", no_fetch)}
        self.assertEqual(rows["CHANGELOG.md"]["text"], CHANGELOG)


class TestCacheSafety(_ProjectCase):
    def cache_folder(self):
        return os.path.join(self.project, ".aikit", "gsd-docs", "1.22.0")

    def meta_path(self):
        return os.path.join(self.cache_folder(), "meta.json")

    def load_meta(self):
        with open(self.meta_path(), encoding="utf-8") as handle:
            return json.load(handle)

    def write_meta(self, meta):
        with open(self.meta_path(), "w", encoding="utf-8") as handle:
            json.dump(meta, handle)

    def test_meta_with_another_tag_is_a_miss(self):
        self.read("1.22.0", Fetcher(bodies("1.22.0")))
        meta = self.load_meta()
        meta["tag"] = "v1.21.0"
        self.write_meta(meta)
        fetcher = Fetcher(bodies("1.22.0"))
        rows = {row["path"]: row for row in self.read("1.22.0", fetcher)}
        expected = [gsd_docs.tag_url("1.22.0", p) for p in gsd_docs.DOC_PATHS]
        self.assertEqual(fetcher.calls, expected)
        for path in gsd_docs.DOC_PATHS:
            self.assertEqual(rows[path]["status"], "fetched")
        self.assertEqual(self.load_meta()["tag"], "v1.22.0")

    def test_oversized_cached_file_is_a_miss(self):
        big = CHANGELOG + "x" * 5000
        self.read("1.22.0", Fetcher({
            gsd_docs.tag_url("1.22.0", "CHANGELOG.md"): big.encode("utf-8"),
            gsd_docs.tag_url("1.22.0", "docs/CONFIGURATION.md"): CONFIG.encode("utf-8")}))
        meta_size = os.path.getsize(self.meta_path())
        self.assertLess(meta_size, 4000)
        with mock.patch.object(gsd_docs, "MAX_BYTES", 4000):
            rows = {row["path"]: row for row in self.read("1.22.0", no_fetch, offline=True)}
        self.assertEqual(rows["docs/CONFIGURATION.md"]["status"], "cached")
        changelog = rows["CHANGELOG.md"]
        self.assertEqual(changelog["status"], "no_installed_copy")
        self.assertEqual(changelog["note"], "offline")
        self.assertNotEqual(changelog["status"], "cached")

    def test_interrupted_publish_is_a_miss(self):
        real = cache.cache_write_text

        def flaky(path, text, mode=None):
            if path.endswith("meta.json"):
                raise OSError("disk full")
            return real(path, text, mode)

        with mock.patch.object(cache, "cache_write_text", side_effect=flaky):
            rows = {row["path"]: row for row in self.read("1.22.0", Fetcher(bodies("1.22.0")))}
        for path, text in (("CHANGELOG.md", CHANGELOG), ("docs/CONFIGURATION.md", CONFIG)):
            row = rows[path]
            self.assertEqual(row["status"], "fetched")
            self.assertEqual(row["text"], text)
            self.assertIsNone(row["cache_path"])
            self.assertEqual(row["note"], "cache write failed")
        fetcher = Fetcher(bodies("1.22.0"))
        self.read("1.22.0", fetcher)
        self.assertEqual(len(fetcher.calls), 2)

    def test_dropped_meta_row_is_a_refetch(self):
        self.read("1.22.0", Fetcher(bodies("1.22.0")))
        meta = self.load_meta()
        del meta["files"]["CHANGELOG.md"]
        self.write_meta(meta)
        fetcher = Fetcher(bodies("1.22.0"))
        rows = {row["path"]: row for row in self.read("1.22.0", fetcher)}
        self.assertEqual(fetcher.calls, [gsd_docs.tag_url("1.22.0", "CHANGELOG.md")])
        self.assertEqual(rows["docs/CONFIGURATION.md"]["status"], "cached")

    def test_tampered_cache_is_a_miss_and_refetches(self):
        self.read("1.22.0", Fetcher(bodies("1.22.0")))
        cached = os.path.join(self.cache_folder(), "CHANGELOG.md")
        with open(cached, "rb") as handle:
            original = handle.read()
        with open(cached, "wb") as handle:
            handle.write(original[: len(original) // 2])
        fetcher = Fetcher(bodies("1.22.0"))
        rows = {row["path"]: row for row in self.read("1.22.0", fetcher)}
        self.assertEqual(fetcher.calls, [gsd_docs.tag_url("1.22.0", "CHANGELOG.md")])
        self.assertEqual(rows["CHANGELOG.md"]["status"], "fetched")
        self.assertEqual(rows["docs/CONFIGURATION.md"]["status"], "cached")

    def test_missing_meta_is_a_miss(self):
        self.read("1.22.0", Fetcher(bodies("1.22.0")))
        os.remove(self.meta_path())
        fetcher = Fetcher(bodies("1.22.0"))
        self.read("1.22.0", fetcher)
        expected = [gsd_docs.tag_url("1.22.0", p) for p in gsd_docs.DOC_PATHS]
        self.assertEqual(fetcher.calls, expected)

    def test_deeply_nested_meta_is_a_miss(self):
        self.read("1.22.0", Fetcher(bodies("1.22.0")))
        with open(self.meta_path(), "w", encoding="utf-8") as handle:
            handle.write("[" * 100000)
        rows = self.read("1.22.0", no_fetch, offline=True)
        self.assertEqual(len(rows), 2)
        for row in rows:
            self.assertNotEqual(row["status"], "cached")
            self.assertEqual(row["status"], "no_installed_copy")
            self.assertEqual(row["note"], "offline")

    def test_every_write_goes_through_the_atomic_writer(self):
        with mock.patch.object(cache, "cache_write_text", wraps=cache.cache_write_text) as spy:
            self.read("1.22.0", Fetcher(bodies("1.22.0")))
        written = [call.args[0] for call in spy.call_args_list]
        folder = self.cache_folder()
        self.assertIn(os.path.join(folder, "CHANGELOG.md"), written)
        self.assertIn(os.path.join(folder, "docs", "CONFIGURATION.md"), written)
        self.assertIn(os.path.join(folder, "meta.json"), written)
        leftovers = []
        for dirpath, _dirnames, filenames in os.walk(folder):
            leftovers.extend(
                os.path.join(dirpath, name) for name in filenames if name.endswith(".tmp"))
        self.assertEqual(leftovers, [])

    def test_missing_cache_module_still_returns_the_text(self):
        with mock.patch.object(gsd_catalog, "load_ai_kit_spec_module", return_value=None):
            rows = self.read("1.22.0", Fetcher(bodies("1.22.0")))
        fixtures = {"CHANGELOG.md": CHANGELOG, "docs/CONFIGURATION.md": CONFIG}
        self.assertEqual(len(rows), 2)
        for row in rows:
            self.assertEqual(row["status"], "fetched")
            self.assertEqual(row["text"], fixtures[row["path"]])
            self.assertIsNone(row["cache_path"])
            self.assertEqual(row["note"], "cache unavailable")
        self.assertFalse(os.path.exists(os.path.join(self.project, ".aikit")))

    def test_module_runs_nothing(self):
        with open(gsd_docs.__file__, encoding="utf-8") as handle:
            source = handle.read()
        for token in ("subprocess", "os.system", "eval(", "exec("):
            self.assertNotIn(token, source)


REGISTRY_DOC = json.dumps({"name": "@opengsd/gsd-core", "version": "1.23.0"}).encode("utf-8")


class TestLatestVersion(unittest.TestCase):
    def test_offline_fetches_nothing(self):
        self.assertEqual(
            gsd_docs.latest_version(True, no_fetch),
            {"version": None, "source": gsd_docs.SOURCE_UNVERIFIED, "status": "offline"})

    def test_registry_version(self):
        fetcher = Fetcher({gsd_docs.REGISTRY_LATEST_URL: REGISTRY_DOC})
        self.assertEqual(
            gsd_docs.latest_version(False, fetcher),
            {"version": "1.23.0", "source": "registry", "status": "ok"})
        self.assertEqual(fetcher.calls, [gsd_docs.REGISTRY_LATEST_URL])

    def test_invalid_registry_version_is_refused(self):
        for version in ("latest", "../x"):
            with self.subTest(version=version):
                body = json.dumps({"version": version}).encode("utf-8")
                fetcher = Fetcher({gsd_docs.REGISTRY_LATEST_URL: body})
                got = gsd_docs.latest_version(False, fetcher)
                self.assertEqual(got["status"], "invalid_version")
                self.assertIsNone(got["version"])

    def test_bad_body(self):
        for raw in (b"not json", b"[1]", b"[" * 100000):
            with self.subTest(raw=raw[:12]):
                fetcher = Fetcher({gsd_docs.REGISTRY_LATEST_URL: raw})
                got = gsd_docs.latest_version(False, fetcher)
                self.assertEqual(got["status"], "bad_json")

    def test_unreachable_registry(self):
        fetcher = Fetcher(error=urllib.error.URLError("down"))
        got = gsd_docs.latest_version(False, fetcher)
        self.assertEqual(got["status"], "unreachable")


class TestKeySource(_ProjectCase):
    def installed_root(self):
        root = os.path.join(self.project, "installed")
        os.makedirs(os.path.join(root, "references"))
        os.makedirs(os.path.join(root, "workflows"))
        with open(os.path.join(root, "references", "planning-config.md"), "w",
                  encoding="utf-8") as handle:
            handle.write("| `granularity` | string |")
        with open(os.path.join(root, "workflows", "settings.md"), "w",
                  encoding="utf-8") as handle:
            handle.write("`workflow.ui_review` \u2014 run visual audit")
        return root

    def test_cached_tagged_page_wins(self):
        self.read("1.22.0", Fetcher(bodies("1.22.0")))
        root = self.installed_root()
        with mock.patch.object(
                gsd_docs, "fetch_text", side_effect=AssertionError("key_source fetched")):
            self.assertEqual(
                gsd_docs.key_source(self.project, "1.22.0", root, "workflow.mvp_mode"),
                gsd_docs.SOURCE_CACHED)

    def test_installed_page_when_the_cache_lacks_the_key(self):
        root = self.installed_root()
        with mock.patch.object(
                gsd_docs, "fetch_text", side_effect=AssertionError("key_source fetched")):
            self.assertEqual(
                gsd_docs.key_source(self.project, "1.22.0", root, "granularity"),
                gsd_docs.SOURCE_INSTALLED)
            self.assertEqual(
                gsd_docs.key_source(self.project, "1.22.0", root, "workflow.ui_review"),
                gsd_docs.SOURCE_INSTALLED)

    def test_unverified_when_nobody_documents_it(self):
        root = self.installed_root()
        with mock.patch.object(
                gsd_docs, "fetch_text", side_effect=AssertionError("key_source fetched")):
            self.assertEqual(
                gsd_docs.key_source(self.project, "1.22.0", root, "git.base_branch"),
                gsd_docs.SOURCE_UNVERIFIED)
            self.assertEqual(
                gsd_docs.key_source(self.project, "1.22.0", None, "granularity"),
                gsd_docs.SOURCE_UNVERIFIED)
            self.assertEqual(
                gsd_docs.key_source(self.project, "../x", root, "granularity"),
                gsd_docs.SOURCE_INSTALLED)

    def test_tampered_cache_is_not_tagged(self):
        self.read("1.22.0", Fetcher(bodies("1.22.0")))
        cached = os.path.join(
            self.project, ".aikit", "gsd-docs", "1.22.0", "docs", "CONFIGURATION.md")
        with open(cached, "wb") as handle:
            handle.write(b"other bytes")
        with mock.patch.object(
                gsd_docs, "fetch_text", side_effect=AssertionError("key_source fetched")):
            self.assertEqual(
                gsd_docs.key_source(self.project, "1.22.0", None, "workflow.mvp_mode"),
                gsd_docs.SOURCE_UNVERIFIED)

    def test_prefix_only_match_is_unverified(self):
        root = os.path.join(self.project, "prefix-only")
        os.makedirs(os.path.join(root, "workflows"))
        with open(os.path.join(root, "workflows", "settings.md"), "w",
                  encoding="utf-8") as handle:
            handle.write("`workflow.ui_review_extra` \u2014 extra audit")
        with mock.patch.object(
                gsd_docs, "fetch_text", side_effect=AssertionError("key_source fetched")):
            self.assertEqual(
                gsd_docs.key_source(self.project, "1.22.0", root, "workflow.ui_review"),
                gsd_docs.SOURCE_UNVERIFIED)
            self.assertEqual(
                gsd_docs.key_source(self.project, "1.22.0", root, "workflow.ui_review_extra"),
                gsd_docs.SOURCE_INSTALLED)


class TestGitignoreHint(_ProjectCase):
    def test_hint_is_a_suggestion_only(self):
        self.assertEqual(gsd_docs.GITIGNORE_HINT, ".aikit/")
        self.read("1.22.0", Fetcher(bodies("1.22.0")))
        self.assertFalse(os.path.exists(os.path.join(self.project, ".gitignore")))


if __name__ == "__main__":
    unittest.main()
