"""Fetch a pub.dev snapshot and apply it to the portfolio data."""

import argparse
from datetime import date, datetime
import json
import os
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

SCORE_URL = "https://pub.dev/api/packages/flutter_true_time/score"
SCORE_KEYS = ("grantedPoints", "maxPoints", "downloadCount30Days")
MAX_RESPONSE_BYTES = 64 * 1024
ATTEMPTS = 3

class StatsError(ValueError):
    """The snapshot cannot safely be fetched or applied."""


def read_score(payload):
    if not isinstance(payload, dict):
        raise StatsError("Expected a JSON object from the score endpoint.")
    values = tuple(payload.get(key) for key in SCORE_KEYS)
    if any(type(value) is not int or not 0 <= value <= 2**53 - 1 for value in values):
        raise StatsError("The score and download count must be nonnegative safe integers.")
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


def snapshot_date(snapshot):
    value = snapshot.get("date")
    stamp = date.fromisoformat(value)
    if stamp.isoformat() != value:
        raise StatsError("Snapshot date must be YYYY-MM-DD.")
    return stamp


def apply_snapshot(path, updated):
    score = read_score(updated)
    stamp = snapshot_date(updated)
    original = json.loads(path.read_text(encoding="utf-8"))
    read_score(original)
    if snapshot_date(original) > stamp or original == updated:
        return False

    with TemporaryDirectory(dir=path.parent) as directory:
        temp = Path(directory) / path.name
        data = dict(zip(SCORE_KEYS, score), date=stamp.isoformat())
        temp.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
        os.replace(temp, path)
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    fetch = commands.add_parser("fetch", help="Fetch and save a dated snapshot")
    fetch.add_argument("snapshot", type=Path)
    apply = commands.add_parser("apply", help="Apply a snapshot to the structured data")
    apply.add_argument("snapshot", type=Path)
    apply.add_argument("data", type=Path)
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
            if apply_snapshot(args.data, snapshot):
                print(f"Updated {args.data} from the {snapshot['date']} snapshot.")
            else:
                print("The data already contains this snapshot or a newer one.")
    except (OSError, ValueError, TypeError) as error:
        parser.exit(1, f"Statistics refresh failed: {error}\n")


if __name__ == "__main__":
    main()
