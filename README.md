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

## Publish a package card

The homepage groups projects by `category` in registry order. Each group shows full-width cards for `Published` packages followed by a compact grid for work in development. To add a package, follow these steps.

1. Add the category, title, description, icon and short `technologyLine` to the [registry](_astro/src/data/project-registry.json). Set `repository` to the public GitHub owner and repository and `pubPackage` to the pub.dev identifier. Verify the overview at `/docs/<slug>/`.
2. Connect the package to the [statistics writer](.github/portfolio/publish.py) and its refresh tests. Register the verified snapshot by slug in [`statsByProject`](_astro/src/data/package-stats.ts). Use the same slug for the guide’s `PackageStats` component.
3. Set `status` to `Published`. Build the site and check the points, download count, snapshot date and all three links against the guide and public sources. The shared card renders automatically.

## Maintain the llms.txt indexes

`npm --prefix _astro run build` runs the [generator](_astro/scripts/llms.mjs) after Astro renders the reviewed content. The same command runs in sync previews, writer checks and the Pages build. It reads local files only. Use the build and preview commands above to inspect the results in `_astro/dist/`.

- `/llms.txt` uses the homepage profile and project registry. Projects in development link only to their public portfolio overviews.
- `/docs/<slug>/llms.txt` links the guide, source, documented package version and selected articles for each published SDK. The current guides are [Flutter True Time](https://pschkllr.github.io/docs/flutter_true_time/llms.txt) and [Secure Scramble Keypad](https://pschkllr.github.io/docs/secure_scramble_keypad/llms.txt).
- `/docs/<slug>/<topic>/index.md` preserves examples, tables and limitations. Links point to canonical HTML and source URLs. MDX, statistics, drafts and default-branch snapshots stay out of the Markdown export.

To add an SDK, follow [Publish a package card](#publish-a-package-card) with category `SDKs & Libraries`. Review the public guide and include an exact stable `flutter pub add package:x.y.z` or `dart pub add package:x.y.z` in `installation.md`. Link that version on pub.dev from the changelog when present. For synced guides the pin must agree with the verified manifest, GitHub release and package metadata. Follow the [sync process](#operate-project-documentation-sync) to update imported articles. Existing topic names work automatically. Review new topic types for public use before adding them to `sections` in the generator. Keep article frontmatter limited to title and description. Review prose and examples for sensitive data even when automated checks pass.

Run [validation](#validate) after edits. For missing links, inspect the built HTML route, topic name and fragment. For stale versions, compare the installation pin and changelog with the last accepted snapshot. Correct the owning source and rebuild. The public link checker retries transient errors and reports warnings separately from broken links. After deployment the production smoke test checks each index for HTTP 200, plain UTF-8 text and the expected guide links. If a bad index ships, revert the responsible change through a PR, rebuild and follow [deployment verification](#deploy-and-roll-back). Keep the generator, tests and smoke checks together if reverting the entire feature.

## Operate project documentation sync

Start with the [enrollment decisions](.github/portfolio/ENROLLMENT.md) and [acceptance record](.github/portfolio/PILOT.md#operator-acceptance). The owner confirmed that `PORTFOLIO_SYNC_APPROVED` was absent for the rollback. Leave it unset. Flutter True Time is enabled for previews, so enabling writes could reapply the rolled-back import. Package statistics run separately.

### Onboard without a release notification

1. Obtain source-owner permission and portfolio approval for the exact public repository, stable slug, files and rights to republish. Keep unverified projects manual. Leave introductions, statistics, local MDX and portfolio navigation here. Edit imported topics in their source repository.
2. In a review branch, follow [registry and ownership](.github/portfolio/PUBLIC_DOCS.md#registry-and-ownership). Verify `repository` and any `pubPackage`. Choose `latest-release` for compatible stable tags or `default-branch` for explicitly approved unreleased content. Set `docsPath`, exact `include` and `exclude` lists and any `routeMap` or `assetMap`. Check collisions, incoming links and heading IDs. Never switch strategies automatically.
3. Test `syncEnabled: true` in isolation first. With [dependencies installed](#validate), use a clean checkout and a new directory outside it. Replace the sample slug. Keep the raw inputs out of the build. Run these commands from the repository root with the Python environment active.

```sh
scratch=$(mktemp -d) || exit 1
project=flutter_true_time
python3 .github/portfolio/sync_projects.py --stage "$scratch/inputs" --project "$project" &&
SYNC_PROJECT="$project" python3 .github/portfolio/preview_projects.py --candidate "$scratch/candidate"
```

4. Stop on failure. Compare the source commit, release, package version, transformed files and all affected routes. For local overlaps, require [reviewed hash pairs](.github/portfolio/PUBLIC_DOCS.md#review-transformed-output) in a separate PR before transfer. Never derive approvals from unreviewed output. Run `npm --prefix _astro ci` and [validation](#validate) inside the successful candidate, then repeat with `SYNC_PROJECT=all` in a fresh directory. Confirm unrelated pages and statistics stay intact.
5. Review the registry PR with publication paused. After merge, run the manual preview and observe a scheduled preview for the same inputs. Record both run links, paths and hashes. Request explicit approval for publication separately. After publication, repeat the preview and verify no unexpected commit or deployment.

### Read a run and investigate failures

Open **Actions → Preview project synchronization → Run workflow** on `main`. Choose one slug or `all` and leave **publish** unchecked. The schedule runs daily at 09:17 Malaysia time (01:17 UTC), subject to Actions delays. Check the event, head SHA, summary, validation jobs and both writer jobs. A read-only preview should skip `synchronize` and `regenerate`. With publication enabled, schedules and publish requests reconcile **all enabled projects**, even with a slug hint.

| Observation | Operator action |
| --- | --- |
| Disabled, unchanged or staged | Check the selection, pinned revision and proposed paths. Staged means a candidate exists. Confirm delivery separately through Pages. |
| Missing release, mismatched package or rejected content | Keep the last verified files and metadata. Inspect the tag and [source report](.github/portfolio/PUBLIC_DOCS.md#inspect-a-source-preview). Fix the source or mapping, then repeat the preview. A source failure blocks the combined project write. |
| Timeout, rate limit or truncated response | Allow the provider limit to reset. Retry one slug, then all. The anonymous resolver allows 50 requests including retries, up to three attempts per request and ten seconds per attempt. Keep the size and redirect checks intact. |
| Ownership, link or build failure | Compare the manifest to the actual file bytes, incoming links and approved destinations. Restore missing anchors upstream. Never edit generated hashes to make a check pass. |
| Busy writer, stale base or expired artifact | Check [the shared queue and retry rules](.github/portfolio/PUBLIC_DOCS.md#publication-controls-and-recovery). Allow one automatic regeneration. After another conflict, start fresh from current main. A displaced pending run may need the next schedule. |
| App audit, permission or protection failure | Keep publication paused. Verify repository selection and branch rules, then run the read-only statistics audit. Use a reviewed PR if authorized. Keep protections in place. |

### Manage publishing access

Keep the portfolio App client ID in repository variable `PORTFOLIO_STATS_APP_CLIENT_ID` and its key in Actions secret `PORTFOLIO_STATS_APP_PRIVATE_KEY`. Restrict installation to this repository with Contents as its only write permission. For planned rotation, generate a replacement key, update the secret, run **Refresh portfolio statistics → audit** on main, then revoke the old key. For exposure, suspend access and revoke compromised credentials immediately, including outstanding tokens where possible. Review runs, commits and deployments before restoring access. Never paste secrets into logs or issues.

The [optional notification guide](.github/portfolio/RELEASE_NOTIFICATION.md) covers caller approval, SHA pinning, broader Actions write access and separate token rotation and revocation. No caller is required. Never distribute the portfolio App key to a source project.

## Refresh package statistics

[Refresh portfolio statistics](.github/workflows/refresh-statistics.yml) runs at 09:17 Malaysia time on the 1st and 15th of each month. It validates the pub.dev score, rolling 30-day downloads, and Malaysian fetch date, then updates separate [Flutter True Time](_astro/src/data/pubdev-snapshot.json) and [Secure Scramble Keypad](_astro/src/data/pubdev-keypad-snapshot.json) snapshots. Each guide and its statistics page share the same values. An explicit null download count renders as “Unavailable”. Missing fields and invalid responses preserve the affected package’s previous data and date. Check the run for warnings. Recovery retries only overdue packages.

In GitHub Actions, open **Refresh portfolio statistics → Run workflow** on `main`. Leave **publish** off for a dry run. Enable it to commit valid changes and let the normal Pages pipeline rebuild the site. Select **audit** for a separate installation check with no statistics refresh or publication. A daily recovery check at 09:47 Malaysia time (01:47 UTC) makes up missed scheduled snapshots. See [publication controls and recovery](.github/portfolio/PUBLIC_DOCS.md#publication-controls-and-recovery).

The publishing GitHub App is installed on this repository only and needs **Contents: Read and write**. Configure its client ID in `PORTFOLIO_STATS_APP_CLIENT_ID` and private key in `PORTFOLIO_STATS_APP_PRIVATE_KEY`. The publisher requests a short-lived repository-scoped write token after validation and commits against the exact revision it checked. [GitHub App setup](https://docs.github.com/en/apps/creating-github-apps/setting-up-a-github-app/creating-a-github-app)

## Maintaining Secure Scramble Keypad

The [13-page guide](_astro/src/content/docs/docs/secure_scramble_keypad/) covers [pub.dev 1.0.0](https://pub.dev/packages/secure_scramble_keypad/versions/1.0.0), reviewed 19 December 2026 against [a422fe6](https://github.com/PSCHKLLR/secure_scramble_keypad/tree/a422fe615a7904c06ed74c4f26c4dd3f4ea4e819). The archive SHA-256 was `b16313687bfc9fdfefcf89f91b4d14a343357e1b0c65740874112c4eb8f0cdc6`. Recheck the hosted archive and public exports when updating the version. Keep the introduction, installation command, changelog and clipboard test aligned. Review Android and iOS limitations separately. Record hardware verification gaps.

For each review, create a disposable Flutter app, run the pinned install command and copy the Dart fences from Quick start, Customization and Examples to the indicated files under `lib/`. Replace the template counter test with tests for pending submission, rejection, stale authorization after capture, and custom actions. Extend `SecureScrambleKeypadPlatform` in widget tests to simulate native events. Run `flutter pub get`, `flutter analyze`, `flutter test` and `flutter build bundle`. Check native behavior on target devices separately.

Keep the guide manual. The [1.1.0 trial](.github/portfolio/ENROLLMENT.md#keypad-dry-run) lost nine heading IDs and broke three inbound links. During an approved [handoff](.github/portfolio/PUBLIC_DOCS.md), preserve the local introduction and statistics. Map the source index to `technical-overview`. Review hashes for each overlapping Markdown destination and retain all other local topics. Keep candidate-only instructions out of hosted installation guidance.

## Validate

Use Python 3.12 in a virtual environment and install the Node dependencies under [Author and preview](#author-and-preview). Replace the browser path below with your Chromium executable.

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

### Stop a bad import and recover

1. Unset `PORTFOLIO_SYNC_APPROVED` under **Settings → Secrets and variables → Actions → Variables**. Check running and pending project, statistics and Pages jobs. A settings change cannot stop a job already running. Wait for a stable head and inspect any commits it made. Record the failing run, current main, live revision and last verified project revision.
2. Create a recovery branch from current main and inspect the incident range. Set `GOOD` to the verified full commit SHA first.

```sh
git fetch origin main && git switch -c recovery/project-docs origin/main
git diff --name-status "${GOOD:?Set GOOD first}" HEAD -- _astro/src/content/docs _astro/assets/project-assets _astro/src/data
```

Set the affected entry’s `syncEnabled` to `false` to keep it paused when other imports resume. Preserve the mapping. For an isolated docs commit, use `git revert --no-commit` with the faulty SHA and inspect the diff. For a merge verify the mainline parent first. For mixed changes or newer writes, restore only affected files and records.

3. Restore owned pages and assets from the verified revision, including reviewed deletions and replacements. Restore the same slug’s records in [the manifest](_astro/src/data/sync-manifest.json) and [metadata](_astro/src/data/project-metadata.json) together. For a first handoff restore local pages and remove only the new records. Preserve other projects and both current statistics files, including any refresh bundled with the bad commit. Review stale handoff approvals before resuming.

```sh
# After staging the repair, these checks must succeed.
git diff --cached --check
git diff --exit-code HEAD -- _astro/src/data/pubdev-snapshot.json _astro/src/data/pubdev-keypad-snapshot.json
```

4. Review `git diff --cached`, run [validation](#validate), and open a PR. If main moves, compare again against the latest snapshots and rerun validation. After merge require a successful Pages deployment, a matching revision marker and passing production smoke. Check the restored install command, source links, navigation, unrelated projects and dates. If the marker differs, inspect the latest deployment before retrying. Record the actual SHA and run URL.

```sh
# Set EXPECTED to the merged commit deployed by the successful run.
test -n "$EXPECTED" && test "$(curl -fsS "https://pschkllr.github.io/build-revision.txt?revision=$EXPECTED")" = "$EXPECTED"
```

5. Correct the source in a new revision. With global publication still off, re-enable only the corrected entry in a review branch, verify its new pin, hashes and full preview, and repeat the post-merge read-only checks. Review all enabled entries before seeking owner approval to set `PORTFOLIO_SYNC_APPROVED=true`. That enables recurring writes. Leave it unset for a one-time PR. Verify the first delivery and a no-change replay.

### Emergency Pages fallback

Use this only for an authorized site incident. First check the retained root files with `python3 .github/portfolio/validate.py --project-links` and `python3 .github/portfolio/smoke.py --chromium /path/to/chromium`. The root smoke test checks homepage behavior. Only a live branch deployment can confirm how Pages routes missing paths in that mode. Record the current Pages source, last good SHA and live URL.

- **Switch.** In **Settings → Pages**, select **Deploy from a branch**, branch `main`, folder `/ (root)`. Wait for the branch deployment. Check the homepage, project links, mobile navigation and theme. Request a nonexistent path and confirm HTTP 404, the “Page not found” heading and a working Home link. This legacy snapshot can show older data and lacks the Astro documentation hub and revision marker. Confirm the Actions artifact deployment is skipped.
- **Return.** Validate the corrected Astro build. Set the source to **GitHub Actions**, dispatch **Portfolio checks** on `main` and confirm the source check, artifact upload, deploy and production jobs succeed. Match the live marker to that run, then check `/docs/`, Pagefind, package pages and the 404. Record both deployment links. Keep project publication paused until separately cleared.
