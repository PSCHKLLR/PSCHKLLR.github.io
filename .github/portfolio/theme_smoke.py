"""Check the built Astro portfolio and docs theme in Chromium."""

import argparse
import functools
import http.server
import json
from pathlib import Path
import threading

from playwright.sync_api import expect, sync_playwright

from project_registry import load_registry


def check_contrast(page):
    ratios = page.evaluate(r"""() => {
      const probe = document.createElement('span');
      document.body.append(probe);
      function luminance(token) {
        probe.style.color = `var(${token})`;
        const [r, g, b] = getComputedStyle(probe).color.match(/\d+/g).map(Number);
        const linear = [r, g, b].map((channel) => {
          const srgb = channel / 255;
          return srgb <= 0.04045 ? srgb / 12.92 : ((srgb + 0.055) / 1.055) ** 2.4;
        });
        return linear[0] * 0.2126 + linear[1] * 0.7152 + linear[2] * 0.0722;
      }
      const ratios = {};
      for (const surface of ['background', 'surface', 'surface-alt']) {
        for (const ink of ['text', 'text-muted', 'accent', 'focus', 'control-border']) {
          const values = [luminance(`--color-${surface}`), luminance(`--color-${ink}`)];
          ratios[`${ink} on ${surface}`] = (Math.max(...values) + 0.05) / (Math.min(...values) + 0.05);
        }
      }
      const button = [luminance('--color-accent'), luminance('--color-on-accent')];
      ratios['accent button text'] = (Math.max(...button) + 0.05) / (Math.min(...button) + 0.05);
      probe.remove();
      return ratios;
    }""")
    for pair, ratio in ratios.items():
        threshold = 3 if pair.startswith(("focus", "control-border")) else 4.5
        assert ratio >= threshold, f"{pair}: {ratio:.2f} < {threshold}"


def check_layout_and_fonts(page, route):
    expect(page.locator("h1")).to_be_visible()
    assert page.locator("body").evaluate("body => getComputedStyle(body).fontFamily").startswith(
        '"Geist Sans"'
    ), route
    assert page.evaluate("""async () => {
      const sans = await document.fonts.load('1em "Geist Sans"');
      const mono = await document.fonts.load('1em "Geist Mono"');
      return sans[0]?.status === 'loaded' && mono[0]?.status === 'loaded';
    }"""), route
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), route
    page.keyboard.press("Tab")
    focus = page.locator(":focus-visible")
    expect(focus).to_have_text("Skip to content")
    expect(focus).to_have_css("outline-style", "solid")
    expect(focus).to_have_css("outline-width", "2px")
    focus.press("Enter")
    expect(page.locator("main:focus, main :focus")).to_have_count(1)


def check_project_cards(page):
    projects = load_registry()
    published = [item for item in projects if item["status"] == "Published"]
    expect(page.locator("#projects .featured")).to_have_count(len(published))
    expect(page.locator("#projects .card")).to_have_count(len(projects))
    for project in projects:
        slug, title = project["slug"], project["title"]
        category = page.get_by_role("region", name=project["category"], exact=True)
        card = category.locator(f"article#{slug}")
        expect(card.get_by_role("heading", name=title, exact=True)).to_be_visible()
        expect(card.get_by_text(project["description"], exact=True)).to_be_visible()
        expect(card.get_by_text(project["status"], exact=True)).to_be_visible()
        if project["status"] != "Published":
            expect(page.locator(f".project-grid > #{slug}")).to_be_visible()
            expect(card.locator("dl")).to_have_count(0)
            expect(card.get_by_role("link")).to_have_attribute("href", f"/docs/{slug}/")
            expect(card.get_by_role("link")).to_have_accessible_name(f"View project: {title}")
            continue

        expect(card).to_have_accessible_name(title)
        expect(card.locator(".published")).to_have_text("Published")
        expect(card.get_by_text(project["technologyLine"], exact=True)).to_be_visible()
        expect(card.locator(".compact-stats")).to_be_visible()
        links = {
            f"pub.dev points for {title}": f"https://pub.dev/packages/{project['pubPackage']}",
            f"Documentation for {title}": f"/docs/{slug}/",
            f"{title} source on GitHub": f"https://github.com/{project['repository']}",
        }
        for label, href in links.items():
            link = card.get_by_role("link", name=label, exact=True)
            expect(link).to_be_visible()
            expect(link).to_have_attribute("href", href)


def capture_review(browser, origin, output, revision):
    output.mkdir(parents=True, exist_ok=True)
    captures = []
    views = [
        (904, 900, "light", ("portfolio", "docs")),
        (904, 900, "dark", ("portfolio", "docs")),
        (390, 844, "light", ("portfolio", "docs")),
        (390, 844, "dark", ("portfolio", "docs")),
        (1440, 1000, "light", ("docs",)),
    ]
    views.extend((width, 900, scheme, ("directory", "archive"))
                 for width in (320, 1440) for scheme in ("light", "dark"))
    views.extend((width, 900, scheme, ("keypad", "keypad-quick-start", "keypad-configuration", "keypad-api", "keypad-statistics"))
                 for width in (320, 390, 768, 1440) for scheme in ("light", "dark"))
    views.extend((320, 844, scheme, ("api",)) for scheme in ("light", "dark"))
    for width, height, scheme, routes in views:
        if "docs" in routes and width in (390, 1440):
            routes += ("api", "changelog", "installation", "quick-start", "interactive_sparkline_chart")
        if "docs" in routes and width in (390, 904):
            routes += ("directory",)
        for name in routes:
            path = "/" if name == "portfolio" else "/docs/flutter_true_time/"
            if name.startswith("keypad"):
                path = "/docs/secure_scramble_keypad/"
                if name.startswith("keypad-"):
                    path += name.removeprefix("keypad-") + "/"
            elif name == "archive":
                path = "/docs/archive/"
            elif name == "directory":
                path = "/docs/"
            elif name == "interactive_sparkline_chart":
                path = "/docs/interactive_sparkline_chart/"
            elif name in ("api", "changelog", "installation", "quick-start"):
                path += name + "/"
            viewport = {"width": width, "height": height}
            page = browser.new_page(viewport=viewport, color_scheme=scheme, reduced_motion="reduce")
            page.goto(origin + path)
            page.evaluate("document.fonts.ready")
            file = f"{name}-{width}-{scheme}.png"
            page.screenshot(path=output / file, full_page=True)
            captures.append({"file": file, "route": path, "theme": scheme, "viewport": viewport})
            if name in ("portfolio", "docs") and width == 390 and scheme == "light":
                button = page.get_by_role("button", name="Theme:")
                for mode in ("light", "dark", "system"):
                    button.click()
                    header_file = f"{name}-theme-{mode}.png"
                    page.get_by_role("banner").screenshot(path=output / header_file)
                    captures.append({"file": header_file, "route": path, "mode": mode, "viewport": viewport})
            if name in ("docs", "keypad") and width == 390:
                page.get_by_role("button", name="Menu", exact=True).click()
                expect(page.get_by_role("link", name="Installation", exact=True)).to_be_visible()
                drawer_file = f"{name}-{width}-{scheme}-menu.png"
                page.screenshot(path=output / drawer_file)
                captures.append({**captures[-1], "file": drawer_file, "state": "menu open"})
            if name == "archive":
                if width == 320:
                    page.get_by_role("button", name="Menu", exact=True).click()
                page.locator(".project-selector summary").click()
                switcher = f"archive-{width}-{scheme}-switcher.png"
                page.screenshot(path=output / switcher)
                captures.append({**captures[-1], "file": switcher, "state": "switcher open"})
            page.close()
    manifest = {"revision": revision, "chromium": browser.version, "captures": captures}
    (output / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")


def check_directory(page, origin):
    projects = load_registry()
    links = page.locator(".directory-entry a, .directory-actions a, .directory-links a")
    for width in (320, 390, 1440):
        page.set_viewport_size({"width": width, "height": 844})
        for scheme in ("light", "dark"):
            page.emulate_media(color_scheme=scheme)
            page.goto(origin + "/docs/")
            page.evaluate("document.fonts.ready")
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), (width, scheme)
            expect(page.locator(".directory-entry")).to_have_count(len(projects))
            expect(page.locator(".project-selector summary")).to_be_visible()
            expect(page.get_by_role("button", name="Search documentation")).to_be_visible()
            for link in links.all():
                expect(link).to_be_visible()
                assert link.bounding_box()["height"] >= 24

    for project in projects:
        link = page.get_by_role("link", name=project["title"], exact=True)
        row = page.locator(".directory-list li").filter(has=link)
        expect(link).to_have_attribute("href", f"/docs/{project['slug']}/")
        expect(row.locator("p")).to_have_text(project["description"])
        expect(row.locator(".directory-entry span")).to_have_text(project["status"])
        if "pubPackage" in project:
            expect(row.locator(f'a[href="https://pub.dev/packages/{project["pubPackage"]}"]')).to_be_visible()

    # Tab through the directory, including the archive and portfolio links.
    page.locator(".project-selector summary").focus()
    for link in page.locator("main .sl-markdown-content a").all():
        page.keyboard.press("Tab")
        expect(link).to_be_focused()
    page.set_viewport_size({"width": 320, "height": 844})
    for href in links.evaluate_all("links => links.map(a => a.getAttribute('href')).filter(h => h.startsWith('/'))"):
        page.locator(f'main a[href="{href}"]:visible').tap()
        expect(page).to_have_url(origin + href)
        page.goto(origin + "/docs/")


def check_project_switcher(page, origin):
    for width in (390, 1440):
        page.set_viewport_size({"width": width, "height": 844})
        page.goto(origin + "/docs/")
        for label in ("Interactive Sparkline", "KinConnect", "Live Note Editor", "Secure Scramble Keypad"):
            menu = page.get_by_role("button", name="Menu", exact=True)
            if width == 390 and page.url != origin + "/docs/":
                menu.click()
            selector = page.locator(".project-selector")
            summary = selector.locator("summary")
            summary.click()
            selector.get_by_role("link", name=label, exact=True).click()
            expect(page.locator("h1")).to_have_text(label)
            page.reload()
            if width == 390:
                menu.click()
            expect(summary).to_have_text(label)
            expect(summary).to_have_accessible_name(f"Select project: {label}")
            expect(selector.locator('[aria-current="true"]')).to_have_text(label)
            if width == 390:
                page.keyboard.press("Escape")


def check_archive(page, origin):
    selector = page.locator(".project-selector")
    summary = selector.locator("summary")
    menu = page.get_by_role("button", name="Menu", exact=True)
    for width, start in ((320, "flutter_true_time/api"), (1440, "live_note_editor")):
        page.set_viewport_size({"width": width, "height": 844})
        page.goto(f"{origin}/docs/{start}/")
        if width == 320:
            menu.press("Enter")
        summary.press("Enter")
        archive = selector.get_by_role("link", name="Earlier projects")
        for _ in selector.get_by_role("link").all():
            page.keyboard.press("Tab")
        expect(archive).to_be_focused()
        page.keyboard.press("Enter")
        expect(page).to_have_url(origin + "/docs/archive/")
        expect(page.locator("h1")).to_have_text("Earlier projects")
        if width == 320:
            menu.press("Enter")
        expect(summary).to_have_accessible_name("Select project: Earlier projects")
        expect(page.locator('.sidebar-pane a[aria-current="page"]')).to_have_text("Earlier projects")
        summary.press("Space")
        expect(archive).to_have_attribute("aria-current", "true")
        selector.get_by_role("link", name="Project directory").press("Enter")
        expect(page).to_have_url(origin + "/docs/")


def check_code_frames(page, overview):
    for topic in ("quick-start/", "installation/", ""):
        page.set_viewport_size({"width": 320, "height": 844})
        page.goto(overview + topic)
        pre = page.locator("main pre")
        copy = page.get_by_role("button", name="Copy to clipboard")
        lines = pre.locator(".ec-line").all_text_contents()
        # Expressive Code renders an empty line as a newline inside its own div.
        source = "\n".join(line.removesuffix("\n") for line in lines)
        for width, theme in ((320, "light"), (390, "dark"), (1440, "light")):
            page.set_viewport_size({"width": width, "height": 844})
            page.emulate_media(color_scheme=theme)
            page.evaluate("document.fonts.ready")
            assert pre.evaluate("e => e.scrollWidth <= e.clientWidth"), (topic, width)
            button = copy.bounding_box()
            assert button["y"] + button["height"] <= pre.locator(".ec-line").first.bounding_box()["y"]
            copy.click()
            assert page.evaluate("navigator.clipboard.readText()") == source


def check_keypad(page, directory):
    overview = directory + "secure_scramble_keypad/"
    page.set_viewport_size({"width": 390, "height": 844})
    page.goto(overview)
    page.get_by_role("button", name="Copy to clipboard").press("Enter")
    page.wait_for_function("""async () => (await navigator.clipboard.readText()) ===
                            'flutter pub add secure_scramble_keypad:1.0.0'""", timeout=5000)
    page.get_by_role("button", name="Menu", exact=True).click()
    sidebar = page.locator("nav.sidebar")
    expect(sidebar.locator('a[aria-current="page"]')).to_have_text("Introduction")
    expect(sidebar.locator('a[href^="/docs/flutter_true_time/"]:not(.project-selector a)')).to_have_count(0)
    sidebar.get_by_role("link", name="API reference", exact=True).press("Enter")
    expect(page).to_have_url(overview + "api/")
    page.locator('a[rel="next"]').click()
    expect(page).to_have_url(overview + "examples/")
    page.locator('a[rel="prev"]').click()
    expect(page).to_have_url(overview + "api/")
    for topic in ("api", "configuration", "platform-support"):
        page.goto(overview + topic + "/")
        tables = page.locator("main table")
        assert tables.count() > 0
        for width in (320, 390, 768, 1440):
            page.set_viewport_size({"width": width, "height": 844})
            page.evaluate("document.fonts.ready")
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), (topic, width)
            assert tables.evaluate_all("tables => tables.every(t => t.scrollWidth <= t.clientWidth)"), (topic, width)


def check_guide_breadcrumb(page, overview):
    trail = page.get_by_role("navigation", name="Breadcrumb")
    parent = trail.get_by_role("link", name="Flutter True Time", exact=True)
    for width in (320, 390, 1440):
        page.set_viewport_size({"width": width, "height": 844})
        page.goto(overview + "architecture/")
        expect(page).to_have_title("Architecture | Flutter True Time")
        expect(page.locator("h1")).to_have_text("Architecture")
        expect(trail).to_contain_text("Core concepts")
        page.evaluate("document.fonts.ready")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), width
        expect(parent).to_be_in_viewport()
        if width < 800:
            expect(page.get_by_role("button", name="Menu", exact=True)).to_be_in_viewport()
        parent.press("Enter")
        expect(page).to_have_url(overview)
        expect(page).to_have_title("Introduction | Flutter True Time")
        expect(parent).to_have_count(0)
        expect(trail).to_contain_text("Flutter True Time")


def check_documentation(context, origin):
    page = context.new_page()
    page.set_viewport_size({"width": 1440, "height": 900})
    directory = origin + "/docs/"
    overview = directory + "flutter_true_time/"
    page.goto(directory)
    expect(page.get_by_role("heading", name="Project directory")).to_be_visible()
    package = page.get_by_role("main").get_by_role("link", name="Flutter True Time", exact=True)
    expect(package).to_have_css("text-decoration-style", "dotted")
    expect(package).to_have_css("text-decoration-line", "underline")
    page.evaluate("document.fonts.ready")
    bounds = package.bounding_box()
    package.hover()
    expect(package).to_have_css("text-decoration-style", "dotted")
    expect(package).to_have_css("text-decoration-thickness", "2px")
    assert package.bounding_box() == bounds
    page.mouse.move(0, 0)
    package.focus()
    page.keyboard.press("Tab")
    page.keyboard.press("Shift+Tab")
    expect(package).to_be_focused()
    expect(package).to_have_css("outline-style", "solid")
    expect(package).to_have_css("text-decoration-style", "dotted")
    package.press("Enter")
    expect(page).to_have_url(overview)
    expect(page.locator(".project-selector summary")).to_have_text("Flutter True Time")
    expect(page.get_by_role("heading", name="On this page")).to_be_visible()

    page.get_by_role("button", name="Search documentation").click()
    search = page.get_by_role("dialog", name="Search documentation")
    search.get_by_role("textbox").fill("monotonic")
    expect(search.locator('a[href="/docs/flutter_true_time/"]').first).to_be_visible()
    search.get_by_role("textbox").fill("retryBootEpoch")
    expect(search.locator('a[href="/docs/flutter_true_time/api/"]').first).to_be_visible()
    search.get_by_role("textbox").fill("clearIfOwnedBy")
    expect(search.locator('a[href^="/docs/secure_scramble_keypad/api/"]').first).to_be_visible()
    page.keyboard.press("Escape")
    expect(page.get_by_role("button", name="Search documentation")).to_be_focused()

    context.grant_permissions(["clipboard-read", "clipboard-write"], origin=origin)
    page.get_by_role("button", name="Copy to clipboard").click()
    command = page.evaluate("navigator.clipboard.readText()")
    page.get_by_role("link", name="Flutter and Dart requirements").click()
    expect(page).to_have_url(overview + "installation/#install-the-package")
    expect(page.locator("#install-the-package")).to_be_in_viewport()
    assert command == page.locator("main pre").inner_text().strip()
    page.go_back()
    expect(page).to_have_url(overview)
    page.locator('a[rel="next"]').click()
    expect(page).to_have_url(overview + "installation/")
    page.locator('a[rel="prev"]').click()
    expect(page).to_have_url(overview)

    page.goto(overview + "quick-start/")
    page.get_by_role("button", name="Copy to clipboard").click()
    clipboard = page.evaluate("navigator.clipboard.readText()")
    assert "Future<void> logNetworkTime() async {\n" in clipboard
    assert "\x7f" not in clipboard

    for topic in ("api", "changelog"):
        page.goto(overview + topic + "/")
        table = page.get_by_role("main").get_by_role("table")
        expect(table.get_by_role("columnheader")).to_have_count(2)
        for width in (320, 390, 560, 561, 1440):
            page.set_viewport_size({"width": width, "height": 844})
            page.evaluate("document.fonts.ready")
            assert table.evaluate("""(table, stacked) => {
              if (table.scrollWidth > table.clientWidth) return false;
              return Array.from(table.tBodies[0].rows).every(row => {
                const [first, second] = row.cells;
                const a = first.getBoundingClientRect();
                const b = second.getBoundingClientRect();
                return stacked ? b.top >= a.bottom : b.left >= a.right;
              });
            }""", width <= 560), (topic, width)

    for topic in ("api", "offline-and-errors"):
        page.goto(overview + "changelog/")
        target = f"/docs/flutter_true_time/{topic}/#retry-boot-verification"
        page.locator(f'main a[href="{target}"]').click()
        expect(page.locator("#retry-boot-verification")).to_be_in_viewport()

    check_guide_breadcrumb(page, overview)
    page.goto(overview + "#why-flutter_true_time")
    expect(page.locator("#why-flutter_true_time")).to_be_in_viewport()
    check_code_frames(page, overview)
    check_project_switcher(page, origin)
    check_archive(page, origin)
    check_keypad(page, directory)
    response = page.goto(origin + "/missing-portfolio-page-for-smoke-test/")
    assert response is not None and response.status == 404
    expect(page.get_by_role("heading", name="Page not found")).to_be_visible()
    page.close()


def check_theme(page, mode, palette):
    button = page.get_by_role("button", name="Theme:")
    names = {
        "system": "Theme: Default (follow system). Switch to Light",
        "light": "Theme: Light. Switch to Dark",
        "dark": "Theme: Dark. Switch to Default (follow system)",
    }
    expect(button).to_have_accessible_name(names[mode])
    expect(button.locator("svg:visible")).to_have_class(f"theme-{mode}")
    expect(page.locator("html")).to_have_attribute("data-theme", palette)


def check_theme_cycle(page, scheme, touch=False):
    page.emulate_media(color_scheme=scheme)
    check_theme(page, "system", scheme)
    button = page.get_by_role("button", name="Theme:")
    for mode, key in (("light", None), ("dark", "Enter"), ("system", "Space")):
        if touch:
            button.tap()
        elif key:
            button.press(key)
            expect(button).to_be_focused()
            expect(button).to_have_css("outline-style", "solid")
        else:
            button.click()
        check_theme(page, mode, scheme if mode == "system" else mode)
        saved = page.evaluate("localStorage.getItem('theme')")
        assert saved == (None if mode == "system" else mode)


def check_llms(request, origin):
    def read_index(path):
        response = request.get(origin + path, max_redirects=0)
        assert response.status == 200, (path, response.status)
        content_type = response.headers.get("content-type", "").lower().replace(" ", "")
        assert content_type in ("text/plain", "text/plain;charset=utf-8"), (path, content_type)
        text = response.body().decode("utf-8")
        assert text.startswith("# ") and "\n\n> " in text and "## Optional" in text, path
        return text

    root = read_index("/llms.txt")
    assert "## SDK documentation" in root
    for project in load_registry():
        if (project["category"] != "SDKs & Libraries" or project["status"] != "Published"
                or project["syncStrategy"] == "default-branch"):
            continue
        path = f"/docs/{project['slug']}/llms.txt"
        assert f"https://pschkllr.github.io{path})" in root, path
        guide = read_index(path)
        assert guide.startswith(f"# {project['title']}\n"), path
        assert f"/docs/{project['slug']}/installation/index.md)" in guide, path


def smoke(origin, executable, screenshots=None, revision=None):
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=executable)
        context = browser.new_context(color_scheme="light", reduced_motion="reduce")
        check_llms(context.request, origin)
        portfolio, docs = context.new_page(), context.new_page()
        external_fonts = []
        context.on(
            "request",
            lambda request: external_fonts.append(request.url)
            if request.resource_type == "font" and not request.url.startswith(origin + "/")
            else None,
        )

        for page, route in ((portfolio, "/"), (docs, "/docs/flutter_true_time/")):
            page.goto(origin + route)
            if route == "/":
                check_project_cards(page)
            expect(page.locator("html")).to_have_attribute("data-theme", "light")
            check_theme(page, "system", "light")
            check_contrast(page)
            check_layout_and_fonts(page, route)
            page.emulate_media(color_scheme="dark")
            expect(page.locator("html")).to_have_attribute("data-theme", "dark")
            check_contrast(page)

            for scheme in ("light", "dark"):
                check_theme_cycle(page, scheme)

        docs.get_by_role("button", name="Theme:").click()
        check_theme(portfolio, "light", "light")
        portfolio.reload()
        portfolio.emulate_media(color_scheme="light")
        portfolio.emulate_media(color_scheme="dark")
        check_theme(portfolio, "light", "light")
        portfolio.get_by_role("button", name="Theme:").click()
        docs.emulate_media(color_scheme="light")
        check_theme(docs, "dark", "dark")
        docs.reload()
        check_theme(docs, "dark", "dark")
        docs.get_by_role("button", name="Theme:").click()
        check_theme(docs, "system", "light")
        check_theme(portfolio, "system", "dark")

        docs.evaluate("localStorage.setItem('starlight-theme', 'light')")
        docs.reload()
        check_theme(docs, "light", "light")
        docs.get_by_role("button", name="Theme:").click()
        docs.get_by_role("button", name="Theme:").click()
        docs.reload()
        check_theme(docs, "system", "light")
        assert docs.evaluate("localStorage.getItem('starlight-theme')") is None

        phone = browser.new_page(has_touch=True, viewport={"width": 390, "height": 844})
        for route in ("/", "/docs/"):
            phone.goto(origin + route)
            for scheme in ("light", "dark"):
                check_theme_cycle(phone, scheme, touch=True)
        check_directory(phone, origin)
        phone.close()

        mobile = context.new_page()
        mobile.set_viewport_size({"width": 320, "height": 760})
        mobile.route("**/fonts/*.woff2", lambda route: route.abort())
        for route in ("/", "/docs/flutter_true_time/"):
            mobile.goto(origin + route)
            if route == "/":
                check_project_cards(mobile)
            expect(mobile.locator("h1")).to_be_visible()
            assert mobile.evaluate("""async () => {
              await document.fonts.ready;
              return document.documentElement.scrollWidth <= innerWidth;
            }"""), route
        mobile.get_by_role("button", name="Menu", exact=True).click()
        expect(mobile.get_by_role("link", name="Installation", exact=True)).to_be_visible()
        check_documentation(context, origin)
        assert not external_fonts, external_fonts
        if screenshots:
            capture_review(browser, origin, screenshots, revision)
        browser.close()


class StaticSiteHandler(http.server.SimpleHTTPRequestHandler):
    def send_error(self, code, message=None, explain=None):
        if code != 404:
            return super().send_error(code, message, explain)
        body = (Path(self.directory) / "404.html").read_bytes()
        self.send_response(404)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--chromium", required=True)
    parser.add_argument("--url", help="Smoke-test the deployed Astro site")
    parser.add_argument("--screenshots", type=Path, help="Save browser renders for visual review")
    parser.add_argument("--revision", help="Record the built revision in the screenshot manifest")
    args = parser.parse_args()
    if args.url:
        smoke(args.url.rstrip("/"), args.chromium, args.screenshots, args.revision)
    else:
        dist = Path(__file__).resolve().parents[2] / "_astro" / "dist"
        handler = functools.partial(StaticSiteHandler, directory=dist)
        with http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
            threading.Thread(target=server.serve_forever, daemon=True).start()
            smoke(f"http://127.0.0.1:{server.server_port}", args.chromium, args.screenshots, args.revision)
    print("Portfolio and docs routes, llms.txt indexes, search, clipboard, custom 404, fonts, contrast, focus and themes passed.")
