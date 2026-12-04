import io
import json
import unittest
from datetime import date
from unittest.mock import Mock, patch
from urllib.error import HTTPError

from refresh_stats import StatsError, fetch_score, read_score, update_homepage

PAYLOAD = {"grantedPoints": 160, "maxPoints": 160, "downloadCount30Days": 541}
HOME = '''<dd id="pubdev-score">160<span> / 160</span></dd>
<dd id="pubdev-downloads">396</dd>
<dd>6</dd>
<time id="pubdev-snapshot" datetime="2026-12-03">3 Dec 2026</time>'''
TODAY = date(2026, 12, 4)


class ScoreTests(unittest.TestCase):
    def test_accepts_zero_downloads(self):
        self.assertEqual(read_score(dict(PAYLOAD, downloadCount30Days=0)), (160, 160, 0))

    def test_rejects_missing_or_invalid_numbers(self):
        for invalid in ({}, dict(PAYLOAD, grantedPoints=161), dict(PAYLOAD, maxPoints=0),
                        dict(PAYLOAD, downloadCount30Days=-1), dict(PAYLOAD, downloadCount30Days=True),
                        dict(PAYLOAD, downloadCount30Days="541")):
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


class HomepageTests(unittest.TestCase):
    def test_updates_only_the_score_downloads_and_date(self):
        updated = update_homepage(HOME, (150, 160, 0), TODAY)
        self.assertIn('id="pubdev-score">150<span> / 160</span>', updated)
        self.assertIn('id="pubdev-downloads">0</dd>', updated)
        self.assertIn('datetime="2026-12-04">4 Dec 2026</time>', updated)
        self.assertIn('<dd>6</dd>', updated)
        self.assertEqual(update_homepage(updated, (150, 160, 0), TODAY), updated)

    def test_refreshes_date_even_when_numbers_match(self):
        self.assertIn('datetime="2026-12-04"', update_homepage(HOME, (160, 160, 396), TODAY))

    def test_preserves_a_newer_snapshot(self):
        self.assertEqual(update_homepage(HOME, (150, 160, 0), date(2026, 12, 2)), HOME)

    def test_rejects_missing_or_duplicate_targets(self):
        for invalid in (HOME.replace('id="pubdev-downloads"', ''), HOME + HOME):
            with self.subTest(invalid=invalid), self.assertRaises(StatsError):
                update_homepage(invalid, (150, 160, 0), TODAY)
