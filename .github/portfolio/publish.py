"""Check a validated portfolio delta on a fresh runner and commit against an exact main SHA."""

import argparse
import base64
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
from urllib.error import HTTPError
from urllib.request import HTTPRedirectHandler, Request, build_opener

from refresh_stats import SCORE_KEYS, read_score, snapshot_date

REPO = "PSCHKLLR/PSCHKLLR.github.io"
DATA = "_astro/src/data"
STATS = f"{DATA}/pubdev-snapshot.json"
KEYPAD_STATS = f"{DATA}/pubdev-keypad-snapshot.json"
STATS_PACKAGES = {STATS: "flutter_true_time", KEYPAD_STATS: "secure_scramble_keypad"}
MANIFEST = f"{DATA}/sync-manifest.json"
METADATA = f"{DATA}/project-metadata.json"
MAX_BUNDLE = 24 * 1024 * 1024
MUTATION = """
mutation Publish($input: CreateCommitOnBranchInput!) {
  createCommitOnBranch(input: $input) { commit { oid } }
}
"""


class Rejected(ValueError):
    """Only fixed, safe diagnostics should reach the Actions logs."""


def require(condition, reason):
    if not condition:
        raise Rejected(reason)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def read(root, path):
    return json.loads((root / path).read_bytes())


def owned_files(project):
    """Derive paths from trusted configuration, never from a downloaded manifest."""
    slug = project["slug"]
    for source in project["include"]:
        if source.endswith(".md"):
            topic = project.get("routeMap", {}).get(source, Path(source).stem)
            yield f"_astro/src/content/docs/docs/{slug}/{topic}.md", source
        else:
            yield f"_astro/assets/project-assets/{slug}/{project['assetMap'][source]}", source


def verify_projects(root, changes):
    previous = read(root, MANIFEST)
    old_facts = read(root, METADATA)
    updated = json.loads(changes[MANIFEST]) if MANIFEST in changes else previous
    facts = json.loads(changes[METADATA]) if METADATA in changes else old_facts
    approvals = read(root, ".github/portfolio/handoffs.json")
    enabled = {p["slug"]: p for p in read(root, f"{DATA}/project-registry.json") if p["syncEnabled"]}
    allowed = {MANIFEST, METADATA, *STATS_PACKAGES}
    for before, after in ((previous, updated), (old_facts, facts)):
        require(isinstance(after, dict) and before.keys() <= after.keys(), "Lost project data")
        for slug in after:
            require(slug in enabled or before.get(slug) == after[slug] and slug in before,
                    "Unregistered or disabled project changed")
    for slug, project in enabled.items():
        old = previous.get(slug, {})
        new = updated.get(slug)
        if old == new and facts.get(slug) == old_facts.get(slug):
            continue
        require(new and new["repository"] == project["repository"] == facts[slug]["repository"]
                and new["strategy"] == project["syncStrategy"]
                and re.fullmatch("[0-9a-f]{40}", new["commit"])
                and facts[slug]["documented"] == {"commit": new["commit"], "version": new["version"]},
                "Unverified project revision")
        expected = dict(owned_files(project))
        require(set(new["outputs"]) == set(expected) and set(new["files"]) == set(project["include"]),
                "Unexpected manifest paths")
        for path, source in expected.items():
            allowed.add(path)
            record = new["outputs"][path]
            dest = root / path
            contents = changes.get(path) if path in changes else dest.read_bytes()
            require(contents and record == {"owner": slug, "source": source, "sha256": sha(contents)},
                    "Output does not match its owner or digest")
            if path in changes and dest.exists() and path not in old.get("outputs", {}):
                require(path.endswith(".md") and approvals.get("handoff", {}).get(path) == {
                    "local": sha(dest.read_bytes()), "incoming": sha(contents)
                }, "Unreviewed local collision")
        for path, record in old.get("outputs", {}).items():
            require(record["owner"] == slug and sha((root / path).read_bytes()) == record["sha256"],
                    "Edited or unowned generated output")
            if path not in expected:
                approval = approvals.get("retire", {}).get(path, {})
                require(path in changes and changes[path] is None and record["source"] not in new["files"]
                        and approval.get("replacement") in expected and approval.get("sha256") == record["sha256"],
                        "Unapproved retirement")
                allowed.add(path)
            else:
                require(expected[path] == record["source"], "Changed source ownership")
    require(changes.keys() <= allowed, "Unexpected path in project delta")


def verify(root, changes, mode):
    require(mode in ("refresh", "due", "projects") and changes, "Empty or unknown candidate")
    for path, content in changes.items():
        require(re.fullmatch(r"_astro/(src/data|src/content/docs/docs|assets/project-assets)/[a-z0-9_/-]+\.[a-z]+",
                             path), "Unsafe destination")
        dest = root / path
        require(dest.resolve() == dest and (dest.is_file() or not dest.exists()), "Invalid destination")
        require((dest.read_bytes() if dest.exists() else None) != content, "Unchanged file in candidate")
    for path in changes.keys() & STATS_PACKAGES.keys():
        require(changes[path] is not None, "Cannot remove statistics")
        snapshot = json.loads(changes[path])
        read_score(snapshot)
        require(set(snapshot) == {*SCORE_KEYS, "date"}
                and snapshot_date(snapshot) >= snapshot_date(read(root, path)), "Invalid statistics update")
    if mode == "projects":
        verify_projects(root, changes)
    else:
        require(changes.keys() <= STATS_PACKAGES.keys(), "Unexpected statistics path")


def encode(base, changes):
    files = {"additions": [], "deletions": []}
    for path, data in sorted(changes.items()):
        if data is None:
            files["deletions"].append({"path": path})
        else:
            files["additions"].append({"path": path, "contents": base64.b64encode(data).decode()})
    return json.dumps({"base": base, "files": files}, sort_keys=True).encode()


def decode(root, payload, digest, base, mode):
    require(len(payload) <= MAX_BUNDLE and sha(payload) == digest, "Candidate digest mismatch")
    bundle = json.loads(payload)
    require(bundle["base"] == base and re.fullmatch("[0-9a-f]{40}", base), "Wrong candidate revision")
    files = bundle["files"]
    changes = {f["path"]: base64.b64decode(f["contents"], validate=True) for f in files["additions"]}
    changes.update({f["path"]: None for f in files["deletions"]})
    require(encode(base, changes) == payload, "Duplicate or noncanonical changes")
    verify(root, changes, mode)
    return files


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def github(path, data=None):
    token = os.getenv("GH_TOKEN")
    require(token, "GitHub credential unavailable")
    request = Request("https://api.github.com/" + path, headers={
        "Authorization": "Bearer " + token, "Content-Type": "application/json",
        "Accept": "application/vnd.github+json", "User-Agent": "portfolio-writer",
    }, data=json.dumps(data).encode() if data else None)
    try:
        with build_opener(NoRedirect()).open(request, timeout=30) as response:
            return json.load(response)
    except HTTPError as error:
        with error:
            raise Rejected(f"GitHub refused the request (HTTP {error.code}). Check access and branch rules.") from None


def current(base):
    branch = github(f"repos/{REPO}/branches/main")
    require(branch["name"] == "main" and branch["protected"] is False
            and github(f"repos/{REPO}/rules/branches/main") == [],
            "Branch rules detected. Stop for owner review of a PR path.")
    return branch["commit"]["sha"] == base


def publish(base, files):
    if not current(base):
        return "drift"
    title = ("Refresh portfolio package statistics" if files["additions"] and
             all(item["path"] in STATS_PACKAGES for item in files["additions"]) and not files["deletions"]
             else "Synchronize verified portfolio projects")
    result = github("graphql", {"query": MUTATION, "variables": {"input": {
        "branch": {"repositoryNameWithOwner": REPO, "branchName": "main"},
        "expectedHeadOid": base, "message": {"headline": title}, "fileChanges": files,
    }}})
    if result.get("errors"):
        if not current(base):
            return "drift"
        raise Rejected("Commit refused. Check App access and branch rules before retrying.")
    oid = result["data"]["createCommitOnBranch"]["commit"]["oid"]
    require(re.fullmatch("[0-9a-f]{40}", oid), "Missing commit confirmation")
    print(f"Committed validated portfolio changes at {oid}.")
    return "committed"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["apply", "preflight", "commit"])
    parser.add_argument("bundle", type=Path)
    args = parser.parse_args()
    require(os.getenv("GITHUB_REPOSITORY") == REPO and os.getenv("GITHUB_REF") == "refs/heads/main",
            "Publishing is restricted to portfolio main")
    base = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    if base != os.environ["BASE"]:
        require(args.command != "apply", "Wrong validation checkout")
        result = "drift"
    else:
        with args.bundle.open("rb") as stream:
            files = decode(Path.cwd(), stream.read(MAX_BUNDLE + 1), os.environ["DIGEST"], base, os.environ["MODE"])
        if args.command == "apply":
            for item in files["additions"]:
                dest = Path(item["path"])
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(base64.b64decode(item["contents"]))
            for item in files["deletions"]:
                Path(item["path"]).unlink()
            return
        if args.command == "preflight":
            result = "ready" if current(base) else "drift"
        else:
            result = publish(base, files)
    with open(os.environ["GITHUB_OUTPUT"], "a") as output:
        print(f"result={result}", file=output)
    if result == "drift":
        print("Main advanced. Discarding the candidate.")


if __name__ == "__main__":
    try:
        main()
    except Rejected as error:
        raise SystemExit(str(error)) from None
    except (ValueError, OSError, TypeError, KeyError, AttributeError):
        raise SystemExit("Invalid candidate or GitHub response. Publication stopped.") from None
