"""Validate local HTML, anchor and asset references, and public project links."""

import argparse
from pathlib import Path
import re
import sys
import time
from urllib.error import HTTPError, URLError
from urllib.parse import unquote, urljoin, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

from html5lib import HTMLParser
from markdown_it import MarkdownIt

SITE_ORIGIN = "https://portfolio.invalid/"
PUBLIC_PROJECT_HOSTS = {"github.com", "pub.dev"}
MAX_ATTEMPTS = 3


def inspect_site(root):
    documents = {}
    descriptions = {}
    problems = []
    project_links = set()
    for file in sorted(root.rglob("*.html")):
        parts = file.relative_to(root).parts
        if parts[0] == "_astro" or any(part.startswith(".") for part in parts):
            continue
        html = file.read_text(encoding="utf-8")
        # Search Console uses a plain-text response at a root .html URL.
        if len(parts) == 1 and re.fullmatch(r"google[0-9a-f]{16}\.html", file.name):
            if html.strip() != f"google-site-verification: {file.name}":
                problems.append(f"{file.name}: Invalid Google site verification response")
            continue
        parser = HTMLParser(namespaceHTMLElements=False)
        # Expressive Code uses DEL as its clipboard-only newline separator.
        html = re.sub(r'(<button[^>]*\bdata-code=")([^"]*)(")',
                      lambda match: match[1] + match[2].replace("\x7f", "\n") + match[3], html)
        document = parser.parse(html)
        ids = set()
        for element in document.iter():
            identifier = element.get("id")
            if identifier:
                if identifier in ids:
                    problems.append(f"{file.relative_to(root)}: Duplicate ID {identifier!r}")
                ids.add(identifier)
        for (line, column), code, details in parser.errors:
            problems.append(f"{file.relative_to(root)}:{line}:{column}: {code} {details}")
        documents[file] = (document, ids)

    for file, (document, _) in documents.items():
        relative = file.relative_to(root)
        if relative.parts[0] == "docs":
            meta = document.findall("head/meta")
            search = [tag.get("content", "").strip() for tag in meta if tag.get("name") == "description"]
            sharing = [tag.get("content", "").strip() for tag in meta if tag.get("property") == "og:description"]
            if len(search) != 1 or not search[0] or search != sharing:
                problems.append(f"{relative}: Expected one matching, nonempty description and og:description")
            else:
                summary = " ".join(search[0].split()).casefold()
                previous = descriptions.setdefault(summary, relative)
                if previous != relative:
                    problems.append(f"{relative}: Duplicate description from {previous}")
        for element in document.iter():
            for attribute in ("href", "src"):
                address = element.get(attribute)
                if not address:
                    continue
                target = urlsplit(urljoin(SITE_ORIGIN + relative.as_posix(), address))
                if target.netloc != "portfolio.invalid" or target.scheme != "https":
                    continue
                path = root / unquote(target.path).lstrip("/")
                if path.is_dir():
                    path /= "index.html"
                if not path.is_file():
                    problems.append(f"{relative}: Missing local target {address!r}")
                elif target.fragment and path in documents and unquote(target.fragment) not in documents[path][1]:
                    problems.append(f"{relative}: Missing anchor {address!r}")
        for element in document.iter():
            is_projects_section = element.tag == "section" and element.get("id") == "projects"
            is_documentation = relative.parts[0] == "docs" and element.tag == "main"
            if is_projects_section or is_documentation:
                for link in element.iter("a"):
                    href = link.get("href", "")
                    if urlsplit(href).netloc in PUBLIC_PROJECT_HOSTS:
                        project_links.add(href)
    # Check external index destinations with the same redirect and retry policy as HTML.
    # The Markdown companions reuse the links in their corresponding rendered articles.
    for file in [root / "llms.txt", *root.glob("docs/*/llms.txt")]:
        if file.is_file():
            for token in MarkdownIt().parse(file.read_text(encoding="utf-8")):
                for child in token.children or []:
                    if child.type == "link_open" and allowed_project_url(child.attrGet("href")):
                        project_links.add(child.attrGet("href"))
    return problems, project_links


def allowed_project_url(url):
    target = urlsplit(url)
    return target.scheme == "https" and target.netloc in PUBLIC_PROJECT_HOSTS


class PublicRedirects(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not allowed_project_url(newurl):
            raise URLError("Redirect target is outside the public project host list")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def check_project_link(opener, url):
    if not allowed_project_url(url):
        return "warning", "Host is outside the public project host list"

    request = Request(url, headers={"User-Agent": "Portfolio link check/1.0"})
    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            with opener.open(request, timeout=6) as response:
                return "ok", f"HTTP {response.status} (attempt {attempt})"
        except HTTPError as error:
            with error:
                detail = f"HTTP {error.code}"
                if error.code in {404, 410}:
                    return "error", detail
                if error.code not in {408, 425, 429} and error.code < 500:
                    return "warning", detail
                retry_after = error.headers.get("Retry-After", "")
                delay = min(8, int(retry_after)) if retry_after.isdecimal() else attempt
        except (URLError, TimeoutError) as error:
            detail = str(error)
            delay = attempt
        if attempt < MAX_ATTEMPTS:
            print(f"Retrying {url} after {detail} (attempt {attempt}/{MAX_ATTEMPTS})")
            time.sleep(delay)
    return "warning", f"{detail} after {MAX_ATTEMPTS} attempts"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project-links", action="store_true", help="Also check public project links")
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[2],
                        help="Directory containing the static site")
    args = parser.parse_args()
    root = args.root.resolve()
    if not (root / "index.html").is_file():
        parser.error(f"No homepage in {root}")
    problems, project_links = inspect_site(root)
    for problem in problems:
        print(f"::error::{problem}")
    if problems:
        return 1
    print("HTML, local anchors, and asset references passed.")
    if not args.project_links:
        return 0

    opener = build_opener(PublicRedirects())
    broken = False
    for url in sorted(project_links):
        result, detail = check_project_link(opener, url)
        prefix = "" if result == "ok" else f"::{result}::"
        print(f"{prefix}{url}: {detail}")
        broken |= result == "error"
    return int(broken)


if __name__ == "__main__":
    sys.exit(main())
