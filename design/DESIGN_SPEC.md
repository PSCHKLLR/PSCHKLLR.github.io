# Portfolio and documentation design specification

**Status — Proposed for owner approval.** The owner-supplied desktop images and written requirements establish the direction described here. Fine-grained preview values and the unresolved decisions below remain subject to review. See the [reference inventory](references/README.md).

## Visual direction

Use a restrained, editorial developer portfolio with left-aligned content, compact navigation, clear heading sizes, generous space between sections, and thin dividers. Use neutral light and dark surfaces and reserve blue for links, focus, and meaningful interaction. Self-host Geist Sans for headings, body, labels, and navigation. Reserve Geist Mono for code and technical values such as package counts. Use the [token register](DESIGN_TOKENS.md) for exact implemented values.

Keep surfaces flat with modest radii and minimal iconography. Exclude gradient backgrounds, glassmorphism, neon effects, circuit illustrations, oversized type, excessive rounding, gratuitous badges and icons, generic landing-page ornament, and unnecessary animation.

## Portfolio homepage

Serve an independent portfolio at `/`. Use a compact header with the wordmark on the left and Work, About, Docs, and the theme control on the right. Work and About lead to page sections. Docs opens the project directory. Preserve useful existing fragments such as `#projects`, `#about`, `#skills`, and `#contact`.

Start with a left-aligned hero containing the role and location, name, a short statement of work, supporting copy, an action leading to selected work, and professional links. Follow it with selected work. Place the published package in a full-width featured card and follow it with a two-column grid of selected project cards. Give each card a title, concise description, explicit status, and a meaningful project link. Use verified public links and claims.

Follow the work with an engineering experience and about section, technology labels, contact links, and a small copyright footer. Use section rules and consistent vertical rhythm. Keep detailed technical content in docs.

## Documentation

Serve a separate project directory and documentation layout under `/docs/`. Use a global header with the portfolio wordmark, docs link, search, GitHub link, and theme control. Provide a project selector and scoped navigation at left, the documentation article in the middle, and a right-hand table of contents on wide desktop. Give the central column breadcrumbs, title, supporting context where relevant, readable headings, and previous and next links where there are adjacent pages. Keep navigation groups limited to available content.

Preserve Starlight’s Pagefind search and syntax highlighting. Use short, accessible labels for code language or context, especially Terminal for shell instructions. Keep copy controls accessible by keyboard and expose copy feedback. On narrow screens, move the project selector and scoped navigation into the docs menu. Keep article headings navigable with the compact mobile TOC.

## Project statistics

Use the existing automated pub.dev refresh and its saved snapshot. Show compact points and rolling 30-day downloads inside the featured published-project card. Put the fuller set on the project overview with points and the total available, downloads and their window, supported platforms, snapshot date, and source links. Preserve comparable metrics and values when the data source is migrated. Cards for projects without verified metrics use their actual project status. Demo numbers have no place in either view.

## Responsive layout and hierarchy

- At the reference-width desktop viewport, keep the homepage header compact and the featured card separate from the two-column grid. Docs should show its left rail and article. Add the right rail at the wide breakpoint.
- On mobile, stack work cards, keep the hero left-aligned, allow navigation and technology labels to wrap, and keep the main article in one readable column. Long code may scroll inside its code block.
- Use the page title as the strongest heading, then section headings and card or topic headings. Keep labels and supporting copy quieter, with text colors chosen for their actual surfaces.
- Use consistent padding within like components, small gaps within groups, and larger gaps between sections. Follow the breakpoints, content widths, and spacing values in the [token register](DESIGN_TOKENS.md).

## Pending owner approval

| Decision | Proposed review basis |
| --- | --- |
| Final homepage and docs proportions | Compare the current 904px-width browser renders with the supplied desktop images, then approve the hierarchy, spacing, and page proportions. |
| Mobile layout | Approve the single-column project grid, compact header, docs drawer, and mobile TOC once a mobile reference or the actual renders are accepted. |
| Wide desktop docs | Approve the right TOC width and its relationship to the left rail and article. The supplied docs image shows the reference-width layout. |
| Statistics layout | Approve the proposed compact row and detailed grid. The requirements specify placement and provenance while a dedicated image is pending. |
| Dark rendering and control details | Approve the exact appearance of both dark layouts and the responsive placement and styling of theme and search controls. The requested palette and behavior are already specified. |

Use the [acceptance criteria](ACCEPTANCE_CRITERIA.md) to record evidence. Continue the redesign only after the repository owner approves this specification.
