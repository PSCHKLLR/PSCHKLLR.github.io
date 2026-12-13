# Public project documentation

Source authors choose which technical pages to propose. The portfolio owner reviews the public repository, exact files, routes, release compatibility and rights to republish before enabling any import. All initial records are disabled. This contract describes the handoff. Adding files or editing the registry alone does not publish them.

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
| pub.dev points, rolling 30-day downloads and Malaysian date | Existing pubdev-snapshot.json | Existing statistics writer only |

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
