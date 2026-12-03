"""Exercise the portfolio in Chromium, locally or at its deployed URL."""

import argparse
import functools
import http.server
import threading
from pathlib import Path

from playwright.sync_api import expect, sync_playwright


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
