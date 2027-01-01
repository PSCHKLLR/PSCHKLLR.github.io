from datetime import datetime, timezone
from io import BytesIO
import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from urllib.error import HTTPError

import yaml

import prepare_publication as prepare
import publish
from publish import KEYPAD_STATS, MANIFEST, METADATA, STATS, Rejected, decode, encode, sha, verify
from test_sync_docs import PAGE, SETUP, SETUP_OUT, fixture
from sync_docs import plan_project

BASE = "a" * 40
NEXT = "b" * 40
OLD = {"grantedPoints": 150, "maxPoints": 160, "downloadCount30Days": 107, "date": "2026-12-01"}
NEW = OLD | {"date": "2026-12-15"}
NOW = datetime(2026, 12, 15, 1, 17, tzinfo=timezone.utc)


def payload(value):
    return json.dumps(value).encode()


class PublicationTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "checkout"
        self.output = Path(temp.name) / "disposable"
        (self.root / STATS).parent.mkdir(parents=True)
        (self.root / STATS).write_bytes(payload(OLD))
        (self.root / KEYPAD_STATS).write_bytes(payload(NEW))
        self.delta = {STATS: payload(NEW)}

    def test_statistics_slot_boundaries(self):
        for stamp, due in [
            ("2026-01-01T01:16:59+00:00", "2025-12-15"),
            ("2026-01-01T01:17:00+00:00", "2026-01-01"),
            ("2026-12-15T09:16:00+08:00", "2026-12-01"),
            ("2026-12-15T09:17:00+08:00", "2026-12-15"),
            ("2026-12-16T01:17:00+00:00", "2026-12-15"),
        ]:
            self.assertEqual(prepare.due_date(datetime.fromisoformat(stamp)).isoformat(), due)

    @patch("prepare_publication.copy_checkout", side_effect=shutil.copytree)
    @patch("prepare_publication.fetch_score", return_value=(150, 160, 107))
    def test_displaced_run_recovers_once_and_retry_preserves_newer_snapshot(self, fetch, copy):
        changes = prepare.generate(self.root, self.output, "due", "all", NOW)
        self.assertEqual(json.loads(changes[STATS]), NEW)
        self.assertEqual(json.loads((self.root / STATS).read_bytes()), OLD)
        for stamp in ["2026-12-15", "2026-12-16"]:
            (self.root / STATS).write_bytes(payload(NEW | {"date": stamp}))
            self.assertEqual(prepare.generate(self.root, self.output, "due", "all", NOW), {})
        fetch.assert_called_once()
        copy.assert_called_once()

    @patch("prepare_publication.copy_checkout", side_effect=shutil.copytree)
    @patch("prepare_publication.fetch_score")
    def test_refresh_isolates_failures_and_retries_only_missing_slot(self, fetch, copy):
        (self.root / KEYPAD_STATS).write_bytes(payload(OLD))
        fetch.side_effect = [prepare.StatsError("unavailable"), (160, 160, None)]
        changes = prepare.generate(self.root, self.output, "refresh", "all", NOW)
        self.assertEqual([call.args[0] for call in fetch.call_args_list],
                         ["flutter_true_time", "secure_scramble_keypad"])
        self.assertEqual(set(changes), {KEYPAD_STATS})
        self.assertEqual(json.loads(changes[KEYPAD_STATS]), NEW | {"grantedPoints": 160,
                                                                 "downloadCount30Days": None})
        self.assertEqual(json.loads((self.output / STATS).read_bytes()), OLD)
        fetch.side_effect = [(150, 160, 0)]
        retry = prepare.generate(self.output, self.output.parent / "retry", "due", "all", NOW)
        self.assertEqual(set(retry), {STATS})
        self.assertEqual(fetch.call_args.args, ("flutter_true_time",))
        self.assertEqual(json.loads(retry[STATS])["downloadCount30Days"], 0)

    @patch("prepare_publication.copy_checkout", side_effect=shutil.copytree)
    @patch("prepare_publication.fetch_score", return_value=(150, 160, 107))
    def test_same_day_replay_and_keypad_writer_guards(self, fetch, copy):
        (self.root / STATS).write_bytes(payload(NEW))
        self.assertEqual(prepare.generate(self.root, self.output, "refresh", "all", NOW), {})
        for invalid in (payload(OLD), payload(NEW | {"untrusted": 1}), None):
            with self.assertRaises(Rejected):
                verify(self.root, {KEYPAD_STATS: invalid}, "refresh")

    @patch("prepare_publication.copy_checkout", side_effect=shutil.copytree)
    @patch("prepare_publication.fetch_score")
    def test_joint_statistics_update_and_total_failure(self, fetch, copy):
        fetch.side_effect = [(100, 160, 23), (160, 160, None)]
        changes = prepare.generate(self.root, self.output, "refresh", "all", NOW)
        self.assertEqual(set(changes), {STATS, KEYPAD_STATS})
        self.assertEqual(json.loads(changes[STATS])["downloadCount30Days"], 23)
        self.assertIsNone(json.loads(changes[KEYPAD_STATS])["downloadCount30Days"])
        bundle = encode(BASE, changes)
        self.assertEqual(len(decode(self.root, bundle, sha(bundle), BASE, "refresh")["additions"]), 2)
        fetch.side_effect = prepare.StatsError("bad response")
        with self.assertRaises(prepare.StatsError):
            prepare.generate(self.root, self.output.parent / "failed", "refresh", "all", NOW)
        self.assertEqual(json.loads((self.root / STATS).read_bytes()), OLD)
        self.assertEqual(json.loads((self.root / KEYPAD_STATS).read_bytes()), NEW)

    def setup_project(self):
        project, candidate = fixture({SETUP: PAGE})
        (self.root / ".github/portfolio").mkdir(parents=True)
        (self.root / ".github/portfolio/handoffs.json").write_text("{}")
        (self.root / MANIFEST).write_text("{}")
        (self.root / METADATA).write_text("{}")
        (self.root / publish.DATA / "project-registry.json").write_bytes(payload([project]))
        candidate.facts.update(repository=project["repository"], documented={
            "commit": candidate.source["commit"], "version": None})
        return project, candidate

    @patch.dict("os.environ", GITHUB_EVENT_NAME="workflow_dispatch")
    @patch("prepare_publication.copy_checkout", side_effect=shutil.copytree)
    @patch("prepare_publication.fetch_score", return_value=(150, 160, 1000))
    def test_combined_candidate_rebuilds_on_top_of_racing_stats(self, fetch, copy):
        project, candidate = self.setup_project()
        with patch("prepare_publication.load_registry", return_value=[project]), patch(
            "prepare_publication.reconcile", side_effect=lambda *args: ({"sample": candidate}, {"sample": "staged"})
        ) as reconcile:
            first = prepare.generate(self.root, self.output, "projects", "sample", NOW)
            self.assertEqual(set(first), {STATS, MANIFEST, METADATA, SETUP_OUT})
            self.assertEqual(reconcile.call_args.args[-1], "all")
            (self.root / STATS).write_bytes(payload(NEW))
            second = prepare.generate(self.root, self.output.parent / "retry", "projects", "sample", NOW)
            self.assertEqual(set(second), {MANIFEST, METADATA, SETUP_OUT})
            self.assertEqual(reconcile.call_count, 2)
            self.assertEqual(fetch.call_count, 1)
            self.assertEqual(json.loads((self.output.parent / "retry" / STATS).read_bytes()), NEW)

    def test_bundle_is_bound_to_exact_files_base_and_mode(self):
        bundle = encode(BASE, self.delta)
        files = decode(self.root, bundle, sha(bundle), BASE, "refresh")
        self.assertEqual(files["additions"][0]["path"], STATS)
        for changed, digest, base in [(bundle + b"x", sha(bundle), BASE), (bundle, sha(bundle), NEXT)]:
            with self.assertRaises(Rejected):
                decode(self.root, changed, digest, base, "refresh")
        for path in (".github/workflows/portfolio.yml", "_astro/src/data/projects.ts", "../outside",
                     MANIFEST, "_astro/src/data/other.json"):
            with self.assertRaises(Rejected):
                verify(self.root, {**self.delta, path: b"test"}, "refresh")
        for value in [OLD, OLD | {"date": "2025-12-01"}, NEW | {"extra": "x"}]:
            with self.assertRaises(Rejected):
                verify(self.root, {STATS: payload(value)}, "refresh")
        with self.assertRaises(Rejected):
            verify(self.root, {}, "due")

    def test_project_guard_rejects_unowned_assets_and_local_edits(self):
        project, candidate = self.setup_project()
        plan = plan_project(self.root, project, candidate, {}, {})
        changes = {MANIFEST: payload({"sample": plan.manifest}),
                   METADATA: payload({"sample": candidate.facts}), **plan.writes}
        verify(self.root, changes, "projects")
        for path in ("_astro/assets/project-assets/sample/injected.png", SETUP_OUT,
                     "_astro/src/content/docs/docs/sample/index.mdx"):
            with self.assertRaises(Rejected):
                verify(self.root, changes | {path: b"unexpected"}, "projects")
        (self.root / SETUP_OUT).parent.mkdir(parents=True)
        (self.root / SETUP_OUT).write_text("local edit")
        with self.assertRaises(Rejected):
            verify(self.root, changes, "projects")

    @patch("publish.github")
    def test_atomic_main_commit_and_race_detection(self, api):
        branch = {"name": "main", "protected": False, "commit": {"sha": BASE}}
        drifted = branch | {"commit": {"sha": NEXT}}
        files = json.loads(encode(BASE, self.delta))["files"]
        api.side_effect = [branch, [], {"data": {"createCommitOnBranch": {"commit": {"oid": NEXT}}}}]
        self.assertEqual(publish.publish(BASE, files), "committed")
        request = api.call_args.args[1]["variables"]["input"]
        self.assertEqual(request["expectedHeadOid"], BASE)
        self.assertEqual(request["branch"]["branchName"], "main")
        self.assertEqual(request["fileChanges"], files)
        api.side_effect = [drifted, []]
        self.assertEqual(publish.publish(BASE, files), "drift")
        api.side_effect = [branch, [], {"errors": [{}]}, drifted, []]
        self.assertEqual(publish.publish(BASE, files), "drift")
        api.side_effect = [branch, [], {"errors": [{"message": "sentinel"}]}, branch, []]
        with self.assertRaisesRegex(Rejected, "Commit refused") as error:
            publish.publish(BASE, files)
        self.assertNotIn("sentinel", str(error.exception))

    @patch("publish.github")
    def test_protection_and_rules_stop_before_mutation(self, api):
        for protected in (True, False):
            api.side_effect = [{"name": "main", "protected": protected, "commit": {"sha": BASE}}, [{}]]
            with self.assertRaisesRegex(Rejected, "PR path"):
                publish.publish(BASE, {})
        self.assertFalse(any(c.args[0] == "graphql" for c in api.call_args_list))

    @patch.dict("os.environ", GH_TOKEN="")
    @patch("publish.build_opener")
    def test_missing_and_expired_tokens_do_not_leak(self, opener):
        with self.assertRaisesRegex(Rejected, "unavailable"):
            publish.github("graphql")
        opener.assert_not_called()
        opener.return_value.open.side_effect = HTTPError("test", 401, "sentinel", {}, BytesIO(b"sentinel"))
        with patch.dict("os.environ", GH_TOKEN="sentinel"), self.assertRaisesRegex(Rejected, "401") as error:
            publish.github("graphql")
        self.assertNotIn("sentinel", str(error.exception))


class WorkflowBoundaryTests(unittest.TestCase):
    def workflow(self, name):
        path = Path(__file__).parents[1] / "workflows" / (name + ".yml")
        result = yaml.load(path.read_text(), Loader=yaml.BaseLoader)
        self.assertEqual(result["permissions"], {"contents": "read"})
        self.assertNotIn("push", result["on"])
        self.assertNotIn("deploy-pages", str(result))
        return result

    def test_one_queue_and_one_bounded_regeneration(self):
        for name, job in [("sync-projects", "synchronize"), ("refresh-statistics", "refresh")]:
            workflow = self.workflow(name)
            self.assertIn("portfolio-writers-main", workflow["concurrency"]["group"])
            self.assertEqual(workflow["concurrency"]["cancel-in-progress"], "false")
            jobs = workflow["jobs"]
            self.assertEqual(jobs["regenerate"]["needs"], job)
            self.assertEqual(jobs["regenerate"]["if"], f"needs.{job}.outputs.drift == 'true'")
            self.assertEqual(jobs["regenerate"]["with"]["retry"], "true")
            for index in (job, "regenerate"):
                self.assertEqual(jobs[index]["uses"], "./.github/workflows/portfolio-writer.yml")
                self.assertEqual(list(jobs[index]["secrets"]), ["PORTFOLIO_STATS_APP_PRIVATE_KEY"])
            if name == "sync-projects":
                self.assertIn("vars.PORTFOLIO_SYNC_APPROVED == 'true'", jobs[job]["if"])
            else:
                self.assertIn("!inputs.audit", jobs[job]["if"])
                self.assertNotIn("permission-contents", str(jobs["audit"]))
                self.assertEqual([slot["cron"] for slot in workflow["on"]["schedule"]],
                                 ["17 1 1,15 * *", "47 1 * * *"])
                self.assertEqual(set(workflow["on"]["workflow_dispatch"]["inputs"]), {"publish", "audit"})
                for index in (job, "regenerate"):
                    self.assertEqual(jobs[index]["with"]["mode"],
                                     "${{ github.event.schedule == '47 1 * * *' && 'due' || 'refresh' }}")

    def test_no_key_in_preparation_or_build_and_no_write_after_failure(self):
        jobs = self.workflow("portfolio-writer")["jobs"]
        for job in jobs.values():
            self.assertIn("persist-credentials", str(job))
            self.assertNotIn("persist-credentials': 'true'", str(job))
        for name in ("prepare", "validate"):
            for forbidden in ["secrets.", "PRIVATE_KEY", "create-github-app-token", "GH_TOKEN"]:
                self.assertNotIn(forbidden, str(jobs[name]))
        publish_job = jobs["publish"]
        self.assertEqual(publish_job["needs"], ["prepare", "validate"])
        for condition in ("inputs.publish", "needs.validate.result == 'success'",
                          "needs.prepare.outputs.changed == 'true'", "github.ref == 'refs/heads/main'"):
            self.assertIn(condition, publish_job["if"])
        steps = publish_job["steps"]
        ids = [step.get("id") for step in steps]
        self.assertLess(ids.index("check"), ids.index("app"))
        self.assertLess(ids.index("app"), ids.index("commit"))
        token = steps[ids.index("app")]
        self.assertEqual(token["if"], "steps.check.outputs.result == 'ready'")
        self.assertEqual(token["with"]["permission-contents"], "write")
        self.assertNotIn("owner", token["with"])
        self.assertNotIn("npm", str(publish_job))
        self.assertIn("inputs.retry", steps[-1]["if"])
        self.assertIn("exit 1", steps[-1]["run"])
