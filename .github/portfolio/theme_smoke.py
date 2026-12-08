"""Check the built Astro portfolio and docs theme in Chromium."""

import argparse
import functools
import http.server
import json
from pathlib import Path
import threading

from playwright.sync_api import expect, sync_playwright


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


def capture_review(browser, origin, output, revision):
    output.mkdir(parents=True, exist_ok=True)
    captures = []
    for width, height, scheme, routes in (
        (904, 900, "light", ("portfolio", "docs")),
        (904, 900, "dark", ("portfolio", "docs")),
        (390, 844, "light", ("portfolio", "docs")),
        (390, 844, "dark", ("portfolio", "docs")),
        (1440, 1000, "light", ("docs",)),
    ):
        for name in routes:
            path = "/" if name == "portfolio" else "/docs/flutter_true_time/"
            viewport = {"width": width, "height": height}
            page = browser.new_page(viewport=viewport, color_scheme=scheme, reduced_motion="reduce")
            page.goto(origin + path)
            page.evaluate("document.fonts.ready")
            file = f"{name}-{width}-{scheme}.png"
            page.screenshot(path=output / file, full_page=True)
            captures.append({"file": file, "route": path, "theme": scheme, "viewport": viewport})
            if name == "docs" and width == 390:
                page.get_by_role("button", name="Menu", exact=True).click()
                expect(page.get_by_role("link", name="Installation", exact=True)).to_be_visible()
                drawer_file = f"docs-{width}-{scheme}-menu.png"
                page.screenshot(path=output / drawer_file)
                captures.append({**captures[-1], "file": drawer_file, "state": "menu open"})
            page.close()
    manifest = {"revision": revision, "chromium": browser.version, "captures": captures}
    (output / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")


def smoke(origin, executable, screenshots=None, revision=None):
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=executable)
        context = browser.new_context(color_scheme="light", reduced_motion="reduce")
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
            expect(page.locator("html")).to_have_attribute("data-theme", "light")
            expect(page.get_by_role("combobox", name="Theme")).to_have_value("system")
            check_contrast(page)
            check_layout_and_fonts(page, route)
            page.emulate_media(color_scheme="dark")
            expect(page.locator("html")).to_have_attribute("data-theme", "dark")
            check_contrast(page)

        docs.get_by_role("combobox", name="Theme").select_option("light")
        expect(portfolio.locator("html")).to_have_attribute("data-theme", "light")
        expect(portfolio.get_by_role("combobox", name="Theme")).to_have_value("light")
        portfolio.reload()
        expect(portfolio.locator("html")).to_have_attribute("data-theme", "light")
        portfolio.emulate_media(color_scheme="light")
        portfolio.emulate_media(color_scheme="dark")
        expect(portfolio.locator("html")).to_have_attribute("data-theme", "light")
        portfolio.get_by_role("combobox", name="Theme").select_option("system")
        expect(docs.locator("html")).to_have_attribute("data-theme", "dark")
        expect(docs.get_by_role("combobox", name="Theme")).to_have_value("system")

        docs.evaluate("localStorage.setItem('starlight-theme', 'light')")
        docs.reload()
        expect(docs.get_by_role("combobox", name="Theme")).to_have_value("light")
        docs.get_by_role("combobox", name="Theme").select_option("system")
        docs.reload()
        expect(docs.get_by_role("combobox", name="Theme")).to_have_value("system")

        mobile = context.new_page()
        mobile.set_viewport_size({"width": 320, "height": 760})
        mobile.route("**/fonts/*.woff2", lambda route: route.abort())
        for route in ("/", "/docs/flutter_true_time/"):
            mobile.goto(origin + route)
            expect(mobile.locator("h1")).to_be_visible()
            assert mobile.evaluate("""async () => {
              await document.fonts.ready;
              return document.documentElement.scrollWidth <= innerWidth;
            }"""), route
        mobile.get_by_role("button", name="Menu", exact=True).click()
        expect(mobile.get_by_role("link", name="Installation", exact=True)).to_be_visible()
        assert not external_fonts, external_fonts
        if screenshots:
            capture_review(browser, origin, screenshots, revision)
        browser.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--chromium", required=True)
    parser.add_argument("--screenshots", type=Path, help="Save browser renders for visual review")
    parser.add_argument("--revision", help="Record the built revision in the screenshot manifest")
    args = parser.parse_args()
    dist = Path(__file__).resolve().parents[2] / "_astro" / "dist"
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=dist)
    with http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        smoke(f"http://127.0.0.1:{server.server_port}", args.chromium, args.screenshots, args.revision)
    print("Shared fonts, contrast, focus, mobile fallback, and theme synchronization passed.")
