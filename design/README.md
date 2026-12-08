# Portfolio design system

**Status — Proposed for owner review.** The portfolio and documentation share a visual language and serve different tasks. This directory records the intended experience, current implementation values, and evidence needed for visual approval.

| Document | Purpose |
| --- | --- |
| [Design specification](DESIGN_SPEC.md) | Owner-supplied direction, the two layouts, and decisions awaiting approval |
| [Design tokens](DESIGN_TOKENS.md) | Exact values and their executable CSS or configuration sources |
| [Components](COMPONENTS.md) | Anatomy, sizing, states, and responsive behavior |
| [Acceptance criteria](ACCEPTANCE_CRITERIA.md) | Browser checks and the visual approval gate |
| [Reference inventory](references/README.md) | Supplied reference provenance and file availability |

## Sources of truth

The owner-approved specification and supplied references govern visual intent. The [shared theme CSS](../_astro/assets/theme.css), [portfolio CSS](../_astro/src/styles/home.css), [docs CSS](../_astro/src/styles/docs.css), and [Astro configuration](../_astro/astro.config.mjs) govern values the browser receives. The token register indexes the corresponding declarations. Published metrics come from the saved snapshot used by the [existing statistics workflow](../.github/workflows/refresh-statistics.yml).

## Updating and validating

1. Read the specification and reference inventory before editing UI. If a proposal changes the direction or introduces an unresolved design choice, get explicit owner approval.
2. Update the source declarations and affected documentation together when implementing an approved change. Reuse existing components and tokens.
3. Run the build and browser checks in the acceptance criteria. Attach actual renders and list viewport, theme, route, and commit. Record approval in the PR for major visual changes.
4. Keep reference images in the provenance inventory. Keep baseline and candidate browser screenshots with review evidence. Add them to the reference inventory only after the owner explicitly approves them as design references.

The design review for [#48](https://github.com/PSCHKLLR/PSCHKLLR.github.io/issues/48) and [#49](https://github.com/PSCHKLLR/PSCHKLLR.github.io/issues/49) remains open. [Draft PR #60](https://github.com/PSCHKLLR/PSCHKLLR.github.io/pull/60) contains the current exploratory implementation. Its renders and passing checks are review evidence.
