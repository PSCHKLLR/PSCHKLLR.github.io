from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock

from PIL import Image

from sync_docs import DOCS, ASSETS, digest, parse_page, plan_project, prepare
from sync_projects import Candidate, MAX_FILE, fetch_files
from test_sync_projects import COMMIT, PROJECT, PUBLIC, ROOT, responses

SETUP = "docs/public/installation.md"
HELP = "docs/public/troubleshooting.md"
IMAGE = "docs/public/assets/example.png"
SETUP_OUT = f"{DOCS}/sample/installation.md"
HELP_OUT = f"{DOCS}/sample/offline-and-errors.md"
IMAGE_OUT = f"{ASSETS}/sample/setup.png"
HEADER = b"---\ntitle: Setup\ndescription: A short example.\n---\n"
PAGE = HEADER + b"## Start\n\nRun the example.\n"


def fixture(files, removed=frozenset()):
    project = PROJECT | {"include": list(files)}
    if HELP in files:
        project["routeMap"] = {HELP: "offline-and-errors"}
    if IMAGE in files:
        project["assetMap"] = {IMAGE: "setup.png"}
    source = {
        "repository": project["repository"], "ref": "main", "commit": COMMIT,
        "strategy": "default-branch", "version": None,
        "files": {key: digest(data) for key, data in files.items()},
        "routeMap": project.get("routeMap", {}), "assetMap": project.get("assetMap", {}),
    }
    return project, Candidate(source, files, {"stars": 0}, removed)


class ImportTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.page = self.root / SETUP_OUT
        self.page.parent.mkdir(parents=True)

    def plan(self, files, previous=None, approvals=None, removed=frozenset()):
        return plan_project(self.root, *fixture(files, removed), previous or {}, approvals or {})

    def test_structural_render_rewrites_aliases_assets_references_and_source(self):
        buffer = BytesIO()
        Image.new("RGB", (2, 2)).save(buffer, "PNG")
        page = HEADER + b"""## Start

[Offline](troubleshooting.md#after-a-restart)
[Retry][ref]
![A setup screen](assets/example.png)
[Source](example.dart#L3)
[Library](https://github.com/example/sample/blob/main/lib/sample.dart)

[ref]: troubleshooting.md#after-a-restart

| Message | Action |
| --- | --- |
| Offline | Retry |

~~~dart
import 'example.dart';
print('[Offline](troubleshooting.md)');
~~~
"""
        files = {SETUP: page, HELP: HEADER + b"## After a restart\n", IMAGE: buffer.getvalue() + b"trailer"}
        plan = self.plan(files)
        rendered = plan.writes[SETUP_OUT].decode()
        self.assertEqual(rendered.count("/docs/sample/offline-and-errors/#after-a-restart"), 2)
        self.assertIn("/project-assets/sample/setup.png", rendered)
        self.assertIn(f"https://github.com/example/sample/blob/{COMMIT}/docs/public/example.dart#L3", rendered)
        self.assertIn(f"https://github.com/example/sample/blob/{COMMIT}/lib/sample.dart", rendered)
        self.assertIn("print('[Offline](troubleshooting.md)');", rendered)
        self.assertIn("table_open", [t.type for t in parse_page(plan.writes[SETUP_OUT])[2]])
        self.assertNotIn(b"trailer", plan.writes[IMAGE_OUT])
        self.assertEqual(plan.manifest["outputs"][HELP_OUT]["owner"], "sample")
        self.assertEqual(plan, self.plan(files))
        for path, data in plan.writes.items():
            file = self.root / path
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_bytes(data)
        second = self.plan(files, plan.manifest)
        self.assertEqual(second.manifest, plan.manifest)
        self.assertEqual(second.writes, {})
        self.assertEqual(second.removals, [])

    def test_install_pin_uses_the_mapped_package_and_destination(self):
        old = PAGE + b"\n```sh\ndart pub add my_package:3.1.1\n```\n"
        setup = "docs/public/setup.md"
        project, candidate = fixture({setup: old, HELP: old})
        project.update(pubPackage="my_package", syncStrategy="latest-release")
        project["routeMap"][setup] = "installation"
        candidate.source.update(strategy="latest-release", ref="v3.1.2", version="3.1.2")
        with self.assertRaisesRegex(ValueError, "install version"):
            plan_project(self.root, project, candidate, {}, {})

        current = PAGE + b"\n```sh\ndart pub add my_package:3.1.2\nflutter pub add other:1.0.0\n```\n"
        candidate.contents[setup] = current
        candidate.source["files"][setup] = digest(current)
        plan = plan_project(self.root, project, candidate, {}, {})
        self.assertIn(b"my_package:3.1.2", plan.writes[SETUP_OUT])
        self.assertIn(b"my_package:3.1.1", plan.writes[HELP_OUT])

    def test_rejects_unsafe_or_malformed_markdown(self):
        for body in [
            b"<script>alert(1)</script>", b"import Example from 'x'", b"export const x = true",
            b"Inline <img src='x'>", b"{component()}", b"# Top level", b"## ",
            b"[link](javascript:alert(1))", b"[link](data:text/html,bad)", b"[link](//host/path)",
            b"[link](../other.md)", b"[link](%2e%2e/other.md)", b"[link](/other.md)",
            b"[link](#missing)", b"[link](missing.md)", b"![a](https://example.org/a.png)",
            b"~~~js\nunfinished", b"~~~js {1}\noptions\n~~~",
            b"| A | B |\n|---|---|\n| one | two | three |",
        ]:
            with self.subTest(body=body), self.assertRaises(ValueError):
                self.plan({SETUP: HEADER + body})
        for data in [b"no frontmatter", HEADER, HEADER.replace(b"title:", b"description:") + PAGE,
                     HEADER.replace(b"Setup", b"!tag") + PAGE, PAGE.replace(b"Setup", b""),
                     HEADER + b"a" * MAX_FILE, HEADER + b"\xff"]:
            with self.assertRaises(ValueError):
                self.plan({SETUP: data})
        with self.assertRaises(OSError):
            self.plan({SETUP: PAGE, IMAGE: b"<svg onload='x'/>"})

    def test_handoff_requires_both_hashes_and_never_takes_mdx(self):
        original = self.plan({SETUP: PAGE})
        self.page.write_bytes(b"local text")
        with self.assertRaises(ValueError):
            self.plan({SETUP: PAGE})
        approval = {"handoff": {SETUP_OUT: {"local": digest(self.page.read_bytes()),
                                           "incoming": digest(original.writes[SETUP_OUT])}}}
        self.assertEqual(self.plan({SETUP: PAGE}, approvals=approval), original)
        with self.assertRaises(ValueError):
            self.plan({SETUP: PAGE + b"new"}, approvals=approval)
        self.page.with_suffix(".mdx").write_text("local component")
        with self.assertRaises(ValueError):
            self.plan({SETUP: PAGE}, approvals=approval)
        self.assertEqual(self.page.read_bytes(), b"local text")

    def test_symlinks_collisions_and_changed_inputs(self):
        self.page.symlink_to(self.root / "other")
        with self.assertRaises(ValueError):
            self.plan({SETUP: PAGE})
        project, candidate = fixture({SETUP: PAGE, HELP: PAGE})
        project["routeMap"][HELP] = "installation"
        with self.assertRaises(ValueError):
            plan_project(self.root, project, candidate, {}, {})
        project, candidate = fixture({HELP: PAGE})
        candidate.contents[HELP] += b"changed"
        with self.assertRaises(ValueError):
            plan_project(self.root, project, candidate, {}, {})

    def test_retirement_requires_complete_proof_review_and_unmodified_output(self):
        original = self.plan({SETUP: PAGE, HELP: PAGE})
        for path, data in original.writes.items():
            (self.root / path).write_bytes(data)
        approval = {"retire": {HELP_OUT: {"sha256": digest(original.writes[HELP_OUT]),
                                         "replacement": SETUP_OUT}}}
        with self.assertRaises(ValueError):
            self.plan({SETUP: PAGE}, original.manifest, approval)
        with self.assertRaises(ValueError):
            self.plan({SETUP: PAGE}, original.manifest, removed={HELP})
        plan = self.plan({SETUP: PAGE}, original.manifest, approval, {HELP})
        self.assertEqual(plan.removals, [HELP_OUT])
        self.assertTrue((self.root / HELP_OUT).exists())
        (self.root / HELP_OUT).write_text("edited")
        with self.assertRaises(ValueError):
            self.plan({SETUP: PAGE}, original.manifest, approval, {HELP})

    def test_removal_checks_pinned_tree_before_returning_candidates(self):
        api = Mock()
        data = responses()
        api.get.side_effect = data.__getitem__
        self.assertEqual(list(fetch_files(api, ROOT, COMMIT, [SETUP], {HELP})), [SETUP])
        with self.assertRaises(ValueError):
            fetch_files(api, ROOT, COMMIT, [], {SETUP})
        data[ROOT + "/git/trees/" + PUBLIC]["truncated"] = True
        with self.assertRaises(ValueError):
            fetch_files(api, ROOT, COMMIT, [SETUP], {HELP})

    def test_failure_retains_prior_project_and_metadata(self):
        project, candidate = fixture({SETUP: PAGE, HELP: b"invalid"})
        previous = {"sample": {"files": {"old": "hash"}}}
        facts = {"sample": {"stars": 9}}
        report = {}
        result = prepare(self.root, [project], {"sample": candidate}, previous, facts, {}, report)
        self.assertEqual(result, (previous, facts, {}, []))
        self.assertIn("failed", report["sample"])
        self.assertFalse(self.page.exists())
