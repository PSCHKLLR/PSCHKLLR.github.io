import io
import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch
from urllib.error import HTTPError

from refresh_stats import StatsError, apply_snapshot, fetch_score, read_score

PAYLOAD = {"grantedPoints": 160, "maxPoints": 160, "downloadCount30Days": 541}
LAST_GOOD = dict(PAYLOAD, date="2026-12-04")


class ScoreTests(unittest.TestCase):
    def test_accepts_zero_downloads(self):
        self.assertEqual(read_score(dict(PAYLOAD, downloadCount30Days=0)), (160, 160, 0))

    def test_unavailable_downloads_are_distinct_from_missing_and_zero(self):
        self.assertEqual(read_score(dict(PAYLOAD, downloadCount30Days=None)), (160, 160, None))
        with self.assertRaises(StatsError):
            read_score({"grantedPoints": 160, "maxPoints": 160})

    def test_rejects_missing_or_invalid_numbers(self):
        for invalid in ({}, dict(PAYLOAD, grantedPoints=161), dict(PAYLOAD, maxPoints=0),
                        dict(PAYLOAD, downloadCount30Days=-1), dict(PAYLOAD, downloadCount30Days=True),
                        dict(PAYLOAD, downloadCount30Days="541"), dict(PAYLOAD, downloadCount30Days=2**53)):
            with self.subTest(invalid=invalid), self.assertRaises(StatsError):
                read_score(invalid)

    @patch("refresh_stats.time.sleep")
    @patch("refresh_stats.urlopen")
    def test_retries_rate_limit_and_timeout(self, open_url, sleep):
        rate_limit = HTTPError("https://pub.dev/", 429, "rate limited", {"Retry-After": "40"}, None)
        response = Mock()
        response.__enter__ = Mock(return_value=io.BytesIO(json.dumps(PAYLOAD).encode()))
        response.__exit__ = Mock(return_value=False)
        open_url.side_effect = [rate_limit, TimeoutError("timed out"), response]
        self.assertEqual(fetch_score(), (160, 160, 541))
        self.assertEqual(open_url.call_count, 3)
        self.assertEqual([10, 2], [call.args[0] for call in sleep.call_args_list])
        self.assertTrue(all(call.kwargs["timeout"] == 10 for call in open_url.call_args_list))

    @patch("refresh_stats.time.sleep")
    @patch("refresh_stats.urlopen", side_effect=TimeoutError("timed out"))
    def test_retries_are_bounded(self, open_url, sleep):
        with self.assertRaisesRegex(StatsError, "timed out"):
            fetch_score()
        self.assertEqual(open_url.call_count, 3)
        self.assertEqual(sleep.call_count, 2)

    @patch("refresh_stats.urlopen")
    def test_bad_json_is_not_retried(self, open_url):
        response = Mock()
        response.__enter__ = Mock(return_value=io.BytesIO(b"{ broken"))
        response.__exit__ = Mock(return_value=False)
        open_url.return_value = response
        with self.assertRaisesRegex(StatsError, "JSON"):
            fetch_score()
        open_url.assert_called_once()


class SnapshotTests(unittest.TestCase):
    def setUp(self):
        fixture = TemporaryDirectory()
        self.addCleanup(fixture.cleanup)
        self.path = Path(fixture.name) / "snapshot.json"
        self.path.write_text(json.dumps(LAST_GOOD), encoding="utf-8")

    def test_applies_and_reuses_valid_snapshot(self):
        updated = dict(LAST_GOOD, downloadCount30Days=0, date="2026-12-09")
        self.assertTrue(apply_snapshot(self.path, updated))
        self.assertEqual(json.loads(self.path.read_text()), updated)
        self.assertFalse(apply_snapshot(self.path, updated))

    def test_refreshes_date_when_metrics_match(self):
        self.assertTrue(apply_snapshot(self.path, dict(LAST_GOOD, date="2026-12-09")))

    def test_keeps_newer_snapshot(self):
        self.assertFalse(apply_snapshot(self.path, dict(LAST_GOOD, date="2026-12-01")))
        self.assertEqual(json.loads(self.path.read_text()), LAST_GOOD)

    def test_invalid_input_does_not_change_saved_data(self):
        for snapshot in (dict(LAST_GOOD, maxPoints=0), dict(LAST_GOOD, date="20261209")):
            with self.subTest(snapshot=snapshot), self.assertRaises(ValueError):
                apply_snapshot(self.path, snapshot)
            self.assertEqual(json.loads(self.path.read_text()), LAST_GOOD)
