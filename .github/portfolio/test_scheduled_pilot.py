"""Offline release, no-op, failure and rollback rehearsals in a disposable Git repository."""

import base64
from contextlib import chdir, redirect_stdout
import hashlib
from io import StringIO
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from prepare_publication import generate
from project_registry import load_registry
import publish
from publish import KEYPAD_STATS, MANIFEST, METADATA, STATS, Rejected, encode, read, sha
from test_publication import NEW, NOW
from test_sync_docs import PAGE, SETUP, SETUP_OUT
from test_sync_projects import COMMIT, GITHUB, PUB, PUBLIC, ROOT, STABLE, responses, tree

REGISTRY = f"{publish.DATA}/project-registry.json"
APPROVALS = ".github/portfolio/handoffs.json"


class ScheduledPilotTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.scratch = Path(directory.name).resolve()
        self.root = self.scratch / "portfolio"
        self.root.mkdir()
        self.git("init", "-q")
        for path, value in [(REGISTRY, [STABLE]), (APPROVALS, {}), (STATS, NEW), (KEYPAD_STATS, NEW),
                            (MANIFEST, {}), (METADATA, {})]:
            dest = self.root / path
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_text(json.dumps(value))
        self.commit("Initial local portfolio")
        self.remote = responses()
        self.set_page(PAGE)

    def git(self, *args):
        return subprocess.check_output(
            ["git", "-c", "user.name=Fixture", "-c", "user.email=test@example.invalid",
             "-c", "commit.gpgSign=false", *args], cwd=self.root, text=True,
        ).strip()

    def commit(self, message):
        self.git("add", ".")
        self.git("commit", "-qm", message)
        return self.git("rev-parse", "HEAD")

    def set_page(self, body, directory=PUBLIC):
        oid = hashlib.sha1(f"blob {len(body)}\0".encode() + body, usedforsecurity=False).hexdigest()
        self.remote[ROOT + "/git/trees/" + directory]["tree"][0].update(sha=oid, size=len(body))
        self.remote[ROOT + "/git/blobs/" + oid] = {
            "encoding": "base64", "sha": oid, "content": base64.b64encode(body).decode(),
        }

    def next_release(self, version="3.11.0", commit="1" * 40):
        package = self.remote[PUB + "sample"]["latest"]
        package["version"] = package["pubspec"]["version"] = version
        self.remote[ROOT + "/releases/latest"]["tag_name"] = "v" + version
        self.remote[ROOT + "/git/ref/tags/v" + version] = {
            "ref": "refs/tags/v" + version, "object": {"type": "commit", "sha": commit},
        }
        top, docs, public = "2" * 40, "3" * 40, "4" * 40
        self.remote[ROOT + "/git/commits/" + commit] = {"sha": commit, "tree": {"sha": top}}
        self.remote[ROOT + "/git/trees/" + top] = tree(top, "docs", docs)
        self.remote[ROOT + "/git/trees/" + docs] = tree(docs, "public", public)
        self.remote[ROOT + "/git/trees/" + public] = tree(public, "installation.md", "5" * 40, "100644")
        self.remote[ROOT + "/license?ref=" + commit] = self.remote[ROOT + "/license?ref=" + COMMIT]
        self.set_page(PAGE + b"\nNew release.\n", public)
        return version, commit, public

    def schedule(self):
        # Exercise the real resolver, transformation, copy and publication guard.
        # No release event or caller input is available.
        self.report = StringIO()
        with (
            redirect_stdout(self.report),
            TemporaryDirectory(dir=self.scratch) as output,
            patch.dict("os.environ", GITHUB_EVENT_NAME="schedule"),
            patch("prepare_publication.load_registry", return_value=load_registry(self.root / REGISTRY)),
            patch("sync_projects.PublicAPI") as api,
            patch("prepare_publication.fetch_score", side_effect=AssertionError("unexpected refresh")),
        ):
            api.return_value.get.side_effect = lambda url, **kwargs: self.remote[url]
            return generate(self.root, Path(output) / "candidate", "projects", "all", NOW)

    def apply(self, changes):
        base = self.git("rev-parse", "HEAD")
        bundle = self.scratch / "bundle.json"
        bundle.write_bytes(encode(base, changes))
        with chdir(self.root), patch.dict(
            "os.environ", GITHUB_REPOSITORY=publish.REPO, GITHUB_REF="refs/heads/main",
            BASE=base, DIGEST=sha(bundle.read_bytes()), MODE="projects",
        ), patch("sys.argv", ["publish.py", "apply", str(bundle)]), patch(
            "publish.github", side_effect=AssertionError("unexpected remote write")
        ):
            publish.main()
        return self.commit("Apply verified candidate locally")

    def test_missed_release_recovered_once_and_reverted(self):
        original = self.git("rev-parse", "HEAD^{tree}")
        first = self.schedule()
        self.assertEqual(set(first), {SETUP_OUT, MANIFEST, METADATA})
        self.assertEqual(self.git("status", "--porcelain"), "")
        revision = self.apply(first)
        self.assertEqual(read(self.root, METADATA)["sample"]["documented"],
                         {"commit": COMMIT, "version": "3.10.0"})
        record = read(self.root, MANIFEST)["sample"]["outputs"][SETUP_OUT]
        self.assertEqual(record, {"source": SETUP, "owner": "sample", "sha256": sha(first[SETUP_OUT])})
        self.assertEqual(self.schedule(), {})
        self.assertEqual(self.git("rev-parse", "HEAD"), revision)
        # The next schedule must discover a new release without any notification.
        version, commit, _ = self.next_release()
        update = self.schedule()
        self.assertEqual(set(update), set(first))
        self.assertIn(b"New release.", update[SETUP_OUT])
        latest = self.apply(update)
        self.assertEqual(read(self.root, METADATA)["sample"]["documented"],
                         {"commit": commit, "version": version})
        self.assertEqual(self.schedule(), {})
        self.git("revert", "--no-edit", latest)
        self.assertEqual(self.git("rev-parse", "HEAD^{tree}"), self.git("rev-parse", revision + "^{tree}"))
        self.git("revert", "--no-edit", revision)
        self.assertEqual(self.git("rev-parse", "HEAD^{tree}"), original)
        self.assertEqual(self.git("status", "--porcelain"), "")

    def test_pause_restore_and_resume_preserves_newer_statistics(self):
        good = self.apply(self.schedule())
        self.next_release()
        self.apply(self.schedule())
        snapshots = (STATS, KEYPAD_STATS)
        for path in snapshots:
            (self.root / path).write_text(json.dumps(NEW | {"date": "2026-12-16", "downloadCount30Days": 200}))
        latest = self.commit("Refresh both statistics snapshots after publication")

        (self.root / REGISTRY).write_text(json.dumps([STABLE | {"syncEnabled": False}]))
        self.commit("Pause sample imports")
        owned = (SETUP_OUT, MANIFEST, METADATA)
        self.git("restore", "--source", good, "--", *owned)
        self.commit("Restore the verified project without rewinding statistics")
        self.assertEqual(self.git("diff", good, "HEAD", "--", *owned), "")
        self.assertEqual(self.schedule(), {})
        self.assertIn("sample: disabled", self.report.getvalue())

        version, commit, directory = self.next_release("3.11.1", "6" * 40)
        self.set_page(PAGE + b"\nCorrected release.\n", directory)
        (self.root / REGISTRY).write_text(json.dumps([STABLE]))
        self.commit("Resume sample imports after reviewing the correction")
        changes = self.schedule()
        self.assertEqual(set(changes), set(owned))
        self.assertIn(b"Corrected release.", changes[SETUP_OUT])
        self.apply(changes)
        self.assertEqual(read(self.root, METADATA)["sample"]["documented"],
                         {"commit": commit, "version": version})
        self.assertEqual(self.schedule(), {})
        self.assertEqual(self.git("diff", latest, "HEAD", "--", *snapshots), "")

    def test_failed_refresh_preserves_the_complete_previous_revision(self):
        revision = self.apply(self.schedule())
        for reason, expected in [
            ("missing", "missing approved file or directory"),
            ("malformed", "content or ownership check"),
            ("stale install", "content or ownership check"),
            ("lag", "package and release versions disagree"),
            ("private", "unapproved or private repository"),
            ("prerelease", "source validation or fetch failed"),
        ]:
            with self.subTest(reason=reason):
                self.remote = responses()
                _, _, public = self.next_release()
                if reason == "missing":
                    self.remote[ROOT + "/git/trees/" + public]["tree"] = []
                elif reason == "malformed":
                    self.set_page(PAGE + b"\n<script>invalid</script>\n", public)
                elif reason == "stale install":
                    self.set_page(PAGE + b"\n```sh\nflutter pub add sample:3.10.0\n```\n", public)
                elif reason == "lag":
                    package = self.remote[PUB + "sample"]["latest"]
                    package["version"] = package["pubspec"]["version"] = "3.9.0"
                elif reason == "private":
                    self.remote[ROOT]["private"] = True
                else:
                    self.remote[ROOT + "/releases/latest"]["prerelease"] = True
                with self.assertRaisesRegex(Rejected, "A source failed"):
                    self.schedule()
                self.assertIn(f"sample: failed: {expected}", self.report.getvalue())
                self.assertEqual(self.git("rev-parse", "HEAD"), revision)
                self.assertEqual(self.git("status", "--porcelain"), "")

    def test_configuration_only_second_project_and_local_collision(self):
        second = STABLE | {"slug": "second", "title": "Second", "repository": "example/second"}
        del second["pubPackage"]
        other = GITHUB + second["repository"]
        for url, value in list(self.remote.items()):
            if url.startswith(ROOT):
                self.remote[url.replace(ROOT, other)] = value
        self.remote[other] = self.remote[ROOT] | {"full_name": second["repository"]}
        (self.root / REGISTRY).write_text(json.dumps([STABLE, second]))
        path = SETUP_OUT.replace("/sample/", "/second/")
        reviewed = self.schedule()[path]
        local = self.root / path
        local.parent.mkdir(parents=True)
        local.write_text("Local instructions")
        self.commit("Add project configuration and local topic")
        with self.assertRaisesRegex(Rejected, "A source failed"):
            self.schedule()
        self.assertIn("second: failed: content or ownership check", self.report.getvalue())
        self.assertEqual(read(self.root, MANIFEST), {})
        self.assertEqual(self.git("status", "--porcelain"), "")
        (self.root / APPROVALS).write_text(json.dumps({"handoff": {
            path: {"local": sha(local.read_bytes()), "incoming": sha(reviewed)}
        }}))
        self.commit("Approve the reviewed second project page")
        changes = self.schedule()
        self.assertEqual(set(changes), {SETUP_OUT, path, MANIFEST, METADATA})
        self.apply(changes)
        self.assertEqual(read(self.root, MANIFEST)["second"]["outputs"][path]["owner"], "second")
        self.assertEqual(self.schedule(), {})
