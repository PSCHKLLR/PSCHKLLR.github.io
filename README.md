# Muhammad Ridwan’s portfolio

A static portfolio for my mobile and cross-platform development work. [Visit the live site](https://pschkllr.github.io/).

## Preview locally

From the repository root, start Python’s static server and open [localhost:3000](http://localhost:3000/).

```sh
python3 -m http.server 3000 --bind 127.0.0.1
```

Open [localhost:3000/404.html](http://localhost:3000/404.html) to view the custom error page. GitHub Pages serves that page for missing URLs.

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
