"""Exercise the portfolio in Chromium, locally or at its deployed URL."""

import argparse
import functools
import http.server
import threading
from pathlib import Path

from playwright.sync_api import expect, sync_playwright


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
                page.get_by_role("switch", name="Dark mode"),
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


def check_section_navigation(browser, url):
    for width, scale in ((320, 1), (640, 2), (1280, 1)):
        page = browser.new_page(viewport={"width": width, "height": 760}, device_scale_factor=scale)
        page.goto(url, wait_until="domcontentloaded")
        page.evaluate("document.fonts.ready")
        header = page.get_by_role("banner")
        navigation = header.get_by_role("navigation")
        sections = ("Projects", "About", "Skills", "Contact")
        links = [navigation.get_by_role("link", name=section, exact=True) for section in sections]
        switch = header.get_by_role("switch", name="Dark mode")

        assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth"), (
            f"Navigation must fit at {width} CSS px"
        )
        for control in (switch, *links):
            box = control.bounding_box()
            assert box, f"{control.inner_text()} must be visible"
            assert min(box["width"], box["height"]) >= 44, f"{control.inner_text()} touch target is too small"
        switch_box = switch.bounding_box()
        first_link = links[0].bounding_box()
        overlap = min(switch_box["y"] + switch_box["height"], first_link["y"] + first_link["height"])
        overlap -= max(switch_box["y"], first_link["y"])
        if overlap > min(switch_box["height"], first_link["height"]) / 2:
            assert switch_box["x"] < first_link["x"], "The switch should precede links in the same row"
        else:
            assert switch_box["y"] < first_link["y"], (
                f"The switch should sit above the links at {width} CSS px: {switch_box}, {first_link}"
            )
        for control in (page.get_by_role("link", name="Skip to content"),
                        header.get_by_role("link", name="Ridwan"), switch, *links):
            page.keyboard.press("Tab")
            expect(control, f"Unexpected tab order at {width} CSS px").to_be_focused()

        sticky = header.evaluate("(el) => getComputedStyle(el).position === 'sticky'")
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
        page.close()
        print(f"Section navigation passed at {width} CSS px (device scale {scale})")


def smoke(url, executable, expected_html=None):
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

        switch = page.get_by_role("switch", name="Dark mode")
        expect(switch).not_to_be_checked()
        switch.click()
        expect(switch).to_be_checked()
        expect(page.locator("html")).to_have_attribute("data-theme", "dark")
        page.reload(wait_until="domcontentloaded")
        expect(switch).to_be_checked()
        expect(page.locator("html")).to_have_attribute("data-theme", "dark")
        page.close()
        check_focus_indicators(browser, homepage)
        check_section_navigation(browser, homepage)
        browser.close()
    print(f"Mobile layout, keyboard navigation, and theme persistence passed at {url}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", help="The deployed homepage URL")
    parser.add_argument("--expected-html", type=Path, help="Require the response to match this file")
    parser.add_argument("--chromium", help="Use an installed Chromium binary")
    args = parser.parse_args()
    if args.url:
        smoke(args.url, args.chromium, args.expected_html)
    else:
        root = Path(__file__).resolve().parents[2]
        handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=root)
        with http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
            threading.Thread(target=server.serve_forever, daemon=True).start()
            smoke(f"http://127.0.0.1:{server.server_port}/", args.chromium)
