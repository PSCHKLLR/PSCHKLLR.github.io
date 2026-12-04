"""Fetch a pub.dev snapshot and apply it to the portfolio's static homepage."""

import argparse
from datetime import date, datetime
import json
from pathlib import Path
import re
import sys
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

SCORE_URL = "https://pub.dev/api/packages/flutter_true_time/score"
SCORE_KEYS = ("grantedPoints", "maxPoints", "downloadCount30Days")
MAX_RESPONSE_BYTES = 64 * 1024
ATTEMPTS = 3

SCORE = re.compile(r'(<dd id="pubdev-score">)[0-9]+(<span> / )[0-9]+(</span></dd>)')
DOWNLOADS = re.compile(r'(<dd id="pubdev-downloads">)[0-9,]+(</dd>)')
SNAPSHOT = re.compile(r'(<time id="pubdev-snapshot" datetime=")([0-9]{4}-[0-9]{2}-[0-9]{2})(">)[^<]+(</time>)')


class StatsError(ValueError):
    """The snapshot cannot safely be fetched or applied."""


def read_score(payload):
    if not isinstance(payload, dict):
        raise StatsError("Expected a JSON object from the score endpoint.")
    values = tuple(payload.get(key) for key in SCORE_KEYS)
    if any(type(value) is not int or value < 0 for value in values):
        raise StatsError("The score and download count must be nonnegative integers.")
    points, maximum, downloads = values
    if not 0 < maximum or points > maximum:
        raise StatsError("The granted score must not exceed a positive maximum.")
    return points, maximum, downloads


def fetch_score():
    request = Request(SCORE_URL, headers={"Accept": "application/json", "User-Agent": "PSCHKLLR portfolio stats/1.0"})
    for attempt in range(1, ATTEMPTS + 1):
        delay = attempt
        try:
            with urlopen(request, timeout=10) as response:
                content = response.read(MAX_RESPONSE_BYTES + 1)
            if len(content) > MAX_RESPONSE_BYTES:
                raise StatsError("The pub.dev response exceeded the size limit.")
            try:
                return read_score(json.loads(content))
            except (json.JSONDecodeError, UnicodeDecodeError) as error:
                raise StatsError("pub.dev returned invalid JSON.") from error
        except HTTPError as error:
            with error:
                if error.code not in {408, 429} and not 500 <= error.code <= 599:
                    raise StatsError(f"pub.dev returned HTTP {error.code}.") from error
                reason = f"HTTP {error.code}"
                retry_after = error.headers.get("Retry-After", "")
                if re.fullmatch(r"[0-9]{1,5}", retry_after):
                    delay = min(10, int(retry_after))
        except (URLError, OSError) as error:
            reason = str(error)

        if attempt < ATTEMPTS:
            print(f"Retrying pub.dev after {reason} (attempt {attempt}/{ATTEMPTS}).", file=sys.stderr)
            time.sleep(delay)
    raise StatsError(f"Could not fetch pub.dev statistics after {ATTEMPTS} attempts: {reason}")


def update_homepage(html, score, snapshot_date):
    matches = []
    for pattern in (SCORE, DOWNLOADS, SNAPSHOT):
        found = list(pattern.finditer(html))
        if len(found) != 1:
            raise StatsError(f"Expected one homepage field matching {pattern.pattern!r}.")
        matches.append(found[0])

    score_match, downloads_match, date_match = matches
    if date.fromisoformat(date_match[2]) > snapshot_date:
        return html

    points, maximum, downloads = score
    display_date = f"{snapshot_date.day} {snapshot_date:%b %Y}"
    replacements = (
        (score_match, f"{score_match[1]}{points}{score_match[2]}{maximum}{score_match[3]}"),
        (downloads_match, f"{downloads_match[1]}{downloads:,}{downloads_match[2]}"),
        (date_match, f"{date_match[1]}{snapshot_date.isoformat()}{date_match[3]}{display_date}{date_match[4]}"),
    )
    for match, replacement in sorted(replacements, key=lambda item: item[0].start(), reverse=True):
        html = html[:match.start()] + replacement + html[match.end():]
    return html


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    fetch = commands.add_parser("fetch", help="Fetch and save a dated snapshot")
    fetch.add_argument("snapshot", type=Path)
    apply = commands.add_parser("apply", help="Apply a snapshot to the given homepage")
    apply.add_argument("snapshot", type=Path)
    apply.add_argument("homepage", type=Path)
    args = parser.parse_args()

    try:
        if args.command == "fetch":
            score = fetch_score()
            snapshot_date = datetime.now(ZoneInfo("Asia/Kuala_Lumpur")).date()
            snapshot = dict(zip(SCORE_KEYS, score), date=snapshot_date.isoformat())
            args.snapshot.write_text(json.dumps(snapshot) + "\n", encoding="utf-8")
            print(f"Retrieved {score[0]}/{score[1]} points and {score[2]} rolling 30-day downloads on {snapshot_date}.")
        else:
            snapshot = json.loads(args.snapshot.read_text(encoding="utf-8"))
            score = read_score(snapshot)
            snapshot_date = date.fromisoformat(snapshot.get("date", ""))
            original = args.homepage.read_text(encoding="utf-8")
            updated = update_homepage(original, score, snapshot_date)
            if updated != original:
                args.homepage.write_text(updated, encoding="utf-8")
                print(f"Updated {args.homepage} from the {snapshot_date} snapshot.")
            else:
                print("The homepage already contains this snapshot or a newer one.")
    except (OSError, ValueError, TypeError) as error:
        parser.exit(1, f"Statistics refresh failed: {error}\n")


if __name__ == "__main__":
    main()
