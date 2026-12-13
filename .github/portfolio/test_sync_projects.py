import base64
import hashlib
from io import BytesIO
import json
from pathlib import Path
import unittest
from unittest.mock import Mock
from urllib.error import HTTPError

from project_registry import load_registry
from public_api import GITHUB, MAX_RESPONSE, PUB, PublicAPI
from sync_metadata import metadata, package_info, verify_package
from sync_projects import MAX_FILE, MAX_FILES, fetch_files, reconcile

REPO = "example/sample"
ROOT = GITHUB + REPO
PROJECT = json.loads((Path(__file__).parent / "fixtures/registry.json").read_text())["base"]
STABLE = PROJECT | {"syncStrategy": "latest-release", "pubPackage": "sample"}
COMMIT = "a" * 40
TREE = "b" * 40
DOCS = "c" * 40
PUBLIC = "d" * 40
TAG = "e" * 40
CONTENT = b"---\ntitle: Setup\ndescription: Getting started\n---\n"
BLOB = hashlib.sha1(f"blob {len(CONTENT)}\0".encode() + CONTENT).hexdigest()


def tree(oid, name, child, mode="040000"):
    return {"sha": oid, "truncated": False, "tree": [
        {"path": name, "mode": mode, "sha": child, "size": len(CONTENT),
         "type": "tree" if mode == "040000" else "blob"},
    ]}


def responses():
    obj = {"type": "commit", "sha": COMMIT}
    return {
        ROOT: {"private": False, "visibility": "public", "full_name": REPO, "default_branch": "main",
               "stargazers_count": 0, "open_issues_count": 42},
        ROOT + "/releases/latest": {"draft": False, "prerelease": False, "tag_name": "v3.10.0",
                                    "published_at": "2026-12-01T10:00:00Z"},
        ROOT + "/git/ref/heads/main": {"ref": "refs/heads/main", "object": obj},
        ROOT + "/git/ref/tags/v3.10.0": {"ref": "refs/tags/v3.10.0", "object": {"type": "tag", "sha": TAG}},
        ROOT + "/git/tags/" + TAG: {"sha": TAG, "object": obj},
        ROOT + "/git/commits/" + COMMIT: {"sha": COMMIT, "tree": {"sha": TREE}},
        ROOT + "/git/trees/" + TREE: tree(TREE, "docs", DOCS),
        ROOT + "/git/trees/" + DOCS: tree(DOCS, "public", PUBLIC),
        ROOT + "/git/trees/" + PUBLIC: tree(PUBLIC, "installation.md", BLOB, "100644"),
        ROOT + "/git/blobs/" + BLOB: {"encoding": "base64", "sha": BLOB,
                                     "content": base64.b64encode(CONTENT).decode()},
        ROOT + "/license?ref=" + COMMIT: {"license": {"spdx_id": "MIT"}},
        PUB + "sample": {"name": "sample", "latest": {
            "version": "3.10.0", "pubspec": {"name": "sample", "version": "3.10.0",
                                            "flutter": {"plugin": {"platforms": {"web": {}, "ios": {}}}}}}},
    }


class ReconciliationTests(unittest.TestCase):
    def setUp(self):
        self.data = responses()
        self.api = Mock()
        self.api.get.side_effect = lambda url, **kwargs: self.data[url]

    def run_project(self, project=STABLE, prior=None, facts=None):
        return reconcile([project], prior or {}, facts or {}, api=self.api)

    def test_pinned_annotated_tag_and_no_churn(self):
        prior = {"sample": {"repository": REPO, "version": "3.9.0"}}
        staged, result = self.run_project(prior=prior)
        self.assertEqual(result, {"sample": "staged"})
        item = staged["sample"]
        self.assertEqual(item.contents, {"docs/public/installation.md": CONTENT})
        self.assertEqual(item.source["commit"], COMMIT)
        self.assertEqual(item.source["files"]["docs/public/installation.md"], hashlib.sha256(CONTENT).hexdigest())
        self.assertEqual(item.facts["stars"], 0)
        self.assertIsNone(item.facts["forks"])
        self.assertNotIn("issues", item.facts)
        self.assertEqual(item.facts["license"], "MIT")
        self.assertEqual(item.facts["package"]["platforms"], ["ios", "web"])
        self.assertEqual(item.facts["documented"], {"version": "3.10.0", "commit": COMMIT})
        self.assertEqual(item.facts["release"]["tag"], "v3.10.0")
        self.assertNotIn("status", item.facts)
        args = {"prior": {"sample": item.source}, "facts": {"sample": item.facts}}
        self.assertEqual(self.run_project(**args), (staged, {"sample": "unchanged"}))
        self.data[ROOT]["forks_count"] = 0
        self.assertEqual(self.run_project(**args)[1]["sample"], "staged")

    def test_lightweight_tag_and_targeted_selection(self):
        self.data[ROOT + "/git/ref/tags/v3.10.0"]["object"] = {"type": "commit", "sha": COMMIT}
        other = PROJECT | {"slug": "other", "repository": "example/other"}
        staged, report = reconcile([STABLE, other], {}, {}, target="sample", api=self.api)
        self.assertEqual(report, {"sample": "staged"})
        self.assertEqual(staged["sample"].source["commit"], COMMIT)
        self.assertNotIn(ROOT + "/git/tags/" + TAG, [c.args[0] for c in self.api.get.call_args_list])

    def test_manual_and_unregistered_never_request(self):
        disabled = [project | {"syncEnabled": False} for project in load_registry()]
        self.assertFalse(reconcile(disabled, {}, {}, api=self.api)[0])
        with self.assertRaises(ValueError):
            reconcile([PROJECT], {}, {}, target="unknown", api=self.api)
        self.api.get.assert_not_called()

    def test_default_branch_pinned_once_and_unreleased(self):
        self.data[ROOT + "/releases/latest"] = None
        self.data[ROOT + "/license?ref=" + COMMIT] = None
        item = self.run_project(PROJECT)[0]["sample"]
        self.assertIsNone(item.facts["documented"]["version"])
        self.assertIsNone(item.facts["license"])
        self.assertEqual(item.source["ref"], "main")
        self.assertEqual(item.source["strategy"], "default-branch")
        self.data[ROOT + "/git/ref/heads/main"]["object"]["sha"] = "f" * 40
        self.assertEqual(item.source["commit"], COMMIT)
        self.assertFalse(self.run_project(PROJECT)[0])

    def test_downgrade_moved_tag_and_unavailable_package(self):
        for number, reason in [("4.0.0", "downgrade"), ("3.10.0", "moved")]:
            prior = {"sample": {"repository": REPO, "version": number, "ref": "v" + number,
                                "commit": "f" * 40}}
            self.assertIn(reason, self.run_project(prior=prior)[1]["sample"])
        self.data[PUB + "sample"] = None
        self.assertIn("unavailable", self.run_project()[1]["sample"])
        self.assertFalse(any("heads/" in call.args[0] for call in self.api.get.call_args_list))

    def test_package_disagreement_and_documentation_are_independent(self):
        latest = self.data[PUB + "sample"]["latest"]
        latest["version"] = latest["pubspec"]["version"] = "3.9.0"
        self.assertIn("disagree", self.run_project()[1]["sample"])
        pkg = package_info("sample", self.data[PUB + "sample"])
        previous = {"version": "3.8.0", "commit": COMMIT}
        facts = metadata(self.data[ROOT], {"version": "3.10.0"}, pkg, None, previous)
        self.assertEqual(facts["documented"]["version"], "3.8.0")
        self.assertEqual(facts["package"]["version"], "3.9.0")
        with self.assertRaises(ValueError):
            verify_package(facts["release"], pkg)

    def test_invalid_or_incomplete_inputs_never_fall_back(self):
        for path, patch_data in [
            ("", {"private": True}), ("", {"visibility": "private"}), ("", {"full_name": "other/repo"}),
            ("/releases/latest", {"draft": True}), ("/releases/latest", {"prerelease": True}),
            ("/releases/latest", {"tag_name": "v3.10.0-beta"}),
            ("/git/trees/" + DOCS, {"truncated": True}), ("/git/trees/" + DOCS, {"tree": []}),
            ("/git/blobs/" + BLOB, {"content": "eA=="}),
        ]:
            with self.subTest(path=path, patch=patch_data):
                self.data = responses()
                self.data[ROOT + path].update(patch_data)
                self.assertFalse(self.run_project()[0])
        for patch_data in [{"mode": "120000"}, {"size": MAX_FILE + 1}, {"mode": "100755"}]:
            self.data = responses()
            self.data[ROOT + "/git/trees/" + PUBLIC]["tree"][0].update(patch_data)
            self.assertFalse(self.run_project()[0])
        with self.assertRaises(ValueError):
            fetch_files(self.api, ROOT, COMMIT, ["file"] * (MAX_FILES + 1))

    def test_mixed_success_preserves_failed_project(self):
        other = PROJECT | {"slug": "other", "repository": "example/other"}
        prior = {"other": {"repository": "example/other", "files": {"old.md": "hash"}}}
        facts = {"other": {"stars": 4}}
        before = json.dumps([prior, facts])

        def partial(url, **kwargs):
            if url not in self.data:
                raise TimeoutError("sensitive")
            return self.data[url]

        self.api.get.side_effect = partial
        staged, report = reconcile([STABLE, other], prior, facts, api=self.api)
        self.assertEqual(list(staged), ["sample"])
        self.assertTrue(report["other"].startswith("failed:"))
        self.assertNotIn("sensitive", str(report))
        self.assertEqual(json.dumps([prior, facts]), before)


class TransportTests(unittest.TestCase):
    def setUp(self):
        self.opener = Mock()
        self.sleep = Mock()
        self.api = PublicAPI(self.opener, self.sleep)

    def test_timeout_rate_limit_and_bounded_retry(self):
        response = BytesIO(b"{}")
        response.headers = {}
        self.opener.open.side_effect = [TimeoutError(), HTTPError(ROOT, 429, "", {"Retry-After": "3"}, None),
                                        response]
        self.assertEqual(self.api.get(ROOT), {})
        self.assertEqual([call.args[0] for call in self.sleep.call_args_list], [1, 3])
        self.assertEqual(self.opener.open.call_args.kwargs["timeout"], 10)
        self.opener.open.side_effect = TimeoutError()
        with self.assertRaises(ValueError):
            self.api.get(ROOT)
        self.assertEqual(self.opener.open.call_count, 6)

    def test_partial_responses_and_unexpected_hosts(self):
        for body, headers in [(b"{}", {"Link": '<next>; rel="next"'}), (b"x" * (MAX_RESPONSE + 1), {})]:
            response = BytesIO(body)
            response.headers = headers
            self.opener.open.return_value = response
            with self.assertRaises(ValueError):
                self.api.get(ROOT)
        with self.assertRaises(ValueError):
            self.api.get("https://example.org/")
        self.opener.open.side_effect = HTTPError(ROOT, 404, "", {}, None)
        self.assertIsNone(self.api.get(ROOT, optional=True))
        with self.assertRaises(ValueError):
            self.api.get(ROOT)
