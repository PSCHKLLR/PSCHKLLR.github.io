# Design tokens

These tables describe values in the Astro implementation under visual review. Each shared token retains its CSS name. Component-local values remain identified by their owners. Change the executable declaration and its entry here together after approval.

## Colour

Source is [shared theme CSS](../_astro/assets/theme.css). Documentation maps these tokens to Starlight in [docs CSS](../_astro/src/styles/docs.css). The article, header, and sidebar use the surface token. Portfolio page background uses the background token.

| CSS token | Light | Dark | Use |
| --- | --- | --- | --- |
| `--color-background` | `#FAFAFA` | `#09090B` | Page background |
| `--color-surface` | `#FFFFFF` | `#18181B` | Cards and docs surfaces |
| `--color-surface-alt` | `#F4F4F5` | `#27272A` | Subtle fills, selected navigation, and inline code |
| `--color-text` | `#18181B` | `#FAFAFA` | Headings and primary text |
| `--color-text-secondary` | `#71717A` | `#A1A1AA` | Secondary labels on suitable surfaces |
| `--color-text-muted` | `#52525B` | `#A1A1AA` | Supporting copy with stronger contrast |
| `--color-border` | `#E4E4E7` | `#27272A` | Subtle dividers and card borders |
| `--color-accent` | `#2563EB` | `#60A5FA` | Base accent |
| `--color-link` | `#1D4ED8` | `#60A5FA` | Foreground accent on light and dark surfaces |
| `--color-on-accent` | `#FFFFFF` | `#09090B` | Text on accent fill |
| `--color-accent-surface` | `#DBEAFE` | `#172554` | Tinted accent surface |
| `--color-success` | `#15803D` | `#86EFAC` | Published status with text |
| `--color-control-border` | `#71717A` | `#71717A` | Boundaries for controls that need stronger contrast |
| `--color-focus` | `#1D4ED8` | `#93C5FD` | Keyboard focus outline |

Use the stronger foreground when the secondary or accent color fails the required ratio on a particular surface. Check rendered pairs. [Acceptance criteria](ACCEPTANCE_CRITERIA.md)

## Typography

| CSS token | Exact value |
| --- | --- |
| `--type-sans` | `"Geist Sans", system-ui, sans-serif` |
| `--type-mono` | `"Geist Mono", ui-monospace, monospace` |
| `--type-small` | `0.875rem` |
| `--type-body` | `1rem` |
| `--type-heading` | `clamp(1.35rem, 2.65vw, 1.55rem)` |
| `--type-title` | `clamp(1.8rem, 3.6vw, 2.125rem)` |

Both self-hosted variable WOFF2 faces declare normal style, a weight range of `100 900`, and `font-display: swap`. Latin subsets serve the common glyphs and the full variable files cover the remaining glyphs. See [font assets](../_astro/assets/fonts/) and [font declarations](../_astro/assets/theme.css).

| Role | Size | Weight | Line height | Owner |
| --- | --- | --- | --- | --- |
| Portfolio and docs body | `1rem` | `400` | `1.55` | Portfolio body rule and docs `--sl-line-height` |
| Portfolio page title | `clamp(2rem, 5vw, 2.625rem)` | `650` | `1.2` | Portfolio `h1` |
| Portfolio hero lead | `clamp(1.2rem, 3.15vw, 1.75rem)` | `500` | `1.27` | Portfolio `.lead` |
| Portfolio section heading | `clamp(1.55rem, 3vw, 1.8rem)` | `650` | `1.2` | Portfolio `h2` |
| Featured and standard card titles | `1.5rem` and `1.0625rem` | `650` | `1.2` | Portfolio `.featured h3` and `h3` |
| Docs title and section heading | `--type-title` and `--type-heading` | `600` | `1.2` | Docs `--sl-text-h1` and `--sl-text-h2`, Starlight heading rules |
| Compact metric value | `0.8125rem` | `500` | `normal` | Portfolio `.compact-stats dd`, Geist Mono |
| Detailed metric value | `1.125rem` | `600` | `normal` | Docs `.package-stats dd`, Geist Mono |

Sources are [portfolio CSS](../_astro/src/styles/home.css), [docs CSS](../_astro/src/styles/docs.css), and the pinned Starlight component styles. Deeper docs headings and code use the existing Starlight type scale.

## Space and bounds

The shared spacing scale is `--space-1: 0.25rem`, `--space-2: 0.5rem`, `--space-3: 0.75rem`, `--space-4: 1rem`, and `--space-6: 1.5rem`. Current component sizing uses the values below.

| Area | Exact value |
| --- | --- |
| Portfolio maximum width and edge padding | `65rem` and `clamp(1.125rem, 3.2vw, 1.75rem)` |
| Portfolio header minimum height | `5.25rem`, `4rem` at up to `35rem` |
| Hero block padding | `clamp(2.25rem, 6vw, 3.25rem)` top and `2.65rem` bottom |
| Project-card and grid spacing | `0.95rem` card padding, `0.65rem` grid gap, `1.15rem` gap before the grid |
| Portfolio lower sections | `1.75rem` block padding |
| Docs header height and horizontal inset | `4.4rem` and `1.5rem` on desktop, `3.5rem` and `1rem` on mobile |
| Docs article content maximum and horizontal padding | `47rem` and `1rem` baseline. At `50rem` and above, the main panel uses `0.9rem` start padding. |
| Docs sidebar nominal width and horizontal inset | `17rem` and `1.5rem` |
| Docs Markdown gap and subsequent heading margin | `1rem` and `1.1rem` |
| Detailed statistic grid | `8rem` preferred minimum cell width, `0.75rem` gap, `0.65rem` cell padding. At widths up to `35rem` use one column and a `0.35rem` gap. |

### Breakpoints

| Actual query | Behavior |
| --- | --- |
| `max-width: 35rem` (560 CSS px at a 16px default) | Single-column portfolio cards, lower header height, and single-column docs metrics |
| `max-width: 49.999rem` and `min-width: 50rem` (800 CSS px at a 16px default) | Docs switches between the mobile menu and persistent left rail |
| `min-width: 50rem` and `max-width: 71.999rem` | Reference-width docs uses a left rail and article, with no additional mobile TOC strip |
| `min-width: 72rem` (1152 CSS px at a 16px default) | Starlight shows its desktop TOC alongside the article when the page has headings |

The review widths of 320, 390, 904, and 1440 CSS px are evidence sizes. Media queries govern layout.

## Radius, borders, and shadow

| Role | Implemented values |
| --- | --- |
| Portfolio cards | `0.55rem` radius and `1px solid var(--color-border)` |
| Primary portfolio action | `0.5rem` radius |
| Technology labels and detailed stats | `0.4rem` radius. Stats use a `1px` border. |
| Project selector | `0.5rem` summary radius, `0.35rem` menu radius, and `1px` menu border |
| Theme icon | `0.25rem` radius and `2rem` by `2rem` control footprint |
| Docs code block | `0.5rem` radius, `#18181B` fill in both themes, `#27272A` Expressive Code border color, and no frame shadow |
| Core surfaces and separated sections | Flat cards and sections with `1px` hairlines. The docs menu button suppresses shadow. |
| Keyboard focus | `2px` solid outline with `3px` offset globally. The theme icon uses a `2px` offset. Forced colors uses the system `Highlight` color. |

Code frame colors and shadow are set in [Astro configuration](../_astro/astro.config.mjs). Search and other inherited Starlight chrome keep the pinned dependency defaults where the repo supplies no override.

## Motion

| Role | Implemented duration |
| --- | --- |
| Custom portfolio and docs layout effects | `0ms` effective duration. The custom styles declare no layout animation or theme transition. |
| Expressive Code copy-control transition | `200ms` inherited from the pinned Expressive Code frame styles. |
| Reduced motion | `0ms` effective animation and transition duration. [Shared theme CSS](../_astro/assets/theme.css) sets both to `none` and changes scroll behavior to `auto`. |

A broader motion scale or introduction of an animated transition requires owner approval. Record any approved duration at its implementation source.
