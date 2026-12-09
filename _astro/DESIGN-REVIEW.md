# Portfolio and documentation design review

The owner-supplied homepage and documentation images are the design references. The screenshots show browser content with a dark outer frame. The preview renders the site content to the viewport edge.

| Area | Findings from #48 and #49 | Proposed change |
| --- | --- | --- |
| Homepage | The Astro route reused the full legacy document. CSS changed its colours and hid its circuit illustration, but the old hero, project groups, tall statistics panel, and section structure remained. | Render a standalone Astro layout with the compact wordmark and nav, left-aligned hero, featured card, two-column selected projects, and ruled experience, skills, and contact sections. |
| Documentation | Starlight’s default header, sidebars, and placeholder directory were enough to exercise routing and Pagefind. They lacked the reference’s compact header, project switcher, and introduction structure. | Reuse Starlight for navigation, responsive TOC, search, code highlighting, and copy. Add separate compact chrome, project-scoped links, introductory context, and inline previous/next links. |
| Design tokens | The prior theme used darker blue and heavier dividers as the base palette, and the same larger title scale for both routes. | Use the supplied palette for base tokens. Use stronger text and link tokens where their backgrounds require it. Keep Geist Sans for UI and editorial content and Geist Mono for technical values and code. |
| Statistics | The scheduled refresh updates the production HTML; the previous preview showed its large evidence panel verbatim. | Read the same saved snapshot at build time. Show points and rolling downloads in the featured card, then include platform count, snapshot date, and source links on the published package overview. |

## Visual review

- Compare the portfolio and the published package overview at reference-width desktop and at a narrow mobile viewport. Use a wide desktop viewport for the right-side table of contents. The desktop reference’s content-focused view has two columns at its supplied width.
- Check the scoped navigation, search, code copy, and both theme layouts. Confirm project descriptions against public evidence and keep private or unapproved source links out of the preview.
- The owner approved the desktop and mobile renders for #48 and #49. See the [visual acceptance record](../design/DESIGN_SPEC.md#visual-acceptance). The separate content, statistics migration, and production cutover remain tracked under #52–#57.

The featured card has a compact metrics row and the overview has a statistics section, as requested alongside the screenshots. The homepage experience section includes the existing about information and links to the archive. The navigation only shows documented topics in this preview.
