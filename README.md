# Muhammad Ridwan’s portfolio

A static portfolio for my mobile and cross-platform development work. [Visit the live site](https://pschkllr.github.io/).

## Preview locally

From the repository root, start Python’s static server and open [localhost:3000](http://localhost:3000/).

```sh
python3 -m http.server 3000 --bind 127.0.0.1
```

Open [localhost:3000/404.html](http://localhost:3000/404.html) to view the custom error page. GitHub Pages serves that page for missing URLs.

### Astro and Starlight preview

The Astro foundation lives in [`_astro/`](_astro/) during the redesign. Use Node.js 24.22.3 or newer and run these commands from the repository root.

```sh
npm --prefix _astro ci
npm --prefix _astro run dev
```

Open [the portfolio](http://localhost:4321/) and [the docs directory](http://localhost:4321/docs/). To check and preview the production build locally, stop the development server and run:

```sh
npm --prefix _astro run check
npm --prefix _astro run build
npm --prefix _astro test
npm --prefix _astro run preview
```

| Existing files or routes | Astro foundation |
| --- | --- |
| `index.html` at `/` with the portfolio sections, project links, theme controls, and SEO/social metadata | The standalone Astro portfolio uses a dedicated layout with the existing anchors, SEO metadata, and published statistics snapshot. |
| `404.html` | An Astro 404 route renders the custom page with the preview theme at build time. |
| `style.css`, `script.js`, `fonts/`, favicons, touch icon, and `social-preview.png` | The dev and build commands copy these assets to a generated public directory. Restart dev after changing these files. The built site serves them at their existing URLs. |
| `/docs/` | Starlight serves the directory from `_astro/src/content/docs/docs/index.md`. Add project content under `_astro/src/content/docs/docs/<project>/` for URLs under `/docs/<project>/`. |
| Portfolio validation, browser smoke tests, and scheduled pub.dev refresh | The existing workflows continue to use the root files. Pull requests also check Astro types, the static build, and both themes in Chromium. |

The [design review](_astro/DESIGN-REVIEW.md) records the visual audit and approval gate. The Astro portfolio and docs share [theme tokens](_astro/assets/theme.css), including self-hosted Geist Sans and Geist Mono from [Vercel’s Geist 1.9.2 package](https://github.com/vercel/geist-font) under the [SIL Open Font License](_astro/assets/fonts/Geist-OFL.txt). The Theme selector follows the operating system in System mode and saves manual choices across both routes.

GitHub Pages continues to publish the root of `main`. Its Jekyll build excludes `_astro/`, so the Astro output in `_astro/dist/` stays in preview until the production cutover in [#56](https://github.com/PSCHKLLR/PSCHKLLR.github.io/issues/56) and the release review in [#57](https://github.com/PSCHKLLR/PSCHKLLR.github.io/issues/57).

## Update the portfolio

- Edit [index.html](index.html) for the profile, project cards, case studies, skills, contact links, and sharing metadata.
- Edit [style.css](style.css) for layout and theme styles, [script.js](script.js) for the theme switch, and [404.html](404.html) for the error page.
- When adding or updating a project, confirm its current status and keep any status label in visible text. Check that project links are public and add only media approved for publication.
- Keep the featured package’s supported-platform count in sync with the linked package declaration.
- Preview the change on mobile. Check the project card, light and dark themes, and keyboard navigation.

### Featured package statistics

The [statistics workflow](.github/workflows/refresh-statistics.yml) fetches the pub.dev score and rolling 30-day downloads for `flutter_true_time` at 09:17 Malaysia time on the 1st and 15th of each month. The fetch date is shown alongside the numbers. A failed fetch keeps the last published snapshot.

To check an update manually, open **Actions → Refresh portfolio statistics → Run workflow**. Leave **publish** off for a dry run, or enable it to send valid changes to `main`. The existing GitHub Pages deployment and production checks then verify the new homepage.

For automatic publishing, create a private GitHub App with repository **Contents: Read and write** permission and install it on this repository only. In the repository’s **Settings → Secrets and variables → Actions**, add its client ID as the `PORTFOLIO_STATS_APP_CLIENT_ID` variable and its private key as the `PORTFOLIO_STATS_APP_PRIVATE_KEY` secret. No webhook is needed. [GitHub App setup documentation](https://docs.github.com/en/apps/creating-github-apps/setting-up-a-github-app/creating-a-github-app)

### Static asset versions

Versioned assets use a query string such as `style.css?v=6` to refresh cached copies. When a stylesheet, script, or favicon changes, increment its `?v=` number in each HTML page that references that asset. Assets without a version query can use a new filename when a crawler caches the original URL.

## Check and deploy

Open a pull request and wait for [Portfolio checks](.github/workflows/portfolio.yml). It validates HTML, anchors, local assets, and public project links, and runs a browser smoke test. To run the same checks locally in a Python environment:

```sh
python3 -m pip install -r .github/portfolio/requirements.txt
python3 -m unittest discover -s .github/portfolio
python3 .github/portfolio/validate.py --project-links
python3 -m playwright install chromium
python3 .github/portfolio/smoke.py
```

GitHub Pages publishes from `main` after the pull request merges. In [Actions](https://github.com/PSCHKLLR/PSCHKLLR.github.io/actions), look for **pages build and deployment** and the **Portfolio checks** production job for the same commit. The production job waits for Pages, checks that the live homepage matches the merged HTML, and runs the browser smoke test.
