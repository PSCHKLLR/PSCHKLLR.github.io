# Design acceptance criteria

Apply these criteria to the candidate commit. Verify the production checks separately when preparing a release.

## Layout and responsive behavior

| Browser viewport | What must be observable |
| --- | --- |
| 904 CSS px wide | Compare both pages with the supplied desktop references. Portfolio shows compact navigation, left-aligned hero, stacked full-width published cards, two equal columns for remaining projects, and the expected section order. Docs shows the compact global header, selector, scoped left rail, and central article. |
| 1440 CSS px wide | Portfolio stays within its `65rem` container. A docs article with headings shows its left rail, article constrained to the `47rem` content maximum, and a visible right TOC. Activating a TOC link lands on the matching heading without hiding it under the header. |
| 390 and 320 CSS px wide | Portfolio cards form one column. Headers and labels remain readable, the docs menu exposes the selector and topic links, and the mobile TOC is usable. The document width is at most the viewport width. Any horizontal scrolling from long code remains inside the code block. |
| 560/561, 799/800, and 1151/1152 CSS px | Spot-check the boundaries for card reflow, docs navigation mode, and right TOC respectively at a 16px browser default. Controls and content must remain reachable on both sides. |

## Typography, interaction, and themes

- Check the actual computed body and heading font stacks in a browser. Geist Sans is first for prose and UI, while code and metric values use Geist Mono. The two faces load from the site origin. Block font requests at 320 CSS px and confirm the fallback text and controls remain readable and fit.
- Verify WCAG AA contrast on the actual background for both themes. Normal text is at least `4.5:1`, large text at least `3:1`, and required control boundaries and state indicators at least `3:1`. Use automatic checks plus manual inspection of states and token pairs the scan cannot evaluate. Check keyboard outlines are visible, including on accent or tinted surfaces.
- Navigate both routes with Tab, Shift+Tab, Enter, Space, and Escape where applicable. Confirm the skip link reaches main content, controls have accessible names, and sidebar, project selector, pagination, and TOC links use meaningful targets. Search opens from its button and supported shortcut, finds indexed docs, and returns focus when dismissed. Code copy writes the expected text and announces the result.
- Confirm Default follows a simulated OS change. Cycle through Default → Light → Dark → Default by click, touch, Enter and Space. Choose a manual theme, navigate across routes, reload, and confirm the manual choice persists. Return to Default and confirm tracking resumes. Verify both routes display the chosen palette by the first contentful paint. With reduced motion enabled, confirm the shared CSS suppresses animations and transitions.
- For each published card, verify its pub.dev, Documentation and GitHub links. Open its overview on the same build. Confirm the points, downloads and snapshot date agree for that package, and the overview includes platform count, snapshot date, and sources. Verify that cards without sourced statistics show a project status. Validate a scheduled refresh or dry run through the existing workflow when that workflow is affected.
- Confirm the portfolio keeps the required independent navigation and the docs keeps its own project scope. Follow the homepage project links, breadcrumbs, selector links, previous and next links, TOC links, and return-to-portfolio links. Each destination should load successfully and have the expected heading.

## Screenshot record and sign-off

1. Capture **actual browser screenshots** of `/` and a project overview such as `/docs/flutter_true_time/`. Capture both routes in light and dark at 904px and 390px, and capture the docs at 1440px with the right TOC visible. Capture the mobile navigation open and its closed article state. Include the entire page for layout comparison and use focused screenshots where a component needs closer review.
2. Record viewport width and height in CSS pixels, theme, route, browser, and commit. Capture after fonts are ready. Compare the desktop images with the corresponding supplied images and document differences, including new metrics and intentionally responsive layout changes.
3. Where a supplied mobile or statistics reference is unavailable, label the render as a proposal and get explicit owner acceptance. Keep candidate screenshots with the PR. Only store approved reference images in [the reference inventory](references/README.md).
4. Run the project checks before presenting the evidence. Record separately which functional checks passed and which design decisions await approval.
5. Obtain and record the owner’s explicit approval of this specification before resuming #48 or #49. Record visual approval of the rendered result before closing them. Major visual changes require a fresh review.

From the repository root, run the existing build checks and then the browser smoke test with the local Python requirements installed:

```sh
npm --prefix _astro ci
npm --prefix _astro run check
npm --prefix _astro run build
npm --prefix _astro test
python3 .github/portfolio/theme_smoke.py --chromium /path/to/chromium
```

Pull request CI saves the captures and manifest in its `portfolio-design-review` artifact. For a local capture, add `--screenshots /path/to/review-folder --revision "$(git rev-parse HEAD)"` to the browser smoke command.
