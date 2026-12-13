"""Stage verified public inputs. No writes to live docs, manifests or statistics."""

import argparse
import base64
from dataclasses import dataclass
from hashlib import sha1, sha256
from http.client import HTTPException
import json
from pathlib import Path
from urllib.parse import quote

from project_registry import DATA, load_registry, validate_registry
from public_api import GITHUB, PUB, PublicAPI
from sync_metadata import commit_id, metadata, package_info, release_info, verify_package, version

MAX_FILES = 32
MAX_FILE = 1024 * 1024
MAX_TOTAL = 5 * MAX_FILE


@dataclass
class Candidate:
    source: dict
    contents: dict[str, bytes]
    facts: dict
    confirmed_absent: frozenset[str] = frozenset()


def resolve_tag(api, root, tag):
    ref = api.get(root + "/git/ref/tags/" + tag)
    if ref["ref"] != "refs/tags/" + tag:
        raise ValueError("tag reference mismatch")
    obj = ref["object"]
    for _ in range(5):
        oid = commit_id(obj["sha"])
        if obj["type"] == "commit":
            return oid
        if obj["type"] != "tag":
            break
        annotated = api.get(root + "/git/tags/" + oid)
        if annotated["sha"] != oid:
            raise ValueError("tag object mismatch")
        obj = annotated["object"]
    raise ValueError("invalid or deeply nested tag")


def resolve(api, root, project, repo, release, package, previous):
    if previous and previous["repository"] != project["repository"]:
        raise ValueError("repository handoff requires review")
    if project["syncStrategy"] == "default-branch":
        branch = repo["default_branch"]
        if not isinstance(branch, str) or not branch or branch in (".", "..") or len(branch) > 255:
            raise ValueError("invalid default branch")
        ref = api.get(root + "/git/ref/heads/" + quote(branch, safe=""))
        if ref["ref"] != "refs/heads/" + branch or ref["object"]["type"] != "commit":
            raise ValueError("branch reference mismatch")
        return branch, commit_id(ref["object"]["sha"]), None

    number = verify_package(release, package)
    tag = release["tag"]
    commit = resolve_tag(api, root, tag)
    if previous and previous["version"] is not None:
        old = version(previous["version"])
        if version(number) < old:
            raise ValueError("release downgrade")
        if version(number) == old and (tag != previous["ref"] or commit != previous["commit"]):
            raise ValueError("release tag moved")
    return tag, commit, number


def fetch_files(api, root, commit, paths, removed=frozenset()):
    if len(paths) > MAX_FILES or len(removed) > MAX_FILES:
        raise ValueError("too many files")
    obj = api.get(root + "/git/commits/" + commit)
    if obj["sha"] != commit:
        raise ValueError("commit mismatch")
    root_tree = commit_id(obj["tree"]["sha"])
    trees = {}
    contents = {}
    total = 0
    for path in sorted(set(paths) | removed):
        tree = root_tree
        parts = path.split("/")
        for index, name in enumerate(parts):
            if tree not in trees:
                data = api.get(root + "/git/trees/" + tree)
                if data["truncated"] is not False or data["sha"] != tree:
                    raise ValueError("incomplete tree")
                entries = {entry["path"]: entry for entry in data["tree"]}
                if len(entries) != len(data["tree"]):
                    raise ValueError("duplicate tree paths")
                trees[tree] = entries
            entry = trees[tree].get(name)
            if entry is None:
                if path in removed:
                    break
                raise ValueError("missing approved file or directory")
            tree = commit_id(entry["sha"])
            if index < len(parts) - 1 and (entry["type"], entry["mode"]) != ("tree", "040000"):
                raise ValueError("invalid directory")
        if path in removed:
            if entry is not None:
                raise ValueError("previous source still present")
            continue
        if (entry["type"], entry["mode"]) != ("blob", "100644"):
            raise ValueError("expected a regular file")
        size = entry["size"]
        if type(size) is not int or not 0 < size <= MAX_FILE or total + size > MAX_TOTAL:
            raise ValueError("file budget exceeded")
        total += size
        blob = api.get(root + "/git/blobs/" + tree)
        if blob["encoding"] != "base64" or blob["sha"] != tree:
            raise ValueError("invalid blob")
        content = base64.b64decode(blob["content"].replace("\n", ""), validate=True)
        # Git's object ID binds both the header and the exact bytes.
        digest = sha1(f"blob {size}\0".encode() + content, usedforsecurity=False).hexdigest()
        if len(content) != size or digest != tree:
            raise ValueError("blob integrity mismatch")
        contents[path] = content
    return contents


def stage(api, project, previous):
    root = GITHUB + project["repository"]
    repo = api.get(root)
    if (repo["private"] is not False or repo["visibility"] != "public"
            or repo["full_name"] != project["repository"]):
        raise ValueError("unapproved or private repository")
    release = release_info(api.get(root + "/releases/latest", optional=True))
    name = project.get("pubPackage")
    package = package_info(name, api.get(PUB + name, optional=True) if name else None)
    ref, commit, number = resolve(api, root, project, repo, release, package, previous)
    removed = frozenset((previous or {}).get("files", {})).difference(project["include"])
    files = fetch_files(api, root, commit, project["include"], removed)
    source = {
        "repository": project["repository"], "ref": ref, "commit": commit, "version": number,
        "strategy": project["syncStrategy"],
        "files": {path: sha256(content).hexdigest() for path, content in files.items()},
        "routeMap": project.get("routeMap", {}), "assetMap": project.get("assetMap", {}),
    }
    license_data = api.get(root + "/license?ref=" + commit, optional=True)
    return Candidate(source, files, metadata(repo, release, package, license_data, source), removed)


def reconcile(projects, previous, facts, target="all", api=None):
    """Return isolated candidates. A failure never changes the prior source or metadata."""
    validate_registry(projects)
    if target != "all" and not any(p["slug"] == target for p in projects):
        raise ValueError("unknown project")
    api = api or PublicAPI()
    candidates = {}
    report = {}
    for project in projects:
        slug = project["slug"]
        if target not in ("all", slug):
            continue
        if not project["syncEnabled"]:
            report[slug] = "disabled"
            continue
        prior = previous.get(slug)
        try:
            candidate = stage(api, project, prior)
        except (ValueError, KeyError, TypeError, AttributeError, OSError, HTTPException,
                RecursionError, OverflowError) as error:
            # Never echo exception details derived from remote fields.
            reason = str(error) if type(error) is ValueError else ""
            if reason not in {"package unavailable", "package and release versions disagree",
                              "release downgrade", "release tag moved", "no stable GitHub release",
                              "missing approved file or directory", "unapproved or private repository"}:
                reason = "source validation or fetch failed"
            report[slug] = "failed: " + reason
            continue
        candidates[slug] = candidate
        old_source = {key: prior.get(key) for key in candidate.source} if prior else None
        if candidate.source == old_source and candidate.facts == facts.get(slug):
            report[slug] = "unchanged"
        else:
            report[slug] = "staged"
    return candidates, report


def dump(path, value):
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", default="all")
    parser.add_argument("--stage", type=Path, required=True, help="New temporary directory")
    args = parser.parse_args()
    manifest = DATA / "sync-manifest.json"
    previous = json.loads(manifest.read_text()) if manifest.exists() else {}
    facts = json.loads((DATA / "project-metadata.json").read_text())
    try:
        candidates, report = reconcile(load_registry(), previous, facts, args.project)
    except ValueError as error:
        parser.error(str(error))
    args.stage.mkdir()
    for slug, candidate in candidates.items():
        for path, content in candidate.contents.items():
            output = args.stage / slug / path
            output.parent.mkdir(parents=True, exist_ok=True)
            output.write_bytes(content)
        facts[slug] = candidate.facts
        previous[slug] = candidate.source
    dump(args.stage / "sources.json", previous)
    dump(args.stage / "project-metadata.json", facts)
    dump(args.stage / "report.json", report)
    print(json.dumps(report, sort_keys=True))
    return int(any(status.startswith("failed:") for status in report.values()))


if __name__ == "__main__":
    raise SystemExit(main())
