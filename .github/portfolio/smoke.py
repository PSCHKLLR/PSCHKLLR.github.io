"""Exercise the portfolio in Chromium, locally or at its deployed URL."""

import argparse
import functools
import http.server
import json
import sys
import threading
from pathlib import Path

from playwright.sync_api import Error, expect, sync_playwright


def check_focus_indicators(browser, url):
    for theme in ("light", "dark"):
        for forced_colors in ("none", "active"):
            page = browser.new_page(color_scheme=theme, forced_colors=forced_colors)
            page.goto(url, wait_until="domcontentloaded")
            expect(page.locator("html")).to_have_attribute("data-theme", theme)
            assert page.evaluate("(mode) => matchMedia(`(forced-colors: ${mode})`).matches", forced_colors)
            page.keyboard.press("Tab")
            controls = (
                page.get_by_role("link", name="Skip to content"),
                page.get_by_role("navigation").get_by_role("link", name="Projects", exact=True),
                page.get_by_role("button", name="Theme:"),
            )
            for control in controls:
                control.focus()
                expect(control).to_be_focused()
                expect(control).to_be_in_viewport()
                contrast = control.evaluate("""(element) => {
                    const outline = getComputedStyle(element);
                    if (!element.matches(':focus-visible') || outline.outlineStyle === 'none' ||
                        parseFloat(outline.outlineWidth) === 0) return 0;

                    const canvas = document.createElement('canvas');
                    canvas.width = canvas.height = 1;
                    const context = canvas.getContext('2d', {willReadFrequently: true});
                    function paint(color) {
                        context.fillStyle = color;
                        context.fillRect(0, 0, 1, 1);
                    }
                    function luminance() {
                        const rgb = context.getImageData(0, 0, 1, 1).data;
                        return [0.2126, 0.7152, 0.0722].reduce((sum, weight, i) => {
                            const channel = rgb[i] / 255;
                            const linear = channel <= 0.04045 ? channel / 12.92 :
                                ((channel + 0.055) / 1.055) ** 2.4;
                            return sum + weight * linear;
                        }, 0);
                    }

                    // Paint the surrounding surface before the ring, including transparent layers.
                    const surfaces = [];
                    for (let node = element.parentElement; node; node = node.parentElement) {
                        surfaces.push(getComputedStyle(node).backgroundColor);
                    }
                    surfaces.reverse().forEach(paint);
                    const background = luminance();
                    paint(outline.outlineColor);
                    const foreground = luminance();
                    return (Math.max(foreground, background) + 0.05) /
                        (Math.min(foreground, background) + 0.05);
                }""")
                label = control.inner_text()
                assert contrast >= 3, f"{label} focus contrast is {contrast:.2f}:1 ({theme}, forced colors {forced_colors})"
                print(f"{label} focus contrast: {contrast:.2f}:1 ({theme}, forced colors {forced_colors})")
            page.close()


def read_navigation_layout(header):
    return header.evaluate("""async (header) => {
        await document.fonts.ready;
        const rect = (element) => {
            const { x, y, width, height } = element.getBoundingClientRect();
            return { x, y, width, height };
        };
        return {
            viewport: { width: innerWidth, height: innerHeight, scale: devicePixelRatio },
            scrollWidth: document.documentElement.scrollWidth,
            sticky: getComputedStyle(header).position === 'sticky',
            fonts: {
                status: document.fonts.status,
                faces: Array.from(document.fonts, ({ family, status }) => ({ family, status })),
            },
            header: rect(header),
            switch: rect(header.querySelector('[data-theme-toggle]')),
            links: Array.from(header.querySelectorAll('nav a'), rect),
        };
    }""")


def check_navigation_page(page, url, layout, expected_row):
    header = page.get_by_role("banner")
    navigation = header.get_by_role("navigation")
    sections = ("Projects", "About", "Skills", "Contact")
    links = [navigation.get_by_role("link", name=section, exact=True) for section in sections]
    switch = header.get_by_role("button", name="Theme:")

    width = layout["viewport"]["width"]
    assert layout["scrollWidth"] <= width, f"Navigation must fit at {width} CSS px"
    switch_box = layout["switch"]
    first_link = layout["links"][0]
    for label, box in zip(("Theme", *sections), (switch_box, *layout["links"]), strict=True):
        assert min(box["width"], box["height"]) >= 44, f"{label} touch target is too small"

    switch_bottom = switch_box["y"] + switch_box["height"]
    if expected_row == "stacked":
        assert switch_bottom <= first_link["y"] + 1, "The switch should sit above the links"
    else:
        overlap = min(switch_bottom, first_link["y"] + first_link["height"])
        overlap -= max(switch_box["y"], first_link["y"])
        assert overlap > min(switch_box["height"], first_link["height"]) / 2, (
            "The switch and first link should share a row"
        )
        assert switch_box["x"] + switch_box["width"] <= first_link["x"] + 1, (
            "The switch should precede links in the same row"
        )

    for control in (page.get_by_role("link", name="Skip to content"),
                    header.get_by_role("link", name="Ridwan"), switch, *links):
        page.keyboard.press("Tab")
        expect(control, f"Unexpected tab order at {width} CSS px").to_be_focused()

    sticky = layout["sticky"]
    for name, link in zip(sections, links):
        destination = f"{url}#{name.lower()}"
        heading = page.get_by_role("heading", name=name, exact=True)
        link.click()
        expect(page).to_have_url(destination)
        expect(heading).to_be_in_viewport()
        if sticky:
            assert heading.bounding_box()["y"] >= header.bounding_box()["height"]

    page.goto("about:blank")
    page.goto(f"{url}#projects", wait_until="domcontentloaded")
    projects = page.get_by_role("heading", name="Projects", exact=True)
    expect(projects).to_be_in_viewport()
    if sticky:
        assert projects.bounding_box()["y"] >= header.bounding_box()["height"]
        page.goto(url, wait_until="domcontentloaded")
        links[-1].focus()
        action = page.get_by_role("link", name="Explore projects")
        action.evaluate("(el) => scrollBy(0, el.getBoundingClientRect().top - 3)")
        assert action.bounding_box()["y"] < header.bounding_box()["height"]
        page.keyboard.press("Tab")
        expect(action).to_be_focused()
        assert action.bounding_box()["y"] >= header.bounding_box()["height"]


def check_section_navigation(browser, url, artifacts):
    cases = (
        (320, 1, "stacked", False),
        (600, 2, "stacked", False),
        (640, 2, "same row", False),
        (640, 2, "same row", True),
        (1280, 1, "same row", False),
    )
    for width, scale, row, fallback in cases:
        page = browser.new_page(viewport={"width": width, "height": 760}, device_scale_factor=scale)
        font_mode = "fallback" if fallback else "normal"
        blocked_fonts = []

        def route_fallback_request(route):
            if route.request.resource_type == "font":
                blocked_fonts.append(route.request.url)
                route.abort()
            else:
                route.continue_()

        if fallback:
            # Match resource type so locally hosted fonts are also covered if the URL changes.
            page.route("**/*", route_fallback_request)

        layout = None
        try:
            page.goto(url, wait_until="domcontentloaded")
            header = page.get_by_role("banner")
            expect(header.get_by_role("button", name="Theme:")).to_be_visible()
            layout = read_navigation_layout(header)
            if fallback:
                assert all(face["status"] != "loaded" for face in layout["fonts"]["faces"]), (
                    "The fallback case should run without downloaded fonts"
                )
            check_navigation_page(page, url, layout, row)
        except (AssertionError, Error):
            print(json.dumps({
                "viewport": page.viewport_size,
                "device_scale": scale,
                "browser_version": browser.version,
                "font_mode": font_mode,
                "blocked_fonts": blocked_fonts,
                "initial_layout": layout,
            }, indent=2), file=sys.stderr, flush=True)
            screenshot = artifacts / f"navigation-{width}px-{scale}x-{font_mode}.png"
            try:
                artifacts.mkdir(parents=True, exist_ok=True)
                page.screenshot(path=screenshot, timeout=5000)
                print(f"Captured navigation failure at {screenshot}", file=sys.stderr)
            except (Error, OSError) as error:
                print(f"Could not capture navigation failure: {error}", file=sys.stderr)
            raise
        finally:
            page.close()
        print(f"Section navigation passed at {width} CSS px (device scale {scale}, {row}, {font_mode} fonts)")
        if width == 640:
            print(f"  Font faces: {layout['fonts']['faces']}; font requests blocked: {len(blocked_fonts)}")


def check_return_to_section_menu(browser, url):
    for width in (320, 390, 640):
        for javascript in (True, False):
            page = browser.new_page(
                viewport={"width": width, "height": 844},
                java_script_enabled=javascript,
            )
            page.goto(url, wait_until="domcontentloaded")
            menu = page.get_by_role("navigation", name="Main")
            return_links = page.get_by_role("link", name="Back to section menu")
            expect(return_links).to_have_count(2)
            for link in return_links.all():
                link.scroll_into_view_if_needed()
                expect(link).to_be_in_viewport()
                link.focus()
                page.keyboard.press("Enter")
                expect(menu).to_be_focused()
                expect(menu).to_be_in_viewport()
                page.keyboard.press("Tab")
                expect(menu.get_by_role("link", name="Projects")).to_be_focused()
            page.close()


def check_current_section(browser, url):
    page = browser.new_page(viewport={"width": 1440, "height": 900}, color_scheme="light")
    menu = page.get_by_role("navigation", name="Main")
    current = menu.locator('[aria-current="location"]')

    page.goto(url + "#projects", wait_until="domcontentloaded")
    expect(current).to_have_text("Projects")
    menu.get_by_role("link", name="Skills").click()
    expect(current).to_have_text("Skills")
    menu.get_by_role("link", name="Contact").click()
    expect(current).to_have_text("Contact")
    page.go_back()
    expect(current).to_have_text("Skills")
    page.go_forward()
    expect(current).to_have_text("Contact")

    page.mouse.move(1, 200)
    for theme, forced in (("light", "none"), ("dark", "none"), ("dark", "active")):
        page.emulate_media(color_scheme=theme, forced_colors=forced)
        expect(page.locator("html")).to_have_attribute("data-theme", theme)
        expect(current).to_have_css("text-decoration-line", "underline")

    page.evaluate("window.scrollTo(0, 0)")
    expect(current).to_have_count(0)
    page.locator("#about").evaluate("(section) => section.scrollIntoView()")
    expect(current).to_have_text("About")
    expect(page).to_have_url(url + "#contact")
    expect(page.get_by_role("link", name="Back to section menu")).to_have_count(0)

    page.set_viewport_size({"width": 1440, "height": 1200})
    page.goto("about:blank")
    page.goto(url + "#skills", wait_until="domcontentloaded")
    page.wait_for_function(
        "document.documentElement.scrollHeight - window.scrollY - window.innerHeight <= 2"
    )
    expect(current).to_have_text("Skills")
    menu.get_by_role("link", name="Contact").click()
    expect(current).to_have_text("Contact")
    page.go_back()
    expect(current).to_have_text("Skills")
    page.evaluate("window.scrollTo(0, 0)")
    expect(current).to_have_count(0)
    page.evaluate("window.scrollTo(0, document.documentElement.scrollHeight)")
    expect(current).to_have_text("Contact")
    expect(page).to_have_url(url + "#skills")
    menu.get_by_role("link", name="Skills").click()
    expect(current).to_have_text("Skills")
    page.close()


def smoke(url, executable, artifacts, expected_html=None):
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=executable)
        page = browser.new_page(
            viewport={"width": 320, "height": 720},
            color_scheme="light",
            reduced_motion="reduce",
            is_mobile=True,
            has_touch=True,
        )
        response = page.goto(url, wait_until="domcontentloaded")
        assert response and response.ok, f"Homepage failed to load: {url}"
        if expected_html is not None:
            assert response.body() == expected_html.read_bytes(), "Homepage does not match the deployed revision"
        homepage = page.url
        expect(page.get_by_role("heading", level=1)).to_be_visible()
        assert page.evaluate(
            "document.documentElement.clientWidth === window.innerWidth && "
            "document.documentElement.scrollWidth <= window.innerWidth && window.innerWidth === 320"
        ), "Homepage overflows at a 320 px mobile viewport"

        page.keyboard.press("Tab")
        expect(page.get_by_role("link", name="Skip to content")).to_be_focused()
        page.keyboard.press("Enter")
        expect(page.get_by_role("main")).to_be_focused()
        page.keyboard.press("Tab")
        expect(page.get_by_role("link", name="Explore projects")).to_be_focused()
        page.keyboard.press("Enter")
        expect(page).to_have_url(homepage + "#projects")
        expect(page.get_by_role("heading", name="Projects", exact=True)).to_be_in_viewport()

        switch = page.get_by_role("button", name="Theme:")
        expect(switch).to_have_attribute("data-mode", "system")
        switch.click()
        expect(switch).to_have_attribute("data-mode", "light")
        switch.click()
        expect(switch).to_have_attribute("data-mode", "dark")
        expect(page.locator("html")).to_have_attribute("data-theme", "dark")
        page.reload(wait_until="domcontentloaded")
        expect(switch).to_have_attribute("data-mode", "dark")
        expect(page.locator("html")).to_have_attribute("data-theme", "dark")
        page.close()
        check_focus_indicators(browser, homepage)
        check_section_navigation(browser, homepage, artifacts)
        check_return_to_section_menu(browser, homepage)
        check_current_section(browser, homepage)
        browser.close()
    print(f"Mobile layout, keyboard navigation, and theme persistence passed at {url}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", help="The deployed homepage URL")
    parser.add_argument("--expected-html", type=Path, help="Require the response to match this file")
    parser.add_argument("--chromium", help="Use an installed Chromium binary")
    parser.add_argument("--artifacts", type=Path, default=Path("smoke-artifacts"),
                        help="Directory for navigation failure screenshots")
    args = parser.parse_args()
    if args.url:
        smoke(args.url, args.chromium, args.artifacts, args.expected_html)
    else:
        root = Path(__file__).resolve().parents[2]
        handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=root)
        with http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
            threading.Thread(target=server.serve_forever, daemon=True).start()
            smoke(f"http://127.0.0.1:{server.server_port}/", args.chromium, args.artifacts)
