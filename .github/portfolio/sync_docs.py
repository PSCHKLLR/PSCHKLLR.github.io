"""Convert complete, pinned source candidates to a reviewed static-site overlay."""

import argparse
from dataclasses import dataclass
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path, PurePosixPath
import re
from urllib.parse import unquote, urlsplit

from github_slugger import GithubSlugger
from mdformat._util import build_mdit
from mdformat.renderer import MDRenderer
from PIL import Image

from project_registry import DATA, load_registry, validate_registry
from sync_metadata import commit_id
from sync_projects import MAX_FILE, MAX_TOTAL, dump, reconcile

ROOT = DATA.parents[2]
DOCS = "_astro/src/content/docs/docs"
ASSETS = "_astro/assets/project-assets"
FORMATS = {".png": "PNG", ".jpg": "JPEG", ".jpeg": "JPEG", ".webp": "WEBP"}


def digest(data):
    return sha256(data).hexdigest()


def image_bytes(path, data):
    fmt = FORMATS[PurePosixPath(path).suffix]
    with Image.open(BytesIO(data), formats=[fmt]) as image:
        if image.width * image.height > 12_000_000 or getattr(image, "is_animated", False):
            raise ValueError("unsupported image dimensions or animation")
        # Decode and re-encode pixel data only. Drop metadata and trailing bytes.
        clean = image.convert("RGB" if fmt == "JPEG" else "RGBA")
        clean.info.clear()
        result = BytesIO()
        clean.save(result, format=fmt)
        if result.tell() > MAX_FILE:
            raise ValueError("encoded asset too large")
        return result.getvalue()


def frontmatter(data):
    text = data.decode("utf-8").replace("\r\n", "\n")
    if re.search(r"[\x00-\x08\x0b-\x1f\x7f]", text):
        raise ValueError("unsupported control character")
    lines = text.split("\n", 4)
    if len(lines) != 5 or lines[0] != "---" or lines[3] != "---" or not lines[4].strip():
        raise ValueError("expected exactly two frontmatter fields and body")
    fields = {}
    for line in lines[1:3]:
        key, sep, value = line.partition(": ")
        if not sep or key not in ("title", "description") or key in fields:
            raise ValueError("invalid frontmatter key")
        value = value.strip()
        if value.startswith('"'):
            value = json.loads(value)
        elif re.search(r"^[-?#&*!|>'%@{}\[\]]|: | #", value):
            raise ValueError("quote complex values as JSON strings")
        if not value.strip() or len(value) > 500 or re.search(r"[<>{}\x00-\x1f]", value):
            raise ValueError("invalid title or description")
        fields[key] = json.dumps(value)
    header = f'---\ntitle: {fields["title"]}\ndescription: {fields["description"]}\n---\n\n'
    return header, lines[4]


def parse_page(data):
    header, body = frontmatter(data)
    parser = build_mdit(MDRenderer, extensions=["gfm"])
    # Expose even unsafe links as tokens so policy can reject them explicitly.
    parser.validateLink = lambda url: True
    env = {}
    tokens = parser.parse(body, env)
    lines = body.split("\n")
    anchors = set()
    slugger = GithubSlugger()
    for i, token in enumerate(tokens):
        if token.type == "heading_open":
            children = tokens[i + 1].children
            title = "".join(t.content for t in children if t.type in ("text", "code_inline"))
            anchor = slugger.slug(title.strip())
            if token.tag == "h1" or not anchor:
                raise ValueError("invalid heading")
            anchors.add(anchor)
        if token.type == "fence":
            close = lines[token.map[1] - 1].strip()
            if (not re.fullmatch(re.escape(token.markup[0]) + "{%d,}" % len(token.markup), close)
                    or token.map[1] - token.map[0] < 2
                    or not re.fullmatch(r"[a-zA-Z0-9_+.-]*", token.info.strip())):
                raise ValueError("unsafe fence options or unclosed code")
        if token.type == "table_open":
            start, end = token.map
            widths = [len(re.split(r"(?<!\\)\|", line.strip().strip("|"))) for line in lines[start:end]]
            if len(set(widths)) != 1:
                raise ValueError("inconsistent table columns")
        if token.type == "html_block":
            raise ValueError("HTML is not allowed")
        for child in token.children or []:
            if child.type == "html_inline" or (child.type == "text" and re.search(
                    r"(^|\n)\s*(?:import|export)\b|[{}]|<[!/?A-Za-z]", child.content)):
                raise ValueError("active markup or module syntax")
            if child.type == "image" and (not child.content.strip()
                    or any(part.type != "text" for part in child.children or [])):
                raise ValueError("expected a plain image description")
    return header, parser, tokens, env, anchors


def destination(project, name):
    slug = project["slug"]
    if name.endswith(".md"):
        topic = project.get("routeMap", {}).get(name, PurePosixPath(name).stem)
        return f"{DOCS}/{slug}/{topic}.md", f"/docs/{slug}/{topic}/"
    asset = project["assetMap"][name]
    return f"{ASSETS}/{slug}/{asset}", f"/project-assets/{slug}/{asset}"


def link(url, image, current, routes, anchors, source):
    parsed = urlsplit(url)
    if re.search(r"[\x00-\x20\\]", unquote(url)) or url.startswith("//"):
        raise ValueError("invalid URL")
    if parsed.scheme:
        if image or parsed.scheme != "https" or not parsed.hostname or parsed.username is not None:
            raise ValueError("unsupported URL")
        prefix = f"/{source['repository']}/blob/"
        if parsed.hostname == "github.com" and parsed.path.lower().startswith(prefix.lower()):
            ref, sep, path = parsed.path[len(prefix):].partition("/")
            if (not ref or not sep or "%" in path or parsed.query
                    or any(not part or part.startswith(".") for part in path.split("/"))):
                raise ValueError("invalid repository source link")
            return f"https://github.com{prefix}{source['commit']}/{path}" + (
                "#" + parsed.fragment if parsed.fragment else "")
        return url
    if parsed.netloc or parsed.query or "%" in parsed.path or parsed.path.startswith("/"):
        raise ValueError("invalid project path")
    path = PurePosixPath(parsed.path)
    if any(part.startswith(".") or not re.fullmatch(r"[\w.-]+", part) for part in path.parts):
        raise ValueError("hidden or escaping path")
    target = str(PurePosixPath(current).parent / path) if parsed.path else current
    fragment = unquote(parsed.fragment)
    if target in routes:
        if image and target in anchors:
            raise ValueError("expected a mapped asset")
        if fragment and fragment not in anchors.get(target, set()):
            raise ValueError("unknown page fragment")
        return routes[target] + ("#" + parsed.fragment if fragment else "")
    if image or path.suffix.lower() not in {".dart", ".py", ".ts", ".kt", ".swift"}:
        raise ValueError("unmapped relative link")
    if fragment and not re.fullmatch(r"L[1-9][0-9]*(?:-L[1-9][0-9]*)?", fragment):
        raise ValueError("invalid source line")
    return (f"https://github.com/{source['repository']}/blob/{source['commit']}/{target}"
            + ("#" + fragment if fragment else ""))


def targets(tokens):
    return [(child.type, child.attrs.get("href", child.attrs.get("src")))
            for token in tokens for child in token.children or [] if child.type in ("link_open", "image")]


def check_install_version(tokens, package, version):
    """Reject stale exact pins in the installation topic, leaving migration examples alone."""
    command = re.compile(
        rf"^[ \t]*(?:\$[ \t]+)?(?:flutter|dart)[ \t]+pub[ \t]+add[ \t]+"
        rf"{re.escape(package)}:([0-9]+\.[0-9]+\.[0-9]+)(?=\s|$)", re.MULTILINE
    )
    for token in tokens:
        if token.type in ("fence", "code_block"):
            for match in command.finditer(token.content):
                if match[1] != version:
                    raise ValueError("install version differs from verified release")


def transform(project, candidate):
    source = candidate.source
    commit_id(source["commit"])
    if (source["repository"] != project["repository"] or not project["syncEnabled"]
            or source["strategy"] != project["syncStrategy"]
            or source["routeMap"] != project.get("routeMap", {})
            or source["assetMap"] != project.get("assetMap", {})
            or set(candidate.contents) != set(project["include"])
            or set(source["files"]) != set(candidate.contents)):
        raise ValueError("incomplete or mismatched candidate")
    pages, routes, anchors, outputs = {}, {}, {}, {}
    for name, data in candidate.contents.items():
        if len(data) > MAX_FILE or digest(data) != source["files"][name]:
            raise ValueError("changed staged input")
        dest, routes[name] = destination(project, name)
        if name.endswith(".md"):
            pages[name] = parse_page(data)
            anchors[name] = pages[name][-1]
            if (PurePosixPath(dest).name == "installation.md" and project.get("pubPackage")
                    and source["version"] is not None):
                check_install_version(pages[name][2], project["pubPackage"], source["version"])
        else:
            outputs[dest] = image_bytes(name, data)
    for name, (header, parser, tokens, env, _) in pages.items():
        for token in tokens:
            for child in token.children or []:
                if child.type in ("link_open", "image"):
                    image = child.type == "image"
                    key = "src" if image else "href"
                    child.attrs[key] = link(child.attrs[key], image, name, routes, anchors, source)
                    child.meta.pop("label", None)
        rendered = parser.renderer.render(tokens, parser.options, env)
        data = (header + rendered).encode()
        _, _, generated, _, new_anchors = parse_page(data)
        if (len(data) > MAX_FILE or new_anchors != anchors[name]
                or targets(tokens) != targets(generated)):
            raise ValueError("unstable generated page")
        outputs[destination(project, name)[0]] = data
    if sum(map(len, outputs.values())) > MAX_TOTAL:
        raise ValueError("project exceeds output limit")
    return outputs


def local_hash(root, path):
    current = root
    for part in PurePosixPath(path).parts:
        current = current / part
        if current.is_symlink():
            raise ValueError("symlink in destination")
    return digest(current.read_bytes()) if current.exists() else None


@dataclass
class Plan:
    manifest: dict
    writes: dict[str, bytes]
    removals: list[str]


def plan_project(root, project, candidate, previous, approvals):
    """Review the entire project before exposing a single write or removal."""
    validate_registry([project])
    slug = project["slug"]
    outputs = transform(project, candidate)
    old = previous.get("outputs", {})
    if previous and (previous["repository"] != project["repository"] or not old):
        raise ValueError("unverified previous ownership")
    removals = []
    writes = {}
    records = {}
    for path, record in old.items():
        valid_page = re.fullmatch(rf"{DOCS}/{slug}/[a-z0-9][a-z0-9-]*\.md", path)
        valid_asset = re.fullmatch(rf"{ASSETS}/{slug}/[a-z0-9][a-z0-9_-]*\.(?:png|jpg|jpeg|webp)", path)
        if (record["owner"] != slug or not (valid_page or valid_asset)
                or PurePosixPath(path).name in ("index.md", "statistics.md")
                or record["source"] not in previous["files"]):
            raise ValueError("invalid destination ownership")
        current = local_hash(root, path)
        if not current or current != record["sha256"]:
            raise ValueError("missing or edited generated file")
        if path not in outputs:
            approval = approvals.get("retire", {}).get(path, {})
            if (record["source"] not in candidate.confirmed_absent or approval.get("sha256") != current
                    or approval.get("replacement") not in outputs
                    or approval["replacement"].endswith(".md") != bool(valid_page)):
                raise ValueError("unconfirmed removal or route transition")
            removals.append(path)
    for name in project["include"]:
        path, _ = destination(project, name)
        after = digest(outputs[path])
        current = local_hash(root, path)
        if path.endswith(".md"):
            alternatives = (path + "x", path[:-3] + "/index.md", path[:-3] + "/index.mdx")
            if any(local_hash(root, other) is not None for other in alternatives):
                raise ValueError("local page owns this route")
        if current is not None and path not in old:
            approved = approvals.get("handoff", {}).get(path)
            if not path.endswith(".md") or approved != {"local": current, "incoming": after}:
                raise ValueError("unapproved first handoff")
        if path in old and old[path]["source"] != name:
            raise ValueError("source ownership changed")
        records[path] = {"owner": slug, "source": name, "sha256": after}
        if current != after:
            writes[path] = outputs[path]
    return Plan({**candidate.source, "outputs": records}, writes, sorted(removals))


def prepare(root, projects, candidates, previous, facts, approvals, report):
    """Keep the previous metadata and outputs together on any transformation failure."""
    manifest = previous.copy()
    metadata = facts.copy()
    writes, removals = {}, []
    for project in projects:
        slug = project["slug"]
        if slug not in candidates:
            continue
        candidate = candidates[slug]
        try:
            plan = plan_project(root, project, candidate, previous.get(slug, {}), approvals)
        except (ValueError, TypeError, KeyError, OSError, Image.DecompressionBombError,
                RecursionError, OverflowError, IndexError, SyntaxError):
            report[slug] = "failed: content or ownership check"
            continue
        writes.update(plan.writes)
        removals.extend(plan.removals)
        manifest[slug] = plan.manifest
        metadata[slug] = candidate.facts
        if plan.writes or plan.removals or manifest[slug] != previous.get(slug):
            report[slug] = "staged"
    return manifest, metadata, writes, sorted(removals)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", default="all")
    parser.add_argument("--stage", type=Path, required=True, help="New temporary directory")
    args = parser.parse_args()
    projects = load_registry()
    previous = json.loads((DATA / "sync-manifest.json").read_text())
    facts = json.loads((DATA / "project-metadata.json").read_text())
    approvals = json.loads(Path(__file__).with_name("handoffs.json").read_text())
    candidates, report = reconcile(projects, previous, facts, args.project)
    manifest, metadata, writes, removals = prepare(ROOT, projects, candidates, previous, facts, approvals, report)
    args.stage.mkdir()
    for path, content in writes.items():
        output = args.stage / "overlay" / path
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_bytes(content)
    for name, result, original in [("sync-manifest", manifest, previous), ("project-metadata", metadata, facts)]:
        if result != original:
            output = args.stage / "overlay" / "_astro/src/data" / f"{name}.json"
            output.parent.mkdir(parents=True, exist_ok=True)
            dump(output, result)
    dump(args.stage / "remove.json", removals)
    dump(args.stage / "report.json", report)
    print(json.dumps(report, sort_keys=True))
    return int(any(status.startswith("failed:") for status in report.values()))


if __name__ == "__main__":
    raise SystemExit(main())
