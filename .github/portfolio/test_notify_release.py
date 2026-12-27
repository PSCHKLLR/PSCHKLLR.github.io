"""Execute the reusable workflow's isolated Python step with a fake HTTPS transport."""

from contextlib import redirect_stdout
from io import StringIO
import json
import os
from pathlib import Path
import unittest
from unittest.mock import patch

import yaml

from project_registry import load_registry

WORKFLOW = Path(__file__).parents[1] / "workflows/notify-project-release.yml"
CONFIG = yaml.load(WORKFLOW.read_text(), Loader=yaml.BaseLoader)
JOB = CONFIG["jobs"]["notify"]
REPO = "PSCHKLLR/flutter_true_time"
TAG = "refs/tags/v3.1.3"
SLUG = "flutter_true_time"
TOKEN = "test-token-never-print"


class NotificationTests(unittest.TestCase):
    def invoke(self, status=204, **changes):
        env = dict(GITHUB_REF=TAG, GITHUB_REPOSITORY=REPO, GITHUB_REPOSITORY_ID="1454252781",
                   CALLER=f"{REPO}/.github/workflows/publish.yml@{TAG}", GITHUB_EVENT_NAME="push",
                   DELETED="false", PROJECT=SLUG, REF_HINT="", TOKEN=TOKEN)
        env.update(changes)
        output = StringIO()
        with patch.dict(os.environ, env, clear=True), redirect_stdout(output), patch("http.client.HTTPSConnection") as https:
            client = https.return_value
            if isinstance(status, Exception):
                client.request.side_effect = status
            client.getresponse.return_value.status = status
            exec(JOB["steps"][0]["run"], {})
        self.assertNotIn(TOKEN, output.getvalue())
        return https, output.getvalue()

    def test_dispatch_is_fixed_and_duplicate_or_old_hints_cannot_select_a_revision(self):
        for ref in [TAG, TAG, "refs/tags/v1.0.0"]:
            https, message = self.invoke(GITHUB_REF=ref, CALLER=f"{REPO}/.github/workflows/publish.yml@{ref}",
                                         REF_HINT=ref)
            self.assertIn("accepted", message)
            https.assert_called_once_with("api.github.com", timeout=15)
            request = https.return_value.request
            request.assert_called_once()
            self.assertEqual(request.call_args.args, ("POST", "/repos/PSCHKLLR/PSCHKLLR.github.io/actions/workflows/sync-projects.yml/dispatches"))
            self.assertEqual(json.loads(request.call_args.kwargs["body"]),
                             {"ref": "main", "inputs": {"project": SLUG, "publish": True}})
            self.assertEqual(request.call_args.kwargs["headers"]["Authorization"], "Bearer " + TOKEN)

    def test_rejected_context_never_connects(self):
        for change in [dict(PROJECT="all"), dict(PROJECT="other\n::error::"), dict(GITHUB_REPOSITORY="fork/repo"),
                       dict(GITHUB_REPOSITORY_ID="1"), dict(CALLER="other"), dict(DELETED="true"),
                       dict(GITHUB_EVENT_NAME="pull_request"), dict(TOKEN=""), dict(REF_HINT="refs/tags/v1.0.0")]:
            with self.subTest(change=change):
                https, message = self.invoke(**change)
                https.assert_not_called()
                self.assertIn("::warning::", message)
                self.assertNotIn("::error::", message)
        for ref in ["refs/heads/main", TAG + "-beta", TAG + "\n", "refs/tags/v03.0.0"]:
            self.invoke(GITHUB_REF=ref, CALLER=f"{REPO}/.github/workflows/publish.yml@{ref}")[0].assert_not_called()

    def test_expired_token_redirect_and_transport_failure_only_warn(self):
        for failure in [401, 403, 302, 422, 500, TimeoutError(TOKEN), ValueError(TOKEN)]:
            https, message = self.invoke(failure)
            self.assertIn("::warning::", message)
            https.return_value.request.assert_called_once()
            https.return_value.close.assert_called_once()

    def test_reusable_only_and_mapping_matches_registry(self):
        self.assertEqual(list(CONFIG["on"]), ["workflow_call"])
        call = CONFIG["on"]["workflow_call"]
        self.assertEqual(set(call["inputs"]), {"project", "ref"})
        self.assertEqual(list(call["secrets"]), ["PORTFOLIO_SYNC_TOKEN"])
        self.assertEqual(CONFIG["permissions"], {})
        self.assertEqual(JOB["continue-on-error"], "true")
        self.assertEqual(len(JOB["steps"]), 1)
        step = JOB["steps"][0]
        self.assertNotIn("${{", step["run"])
        self.assertEqual(step["env"]["CALLER"], "${{ github.workflow_ref }}")
        project = next(p for p in load_registry() if p["slug"] == SLUG)
        self.assertEqual((project["repository"], project["syncStrategy"]), (REPO, "latest-release"))
