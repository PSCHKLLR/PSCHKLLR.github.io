import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import yaml

from preview_projects import apply_plan, select_target, summary
from sync_docs import prepare
from test_sync_docs import fixture, PAGE, SETUP, SETUP_OUT


class PreviewTests(unittest.TestCase):
    def test_schedule_and_publish_request_always_reconcile_all(self):
        project, _ = fixture({SETUP: PAGE})
        for event, publish in [("schedule", "false"), ("workflow_dispatch", "true")]:
            self.assertEqual(select_target(event, "sample", publish, [project]), "all")
        self.assertEqual(select_target("workflow_dispatch", "sample", "false", [project]), "sample")
        for hint in ("unknown", "sample; echo bad", "../sample", ""):
            with self.assertRaises(ValueError):
                select_target("workflow_dispatch", hint, "false", [project])
        with self.assertRaises(ValueError):
            select_target("pull_request", "all", "false", [project])

    def test_partial_preview_has_a_sanitized_diff_and_is_repeatable(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            data = root / "_astro/src/data"
            data.mkdir(parents=True)
            for name in ["sync-manifest", "project-metadata"]:
                (data / f"{name}.json").write_text("{}\n")
            project, candidate = fixture({SETUP: PAGE + b"Private fixture sentinel"})
            report = {"sample": "staged", "other": "failed: package unavailable", "third": "disabled"}
            plan = prepare(root, [project], {"sample": candidate}, {}, {}, {}, report)
            changes = apply_plan(root, *plan)
            self.assertEqual(len(changes), 3)
            self.assertIn(("add", SETUP_OUT), changes)
            manifest = json.loads((data / "sync-manifest.json").read_text())
            self.assertEqual(manifest, plan[0])
            self.assertTrue((root / SETUP_OUT).exists())
            message = summary(report, manifest, changes, "true")
            for expected in ("failed: package unavailable", "disabled", "Unreleased",
                             candidate.source["commit"], "Publication is disabled", SETUP_OUT):
                self.assertIn(expected, message)
            self.assertNotIn("sentinel", message)
            second = prepare(root, [project], {"sample": candidate}, manifest, plan[1], {}, report)
            self.assertEqual(apply_plan(root, *second), [])
            self.assertIn("No changes.", summary({"sample": "unchanged"}, manifest, [], "false"))

    def test_workflow_is_read_only_and_checks_the_candidate(self):
        workflow = (Path(__file__).parents[1] / "workflows/sync-projects.yml").read_text()
        for expected in ("contents: read", "persist-credentials: false",
                         "github.ref == 'refs/heads/main'", "working-directory: ${{ runner.temp }}/candidate",
                         "unittest discover", "npm --prefix _astro ci", "run check", "run build",
                         "npm --prefix _astro test", "--project-links", "theme_smoke.py"):
            self.assertIn(expected, workflow)
        for forbidden in (": write", "deploy-pages", "create-github-app-token", "git push"):
            self.assertNotIn(forbidden, workflow)
        # The preview and approved writer now have separate jobs in the same workflow.
        parsed = yaml.load(workflow, Loader=yaml.BaseLoader)
        self.assertEqual(parsed["on"]["schedule"], [{"cron": "17 1 * * *"}])
        self.assertEqual(set(parsed["on"]["workflow_dispatch"]["inputs"]), {"project", "publish"})
        preview = parsed["jobs"]["preview"]
        self.assertNotIn("secrets.", json.dumps(preview))
        self.assertNotIn("secrets", preview)
        self.assertIn("vars.PORTFOLIO_SYNC_APPROVED != 'true'", preview["if"])
        self.assertIn("!inputs.publish", preview["if"])
        self.assertIn("theme_smoke.py", json.dumps(preview["steps"]))
