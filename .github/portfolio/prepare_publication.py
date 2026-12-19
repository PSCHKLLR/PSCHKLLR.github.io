"""Regenerate a complete, credential-free candidate from the current trusted checkout."""

import argparse
from datetime import datetime, time, timedelta
import os
from pathlib import Path
import subprocess
from zoneinfo import ZoneInfo

from preview_projects import apply_plan, copy_checkout, select_target
from project_registry import load_registry
from publish import MANIFEST, MAX_BUNDLE, METADATA, STATS_PACKAGES, encode, read, require, sha, verify
from refresh_stats import SCORE_KEYS, StatsError, apply_snapshot, fetch_score, snapshot_date
from sync_docs import ROOT, prepare
from sync_projects import reconcile

MYT = ZoneInfo("Asia/Kuala_Lumpur")


def due_date(now):
    """Latest scheduled 09:17 MYT slot, including across month and year boundaries."""
    local = now.astimezone(MYT)
    day = local.date()
    if local.time() < time(9, 17):
        day -= timedelta(days=1)
    return day.replace(day=15 if day.day >= 15 else 1)


def stage_projects(root, candidate, hint):
    projects = load_registry()
    target = select_target(os.environ["GITHUB_EVENT_NAME"], hint, "true", projects)
    previous = read(root, MANIFEST)
    facts = read(root, METADATA)
    approvals = read(root, ".github/portfolio/handoffs.json")
    candidates, report = reconcile(projects, previous, facts, target)
    plan = prepare(root, projects, candidates, previous, facts, approvals, report)
    for slug, status in sorted(report.items()):
        print(f"{slug}: {status}")
    require(not any(status.startswith("failed:") for status in report.values()),
            "A source failed. Keeping the previous publication.")
    return apply_plan(candidate, *plan)


def generate(root, candidate, mode, hint, now):
    require(mode in ("refresh", "due", "projects"), "Unknown operation")
    slot = due_date(now)
    targets = {path: package for path, package in STATS_PACKAGES.items()
               if mode == "refresh" or snapshot_date(read(root, path)) < slot}
    if mode == "due" and not targets:
        return {}
    copy_checkout(root, candidate)
    paths = stage_projects(root, candidate, hint) if mode == "projects" else []
    failures = 0
    for path, package in targets.items():
        try:
            score = fetch_score(package)
        except StatsError:
            print(f"::warning::Keeping the previous {package} statistics after a failed refresh.")
            failures += 1
            continue
        updated = dict(zip(SCORE_KEYS, score), date=now.astimezone(MYT).date().isoformat())
        if apply_snapshot(candidate / path, updated):
            paths.append(("modify", path))
    if failures and failures == len(targets) and not paths:
        raise StatsError("All requested statistics refreshes failed.")
    changes = {path: None if action == "remove" else (candidate / path).read_bytes()
               for action, path in paths}
    if changes:
        verify(root, changes, mode)
    return changes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", required=True, choices=["refresh", "due", "projects"])
    parser.add_argument("--candidate", required=True, type=Path)
    parser.add_argument("--bundle", required=True, type=Path)
    args = parser.parse_args()
    base = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    changes = generate(ROOT, args.candidate, args.mode, os.getenv("SYNC_PROJECT", "all"), datetime.now(MYT))
    payload = encode(base, changes)
    require(len(payload) <= MAX_BUNDLE, "Combined candidate exceeds the publication limit")
    if changes:
        args.bundle.write_bytes(payload)
    with open(os.environ["GITHUB_OUTPUT"], "a") as output:
        print(f"base={base}", file=output)
        print(f"changed={str(bool(changes)).lower()}", file=output)
        print(f"digest={sha(payload)}", file=output)
    with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as summary:
        print(f"Portfolio candidate at {base}", file=summary)
        if not changes:
            print("No changes due.", file=summary)
        for path in sorted(changes):
            print(f"- {path}", file=summary)


if __name__ == "__main__":
    main()
