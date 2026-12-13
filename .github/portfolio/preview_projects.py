"""Build an isolated candidate and a content-free review summary. Never publish."""

import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess

from project_registry import DATA, load_registry
from sync_docs import ROOT, prepare
from sync_projects import dump, reconcile


def select_target(event, hint, publish, projects):
    if event == "schedule":
        return "all"
    if event != "workflow_dispatch" or publish not in ("true", "false"):
        raise ValueError("invalid preview request")
    if hint != "all" and not any(project["slug"] == hint for project in projects):
        raise ValueError("unknown project selector")
    return "all" if publish == "true" else hint


def copy_checkout(root, output):
    """Copy tracked inputs only. Exclude the Git database, environment and build caches."""
    files = subprocess.check_output(["git", "ls-files", "-z"], cwd=root).decode().split("\0")
    output.mkdir()
    for filename in filter(None, files):
        source = root / filename
        if source.is_symlink() or not source.is_file():
            raise ValueError("expected regular tracked input")
        dest = output / filename
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, dest)


def apply_plan(root, manifest, metadata, writes, removals):
    """Apply only the in-memory plan from prepare() to a disposable build directory."""
    changes = []
    for path, content in sorted(writes.items()):
        dest = root / path
        changes.append(("modify" if dest.exists() else "add", path))
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(content)
    for path in removals:
        (root / path).unlink()
        changes.append(("remove", path))
    for name, value in (("sync-manifest", manifest), ("project-metadata", metadata)):
        path = f"_astro/src/data/{name}.json"
        if json.loads((root / path).read_text()) != value:
            dump(root / path, value)
            changes.append(("modify", path))
    return changes


def summary(report, manifest, changes, publish):
    lines = ["## Project sync preview", "", "Read-only run. Publication is disabled."]
    if publish == "true":
        lines.append("A publish request was expanded to a preview of all enabled projects.")
    lines += ["", "| Project | Result | Candidate revision |", "| --- | --- | --- |"]
    for slug, status in sorted(report.items()):
        pin = "—"
        if status in ("staged", "unchanged"):
            source = manifest[slug]
            pin = f"{source['version'] or 'Unreleased'} at `{source['commit']}`"
        lines.append(f"|`{slug}`|{status}|{pin}|")
    lines += ["", "### Proposed file changes", ""]
    # Only reviewed destination paths and fixed status strings. Never include downloaded text.
    lines.extend(f"- {action} `{path}`" for action, path in changes)
    if not changes:
        lines.append("No changes.")
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate", required=True, type=Path, help="Fresh temporary directory")
    args = parser.parse_args()
    projects = load_registry()
    event = os.getenv("GITHUB_EVENT_NAME", "workflow_dispatch")
    publish = os.getenv("SYNC_PUBLISH", "false")
    try:
        target = select_target(event, os.getenv("SYNC_PROJECT", "all"), publish, projects)
    except ValueError as error:
        parser.error(str(error))

    previous = json.loads((DATA / "sync-manifest.json").read_text())
    facts = json.loads((DATA / "project-metadata.json").read_text())
    approvals = json.loads(Path(__file__).with_name("handoffs.json").read_text())
    candidates, report = reconcile(projects, previous, facts, target)
    plan = prepare(ROOT, projects, candidates, previous, facts, approvals, report)
    copy_checkout(ROOT, args.candidate)
    changes = apply_plan(args.candidate, *plan)
    message = summary(report, plan[0], changes, publish)
    print(message)
    if os.getenv("GITHUB_STEP_SUMMARY"):
        with Path(os.environ["GITHUB_STEP_SUMMARY"]).open("a") as output:
            output.write(message)
    failed = any(status.startswith("failed:") for status in report.values())
    if os.getenv("GITHUB_OUTPUT"):
        with Path(os.environ["GITHUB_OUTPUT"]).open("a") as output:
            print(f"failed={str(failed).lower()}", file=output)
    elif failed:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
