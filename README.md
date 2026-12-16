# Muhammad Ridwan’s portfolio

An Astro portfolio and Starlight project documentation hub. [Visit the live site](https://pschkllr.github.io/).

## Author and preview

Use Node.js 24.22.3 or newer. Run these commands from the repository root:

```sh
npm --prefix _astro ci
npm --prefix _astro run dev
```

Open [the portfolio](http://localhost:4321/) or [the docs directory](http://localhost:4321/docs/). Use `npm --prefix _astro run build` followed by `npm --prefix _astro run preview` to check the output that Pages serves, including Pagefind search.

- Edit [the Astro homepage](_astro/src/pages/index.astro) and [project registry](_astro/src/data/project-registry.json) to update the portfolio.
- Follow the [public documentation contract](.github/portfolio/PUBLIC_DOCS.md) for proposed imports, route ownership and exclusions. The [typed adapter](_astro/src/data/projects.ts) and Python loader share one [schema](_astro/src/data/project-registry.schema.json).
- Add project Markdown or MDX in [the docs collection](_astro/src/content/docs/docs/) with a title and description. A project topic at `docs/<project>/<topic>.md` in the collection builds to `/docs/<project>/<topic>/`. Keep navigation links in [the Starlight configuration](_astro/astro.config.mjs) scoped to the current project.
- Preserve public source links, add evidence for new claims, and mark in-progress work honestly. For package API changes, cite the version used and verify sample calls against that release.
- Follow the [approved design](design/DESIGN_SPEC.md) and [visual checks](design/ACCEPTANCE_CRITERIA.md). Keep palette values in [the shared theme CSS](_astro/assets/theme.css). Astro stages the public fonts, icons, scripts and social preview during dev and build.
- Root `index.html`, `404.html`, and the legacy assets support the branch-publishing fallback. Astro uses their established metadata and custom 404 markup. Edit homepage content in Astro and retain the root section anchors for incoming links.

## Refresh package statistics

[Refresh portfolio statistics](.github/workflows/refresh-statistics.yml) runs at 09:17 Malaysia time on the 1st and 15th of each month. It validates the pub.dev score, rolling 30-day downloads, and Malaysian fetch date, then updates [one JSON snapshot](_astro/src/data/pubdev-snapshot.json). Both Astro routes use that snapshot. Failed requests and invalid responses preserve the last good data.

In GitHub Actions, open **Refresh portfolio statistics → Run workflow** on `main`. Leave **publish** off for a dry run. Enable it to commit valid changes and let the normal Pages pipeline rebuild the site. Select **audit** for a separate installation check with no statistics refresh or publication. A six-hourly recovery check makes up missed scheduled snapshots. See [publication controls and recovery](.github/portfolio/PUBLIC_DOCS.md#publication-controls-and-recovery).

The publishing GitHub App is installed on this repository only and needs **Contents: Read and write**. Configure its client ID in `PORTFOLIO_STATS_APP_CLIENT_ID` and private key in `PORTFOLIO_STATS_APP_PRIVATE_KEY`. The publisher requests a short-lived repository-scoped write token after validation and commits against the exact revision it checked. [GitHub App setup](https://docs.github.com/en/apps/creating-github-apps/setting-up-a-github-app/creating-a-github-app)

## Validate

```sh
python3 -m pip install -r .github/portfolio/requirements.txt
python3 -m unittest discover -s .github/portfolio
npm --prefix _astro run check
npm --prefix _astro run build
npm --prefix _astro test
python3 .github/portfolio/validate.py --root _astro/dist --project-links
python3 .github/portfolio/theme_smoke.py --chromium /path/to/chromium
```

The [release review](_astro/RELEASE-REVIEW.md) records browser and performance evidence. [Portfolio checks](.github/workflows/portfolio.yml) runs the same checks and attaches browser screenshots to PR runs. The browser suite checks portfolio and docs routing, mobile navigation, keyboard focus, fonts, contrast, themes, Pagefind search, clipboard copy, and the custom 404.

## Deploy and roll back

With repository **Settings → Pages → Source** set to **GitHub Actions**, a push to `main` builds `_astro/dist/` and deploys it through the **Portfolio checks** workflow. **Run workflow** on `main` redeploys the current revision. The production job waits for the exact SHA at `/build-revision.txt` before testing the live site. The workflow skips artifact publishing when the Pages source is set to a branch.

For an Astro rollback, revert the faulty change on `main`. Wait for the replacement deployment and verify its revision marker and production smoke job. Keep the current JSON snapshot when reverting application or docs changes.

For an emergency fallback, set Pages source to **Deploy from a branch**, branch `main`, folder `/ (root)`. GitHub serves the retained portfolio and custom 404. Verify the homepage, project links, and theme switch in the resulting Pages deployment. The legacy fallback includes its last HTML snapshot. Return Pages source to **GitHub Actions** and run **Portfolio checks** on `main` to restore Astro and the current structured snapshot.
