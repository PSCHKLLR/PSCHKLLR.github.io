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
- Refresh featured package figures from their linked sources and update the date alongside any rolling download count.
- Preview the change on mobile. Check the project card, light and dark themes, and keyboard navigation.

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
