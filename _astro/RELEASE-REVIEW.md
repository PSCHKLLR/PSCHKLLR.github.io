# Astro release review

The release uses the portfolio and documentation layouts approved in [PR #60](https://github.com/PSCHKLLR/PSCHKLLR.github.io/pull/60). The candidate keeps the same homepage dimensions and layout at the review sizes. At 904px, 46 of 1,507,872 pixels differed from the approved homepage capture, all around the existing icons. The docs add release topics to the approved sidebar and retain its grouping and behavior. [Visual acceptance record](../design/DESIGN_SPEC.md#visual-acceptance)

## Sources and scope

- The public `flutter_true_time` 3.0.0 archive matched the checksum published by pub.dev. The Flutter SDK floors, platform declarations, examples, and API signatures were checked against that archive and release tag. The quick start uses the released facade and the same initialization and readiness sequence as the release example. Flutter execution is outside the site's browser checks. [Published package](https://pub.dev/packages/flutter_true_time/versions/3.0.0)
- Secure Scramble Keypad documents the public package manifest, Dart entry point, platform code, and tests. Live Note Editor, Interactive Sparkline, and KinConnect use the existing public portfolio evidence. They remain in development. The Live Note Editor card covers the portfolio entry in #46 and links to the public portfolio overview. The private source is excluded. [Issue #46](https://github.com/PSCHKLLR/PSCHKLLR.github.io/issues/46)
- The archive preserves the five earlier public project descriptions and the SmartLab case study. EV charging implementation details are deferred until public material is approved. [Issue #54](https://github.com/PSCHKLLR/PSCHKLLR.github.io/issues/54)
- The stats refresh keeps the existing schedule and publishing credentials. Local tests applied a real pub.dev dry-run snapshot to a temporary file, exercised malformed and missing data, and simulated concurrent publication using two clones. An older snapshot did not overwrite the newer published one.

## Browser and release checks

The local run on 9 December 2026 used Chromium 156. It checked light and dark at 320, 390, 768, and 1440 CSS pixels across the portfolio, docs directory, package overview, quick start, and archive. All 40 axe and reflow checks passed after code blocks became keyboard-focusable. The run also checked forced-color focus, local assets and anchors, package source links, canonical URLs, titles, descriptions, the sitemap, robots, and the social image served at its existing URL. CI captures both themes on mobile and desktop.

The rollback homepage, anchors, themes, and custom 404 use the retained branch-published files. That copy was tested with the legacy browser smoke suite. See the [rollback steps](../README.md#deploy-and-roll-back).

## Performance baseline

Median of five cold Chromium loads per entry. The legacy and Astro builds ran on loopback static servers on the same machine with no CPU or network throttling. Payload is the sum of encoded response body bytes, including the main document and loaded assets. It is measured over uncompressed loopback HTTP. These results describe the build comparison rather than live network timing.

| Page and CSS width | FCP | LCP | Requests | Payload |
| --- | ---: | ---: | ---: | ---: |
| Legacy home, 390px | 180 ms | 180 ms | 5 | 54,654 B |
| Astro home, 390px | 148 ms | 148 ms | 6 | 98,726 B |
| Astro package docs, 390px | 144 ms | 152 ms | 15 | 303,211 B |
| Legacy home, 1440px | 136 ms | 136 ms | 5 | 54,654 B |
| Astro home, 1440px | 108 ms | 108 ms | 6 | 98,726 B |
| Astro package docs, 1440px | 196 ms | 196 ms | 16 | 372,699 B |

The first Astro audit measured 234,043 B on the homepage. Removing the inherited Starlight asset bundle from the portfolio route and adding Latin subsets of the existing Geist fonts brought it to 98,726 B. Full font files remain available for other glyphs. The docs load the Starlight assets for search and navigation.
