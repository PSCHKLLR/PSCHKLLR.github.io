import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch
from urllib.error import HTTPError

from validate import MAX_ATTEMPTS, check_project_link, inspect_site


class SiteValidationTests(unittest.TestCase):
    def test_ignores_astro_source_and_build_output(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            generated = root / "_astro" / "dist"
            generated.mkdir(parents=True)
            (generated / "index.html").write_text("<p>Preview output</p>")
            self.assertEqual([], inspect_site(root)[0])

    def test_collects_external_index_links_for_public_checks(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            sdk = root / "docs" / "sdk"
            sdk.mkdir(parents=True)
            (root / "llms.txt").write_text("- [Source](https://github.com/example/sdk)\n")
            (sdk / "llms.txt").write_text(
                "- [Package](https://pub.dev/packages/sdk/versions/1.0.0)\n"
                "- [Installation](https://pschkllr.github.io/docs/sdk/installation/index.md)\n"
            )
            self.assertEqual(inspect_site(root)[1], {
                "https://github.com/example/sdk", "https://pub.dev/packages/sdk/versions/1.0.0",
            })

    def test_google_verification_requires_matching_root_file_and_text(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            file = root / "google0123456789abcdef.html"
            file.write_text(f"google-site-verification: {file.name}")
            self.assertEqual([], inspect_site(root)[0])
            file.write_text("google-site-verification: google0000000000000000.html")
            self.assertIn("Invalid Google site verification", inspect_site(root)[0][0])
            file.rename(root / "index.html")
            self.assertIn("expected-doctype", inspect_site(root)[0][0])

    def test_checks_cross_page_anchors_and_versioned_assets(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "index.html").write_text(
                '<!doctype html><title>Portfolio</title><main id="projects"></main>'
            )
            (root / "404.html").write_text(
                '<!doctype html><title>Missing page</title>'
                '<link rel="stylesheet" href="/style.css?v=3">'
                '<a href="/#projects">Projects</a>'
            )
            (root / "style.css").touch()
            self.assertEqual([], inspect_site(root)[0])

            (root / "style.css").unlink()
            (root / "index.html").write_text(
                '<!doctype html><title>Portfolio</title><main id="old-id"></main>'
            )
            problems, _ = inspect_site(root)
            self.assertTrue(any("/style.css?v=3" in problem for problem in problems))
            self.assertTrue(any("/#projects" in problem for problem in problems))

    def test_documentation_requires_one_matching_distinct_description_per_page(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            archive = root / "docs/archive/index.html"
            archive.parent.mkdir(parents=True)
            title = "<!doctype html><title>Guide</title>"
            search = '<meta name="description" content="Public guide">'
            sharing = '<meta property="og:description" content="Public guide">'
            (root / "docs/index.html").write_text(title + search + sharing)
            for tags in (search, sharing, search * 2 + sharing, search + sharing * 2,
                         (search + sharing).replace("Public guide", "   "),
                         search + sharing.replace("Public guide", "Other guide"),
                         search + sharing):
                with self.subTest(tags=tags):
                    archive.write_text(title + tags)
                    problems, _ = inspect_site(root)
                    self.assertTrue(any("description" in problem for problem in problems), problems)

            archive.write_text(title + (search + sharing).replace("Public guide", "Earlier work"))
            self.assertEqual([], inspect_site(root)[0])

    def test_reports_html_parse_errors_and_duplicate_ids(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "index.html").write_text(
                '<!doctype html><title>Portfolio</title>'
                '<p id="same" class="first" class="second"></p><p id="same"></p>'
            )
            problems, _ = inspect_site(root)
            self.assertTrue(any("duplicate-attribute" in problem for problem in problems))
            self.assertTrue(any("Duplicate ID" in problem for problem in problems))


class ProjectLinkTests(unittest.TestCase):
    def setUp(self):
        self.url = "https://github.com/example/project"
        self.opener = Mock()

    def response(self, code, headers=None):
        return HTTPError(self.url, code, "", headers or {}, io.BytesIO())

    @patch("validate.time.sleep")
    def test_rate_limiting_warns_after_bounded_retries(self, sleep):
        self.opener.open.side_effect = [
            self.response(429, {"Retry-After": "120"}) for _ in range(MAX_ATTEMPTS)
        ]
        status, detail = check_project_link(self.opener, self.url)
        self.assertEqual("warning", status)
        self.assertIn("HTTP 429", detail)
        self.assertEqual(MAX_ATTEMPTS, self.opener.open.call_count)
        self.assertEqual([8, 8], [call.args[0] for call in sleep.call_args_list])

    def test_definitively_missing_link_is_an_error(self):
        self.opener.open.side_effect = self.response(404)
        self.assertEqual(("error", "HTTP 404"), check_project_link(self.opener, self.url))
        self.opener.open.assert_called_once()


if __name__ == "__main__":
    unittest.main()
