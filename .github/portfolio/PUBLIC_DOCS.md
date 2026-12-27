# Public project documentation

Source authors choose which technical pages to propose. The portfolio owner reviews the public repository, exact files, routes, release compatibility and rights to republish before enabling any import. See the [project enrollment review](ENROLLMENT.md) for current decisions and deferred sources. This contract describes the handoff. Adding files or editing the registry alone does not publish them.

## Smallest project

Start with one ordinary UTF-8 file at `docs/public/installation.md` in a public repository. Use plain Markdown with exactly two nonempty frontmatter strings. Starlight supplies the page heading.

```md
---
title: Installation
description: Check the SDK before installing the sample.
---

## Requirements

Use the SDK version declared by the project.
```

See the [minimal registry entry](fixtures/registry.json) under `base`. The example maps that file to `/docs/sample/installation/` and requires a pinned default branch revision labeled **Unreleased**. Keep the project introduction local. Confirm links, navigation and rendered heading IDs in the combined build.

For a larger source, select individual files from a tree like this one.

```text
docs/public/
  index.md              optional technical overview, map to a separate topic
  installation.md
  quick-start.md
  configuration.md
  architecture.md
  api.md
  examples.md
  platform-support.md
  troubleshooting.md
  migration.md
  assets/
    setup.png
```

- Use level-two and deeper headings with stable text, normal lists, fenced examples and well-formed Markdown tables. Preserve author credit, licenses and required notices. Include the package version and SDK constraints in setup instructions. Test every command and API example against that revision. Distinguish verified platforms from untested ones.
- Use relative Markdown links between selected pages and fragments that exist in the rendered document. Use descriptive alt text and relative image paths. Outside the selected pages, link to public source files at the pinned commit or use reviewed HTTPS links. Reject broken anchors, unsafe schemes, path escapes and redirects to unapproved sources.
- Select regular files only. Review raster image content and type before use. No symlinks, hidden files, workflows, credentials, internal plans, audits, evidence, private content or unrestricted docs trees. This applies even if a file has an innocuous name. Reject raw HTML, scripts, imports, MDX, SVG and other active content. Never execute source code during import.

## Registry and ownership

Edit [project-registry.json](../../_astro/src/data/project-registry.json) in display order. The existing first card uses Flutter True Time statistics. Keep it first. Set a unique lower-case slug, title, description, icon and curated status. A repository is a reviewed public GitHub `owner/name` pair. Only declare `pubPackage` for a verified pub.dev mapping. These fields also supply public card links.

- `manual` requires `syncEnabled: false` and no repository is necessary. Disabled records never initiate sync requests. Never infer status, eligibility or a strategy change from the presence of links.
- Enabling requires a mapped repository, explicit eligible strategy and at least one included page. Check actual public visibility on every resolution. Pin `default-branch` to a commit. For `latest-release`, verify a stable, non-draft release and immutable tag commit. Require agreement with the public package version when mapped. Reject moved tags, downgrades, mismatches and missing docs. Keep the previous snapshot on failure. Never substitute a branch or republish a package.
- Set `docsPath` to `docs/public`. Both `include` and `exclude` contain exact repository-relative paths. No globbing, implicit recursion or overlapping lists. Omit unselected files. A selected page normally keeps its lower-case filename stem. Use `routeMap` for overrides. Only root `README.md` and `CHANGELOG.md` can be exceptions, each individually approved, included and mapped. They must meet the same content contract.
- For example, include `docs/public/assets/setup.png` and set `assetMap` to `{"docs/public/assets/setup.png":"setup.png"}`. Keep the same extension (png, jpg, jpeg or webp). Use unique filenames under the project's own asset directory.

| Source and approval | Destination | Owner |
| --- | --- | --- |
| Reviewed technical Markdown, including individually mapped root files | `_astro/src/content/docs/docs/<slug>/<topic>.md` | Source authors own prose. Portfolio sync owns only explicitly handed-off generated files. |
| Selected project raster assets | `_astro/assets/project-assets/<slug>/<file>` served at `/project-assets/<slug>/<file>` | Source authors own originals. Sync owns only manifested copies. |
| Local introduction, statistics, MDX, case studies, archive, unmigrated pages | Existing local routes including `/docs/`, `/docs/<slug>/` and pilot `statistics/` | Portfolio maintainers |
| Design, navigation, project status, registry, topic aliases and handoff approvals | Portfolio components, sidebar and data | Portfolio maintainers |
| pub.dev points, rolling 30-day downloads and Malaysian date | pubdev-snapshot.json and pubdev-keypad-snapshot.json | Existing statistics writer only |

Each destination has one writer. Reject duplicate targets, local collisions and edited generated files. Before the first transfer, review the exact local file and source diff, preserve attribution, check all incoming links and record consent and hashes. Only a complete validated project can replace its snapshot. Record repository, ref, commit, version, source and output hashes, destinations and owners in the manifest. Remove an unchanged owned file only after a complete successful fetch confirms removal and a reviewed route transition preserves incoming links. Missing responses never authorize deletion.

## Flutter True Time walkthrough

The [pilot](../../_astro/src/data/project-registry.json) proposes nine topics. Installation, quick-start, platform-support, architecture, configuration, api and examples keep their stems. Check the [sidebar](../../_astro/astro.config.mjs) and preserve every existing anchor. Keep index.mdx and statistics.mdx local. Two aliases protect existing URLs under `/docs/flutter_true_time/`.

| Selected page | Topic | Required fragment IDs |
| --- | --- | --- |
| troubleshooting.md | offline-and-errors | `while-disconnected`, `after-a-restart`, `retry-boot-verification`, `when-a-read-fails` |
| migration.md | changelog | `300-release-notes`, `migrate-to-300`, `migrate-from-1x`, `migrate-from-the-trusted_time-package`, `release-history-and-sources` |

For example, `migration.md#migrate-from-1x` resolves to `/docs/flutter_true_time/changelog/#migrate-from-1x`. Mapping CHANGELOG.md to the same topic would conflict. The v3.1.0 tag lacks the public tree. Keep local ownership until a separately approved compatible stable release contains the reviewed pages.

## Review fixtures

Run the [validation commands](../../README.md#validate). Python and Node both read the [registry fixtures](fixtures/registry.json). Apply each patch to the minimal entry. Valid examples cover a branch, a stable package, an excluded file and a mapped README with image. Rejections cover unsafe paths and types, hidden and internal material, invalid strategies, missing mappings, conflicting exclusions and local or duplicate targets. Both suites also check duplicate slugs and manual records. The build tests verify the cards, links and both pilot aliases against rendered HTML. Content, public visibility, release and handoff checks belong to the import pipeline. Schema validation alone cannot establish them.

## Inspect a source preview

Install the [validation dependencies](../../README.md#validate) and run this from the repository root. Use a fresh temporary directory outside the checkout.

```sh
scratch=$(mktemp -d)
python3 .github/portfolio/sync_projects.py --stage "$scratch/inputs" --project all
```

Replace `all` with one registered slug to narrow a preview. The command never enables a project. It stages untrusted source bytes for inspection, without touching the site, statistics or checked-in data. Do not build or publish the raw staging directory. An unknown selector fails before network access. Disabled projects make no requests.

- `report.json` distinguishes disabled, failed, staged and unchanged projects. A failure sets a nonzero exit status. The candidate JSON retains prior entries for failed or unselected projects. Keep their existing files. Absence of a staged file never authorizes deletion.
- `sources.json` records the strategy, exact repository, ref, commit, stable version (null means **Unreleased**), source SHA-256 hashes and mappings. The resolver uses the latest stable release endpoint or the declared default branch, follows annotated tags and reads only selected paths through Git trees pinned to that commit. It rejects truncated trees, unexpected pagination and non-regular files. Final ownership and approval checks still apply before replacement.
- `project-metadata.json` records the candidate's documentation revision separately from GitHub's latest stable release and pub.dev's latest package. Compare all three before displaying an install version. The package API supplies declared platforms. GitHub supplies the SPDX identifier at the pinned commit, stars and forks. Recheck these facts on each reconciliation. Unknown values stay null. Issue totals are omitted because the repository total includes pull requests.
- The [statistics reader](../../_astro/src/data/package-stats.ts) uses a separate snapshot per approved package. Each date is the Malaysian fetch date. The shared writer fetches both packages on the first and fifteenth at 09:17 MYT. Recovery retries each overdue package independently. No polling timestamps enter project metadata.

Public API calls are anonymous with redirects disabled. Allow up to 50 requests per run, including retries, three attempts per request with a ten-second timeout and at most 4 MiB per response. Each project may stage up to 32 files of at most 1 MiB each and 5 MiB in total. Investigate unexpected file growth, rate limits, release lag or missing files before retrying. Do not relax verification or switch strategies to work around a failure.

## Check the static documentation

Keep the [sidebar](../../_astro/astro.config.mjs) in reading order. List the directory and each project overview and topic exactly once, with each project's links together. The archive remains outside the project groups. The build compares these entries with the content tree and checks each generated page against its manifest owner, source mapping and SHA-256. A missing manifest leaves the local pages in place. A registry change alone cannot transfer ownership.

The [source label](../../_astro/src/components/docs/ProjectSource.astro) links to the pinned tree on a project overview and to the exact file on an imported topic. Local topics retain their own context. Branch snapshots show **Unreleased**. The package link in the label requires agreement among the manifest, documented revision, GitHub release and pub.dev version. Missing values stay unknown. Keep the existing statistics snapshot for points, downloads in 30 days and the Malaysian date.

Preview a clean build after a first handoff. At 320 and 390 px check the stacked API and migration tables and the copy controls on installation and quick start. The portfolio supplies these styles and code frame labels. Keep HTML wrappers and fence options out of the imported files. Recheck search, the project switcher, previous and next links, and the existing heading IDs with the [validation commands](../../README.md#validate).

## Review transformed output

Use `python3 .github/portfolio/sync_docs.py --stage "$scratch/site" --project all` with a new directory under the temporary location above. This command fetches its own verified inputs. It writes changed files under `overlay/`, lists proposed removals in `remove.json` and records project outcomes in `report.json`. No overlay is needed for an identical replay. Never apply a partial directory after a failed command. Publication requires a separate combined build, link checks and browser validation.

The parser accepts the two-line frontmatter shown above. For punctuation such as a colon followed by a space, use a JSON double-quoted string. Keep headings below level one. Use simple language identifiers on code fences. The importer parses GFM tables and reference links, checks mapped fragments, rewrites links, then parses the result again to check heading and link stability. It pins same-repository GitHub blob links and relative code links to the resolved commit. Link to other directories via reviewed HTTPS URLs. Parent traversal and root-relative links are refused. Images must be mapped local raster files with plain alt text, at most 12 megapixels and a single frame. The importer decodes and re-encodes the pixels to discard trailing data and metadata.

[The manifest](../../_astro/src/data/sync-manifest.json) adds an output record per destination with project owner, source path and generated SHA-256. The portfolio maintainer reviews changes to [handoffs.json](handoffs.json) in a separate PR. Use repository-relative destination paths as keys and lowercase hex SHA-256 values for the exact bytes.

- For an existing Markdown page, compare the local file to the proposed transformation in an isolated checkout. Review incoming anchors and notices. Under `handoff`, set the destination's `local` and `incoming` hashes. Both must match on transfer. Remove the approval after use. MDX, symlinks and existing unowned assets are never transferred.
- For retirement, review the route transition and incoming links first. Under `retire`, set the destination's `sha256` to its unchanged generated hash and `replacement` to an included destination of the same kind. Remove the original from the selection. The pinned tree must also prove the original file is absent. Changing configuration alone cannot remove content. The mapping records review and does not create a redirect. Preserve required URLs through aliases or portfolio routing before retirement.
- If a generated file changes locally, stop and reconcile the edits with the source owner before resuming. Never regenerate the manifest from the edited output to clear a failure.

## Combined read-only preview

[Preview project synchronization](../workflows/sync-projects.yml) runs on main at minute 17 of 00, 06, 12 and 18 UTC, subject to Actions scheduling delays. In Actions, select **Run workflow** on main, choose `all` or one registered slug and leave **publish** off. While the publication variable is unset, asking to publish expands the preview to all enabled projects and cannot write. Previews never use the App key, persisted Git credentials or Pages jobs.

The job summary lists outcomes, verified revision pins and proposed path changes without source text. The job runs the site checks in a temporary copy. A failed source keeps its old snapshot and is reported as an error after checking independent candidates. Any combined validation failure fails the run. Check the failing step and resolve it before a subsequent preview.

To reproduce locally, run `python3 .github/portfolio/preview_projects.py --candidate "$scratch/candidate"` in a clean checkout. Set `SYNC_PROJECT` to narrow the preview. Run the README validation commands from the candidate directory, including a clean npm install. This command copies tracked files only.

## Publication controls and recovery

Leave the repository variable `PORTFOLIO_SYNC_APPROVED` unset unless the owner explicitly approves recurring writes. The [pilot rollback](PILOT.md#production-rollback) left publication off. See the [incident procedure](../../README.md#stop-a-bad-import-and-recover) before resuming. Only the value `true` enables project publication. After approval, scheduled runs and explicit publish requests on main reconcile every enabled project. A targeted manual run with **publish** off remains a preview. Unset the variable to stop new project publications. Check for in-flight runs before doing maintenance.

[Statistics](../workflows/refresh-statistics.yml) and [project sync](../workflows/sync-projects.yml) use the same non-cancelling `portfolio-writers-main` queue for writes. Separate preview groups cannot displace a pending writer. GitHub may replace a pending writer when another queues. The next approved project schedule reconciles all enabled sources. Statistics retain the 09:17 MYT schedule on the first and fifteenth. A recovery check at minute 47 every six hours UTC compares the saved Malaysian date to the latest due slot. It only fetches overdue statistics. An approved project publication also checks for an overdue snapshot. A later successful snapshot supersedes a missed date. No historical observations are invented.

| Stage | Credentials and permitted work |
| --- | --- |
| Preview and [preparation](../workflows/portfolio-writer.yml) | Read-only checkout without persisted credentials. Anonymous source reads. No publishing key in the process. |
| Validation | Separate runner, exact base and SHA-256 checked change set. Run tests, Astro, link checks and Chromium without App credentials. No changes skip the write path. |
| App audit | Trusted main only. Check that the App has one active installation with only this repository selected and Contents as its only write permission. List the selection with a temporary metadata-only token and revoke it. Manual **audit** takes precedence over **publish**. |
| Publication | Fresh trusted checkout, no candidate build or dependency installation. Verify hashes, ownership, approved paths and branch rules. Audit the installation before minting a token restricted to this repository with Contents write. |
| Deployment | A successful commit triggers the existing [Pages workflow](../workflows/portfolio.yml). Check its exact revision marker and production smoke results. |

Each attempt builds a fresh candidate. The validated change set contains only the two allowed statistics snapshots or a subset of them, approved project outputs and their manifest and metadata, with an encoded limit of 24 MiB. The publisher sends one atomic commit using GitHub's `createCommitOnBranch` and the validated `expectedHeadOid`. If main advances, the workflow discards the change set and starts one new attempt with all checks. A second conflict stops the run. Retry from current main. Restart the whole workflow if an artifact expired.

A failed source, invalid path, failed build, missing credential or rejected commit stops publication. Review the failed step and keep the last deployed revision. For App problems, check the client ID, key configuration and repository selection in GitHub, then run **Refresh portfolio statistics → Run workflow → audit** on main. Keep credentials out of logs and tickets. If protection or branch rules block the writer, stop and obtain owner approval for a PR-based path. Never weaken protections or force a push.
