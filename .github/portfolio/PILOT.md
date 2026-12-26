# Scheduled pilot verification

[Issue #95](https://github.com/PSCHKLLR/PSCHKLLR.github.io/issues/95) tracks live acceptance. These checks exercise the offline part of [#82](https://github.com/PSCHKLLR/PSCHKLLR.github.io/issues/82). Keep `PORTFOLIO_SYNC_APPROVED` unset pending a compatible stable release, reviewed handoff and separate owner authorization.

## Repeat the rehearsal

Use the [validation environment](../../README.md#validate) with Git and Python 3.12. From the repository root run the focused rehearsal and then the complete suite.

```sh
python3 -m unittest discover -s .github/portfolio -p test_scheduled_pilot.py -v
python3 -m unittest discover -s .github/portfolio
```

[The rehearsal](test_scheduled_pilot.py) uses a temporary Git repository without a remote. It serves mocked Git trees, package and release records to the production resolver. It runs scheduled preparation, checks the change set, applies the verified bundle locally and compares Git trees after each revert. The statistics fixture is current throughout.

| Simulated event | Expected changed paths |
| --- | --- |
| First stable release 3.10.0 | Add `_astro/src/content/docs/docs/sample/installation.md` and update `sync-manifest.json` and `project-metadata.json` in `_astro/src/data/` |
| Same release on the next schedule | None |
| Stable 3.11.0 without a notification | Modify the same three files once |
| Same 3.11.0 on the next schedule | None |
| Failed refresh or unapproved handoff | No change to the trusted checkout |
| Revert the update, then the initial import | Exact 3.10.0 tree, then the original local tree |

## Coverage by parent case

| Case | Evidence and remaining work |
| --- | --- |
| TC01 | [Resolver](test_sync_projects.py) verifies the tag, commit and Git blob. The rehearsal checks the generated page, metadata and owner digest. |
| TC02 | Both scheduled replays return empty changes. [Writer tests](test_publication.py) cover the no-write path. Confirm a live replay separately. |
| TC03 | Resolver tests reject moved tags, downgrades, drafts, prereleases and unavailable releases. |
| TC04 | Default-branch fixtures resolve a pinned commit. [Node tests](../../_astro/scripts/check-build.test.mjs) check the missing stable version and install link. [Rendering evidence](https://github.com/PSCHKLLR/PSCHKLLR.github.io/issues/90#issuecomment-7790339994) includes the Unreleased label. |
| TC05 | Missing files block the scheduled update. [Both Flutter True Time tags](https://github.com/PSCHKLLR/flutter_true_time/issues/112#issuecomment-7778154946) retained local pages. |
| TC06 | Resolver tests cover timeouts, rate limits, bounded retries and partial responses. The rehearsal verifies failed attempts leave a clean checkout. |
| TC07 | [Transformation tests](test_sync_docs.py) reject active markup, unsafe paths, symlinks and malformed pages. The rehearsal rejects a malformed next release. |
| TC08 | Resolver tests exclude private, unknown and disabled sources. The rehearsal exercises loss of public access. |
| TC09 | Writer tests cover serialization, racing statistics, one regeneration and rejection of stale bases. |
| TC10 | Transformation tests verify mapped images, aliases, fragments and source links. Node tests check rendered pilot anchors. [Validation](validate.py) checks built links and assets. |
| TC11 | Transformation and writer tests require a complete fetch, confirmed absence, unchanged owned output and reviewed replacement for retirement. |
| TC12 | [Preview tests](test_preview_projects.py) check read-only permissions and isolated staging. The rehearsal verifies no checkout change before local application. |
| TC13 | The rehearsal discovers 3.11.0 on schedule without any caller. Notification transport and missed-event tests remain with #92 and the approved caller. |
| TC14 | Simulated registry lag prevents replacement. Rendering tests distinguish documented and published versions and withhold the verified package link. |
| TC15 | Writer tests check validation dependencies and failure handling. A disposable build with an edited generated file was rejected during #90. |
| TC16 | Writer tests reject missing or expired credentials and branch protection conflicts. Node tests check the App installation scope. |
| TC17 | A second project's existing page blocks the entire candidate until both reviewed hashes match. Local MDX is excluded from handoff. |
| TC18 | The rehearsal adds another repository through configuration with the same resolver and writer. Review the [sidebar and local overview](PUBLIC_DOCS.md#check-the-static-documentation) separately for real onboarding. |
| TC19 | [Pages verified the integration revision](https://github.com/PSCHKLLR/PSCHKLLR.github.io/actions/runs/49940133253). An approved synchronized production commit still needs its own exact revision and smoke results. |
| TC20 | Local reverts restore both prior trees. Production rollback and verification remain pending approval. |

## Flutter True Time v3.1.2 review

At [portfolio base 3206d65](https://github.com/PSCHKLLR/PSCHKLLR.github.io/tree/3206d6508d768e6ab4e291a23165c29c05d5d97c), all nine mapped pages have local owners. The [stable tag](https://github.com/PSCHKLLR/flutter_true_time/tree/b8a61cfd7273a9970af18703451931300986a33e/docs/public) contains all nine files. Its package version and SDK constraints agree with [pub.dev](https://pub.dev/packages/flutter_true_time/versions/3.1.2).

**Hold the handoff.** The [installation command](https://github.com/PSCHKLLR/flutter_true_time/blob/b8a61cfd7273a9970af18703451931300986a33e/docs/public/installation.md) pins 3.1.1. The [migration guide](https://github.com/PSCHKLLR/flutter_true_time/blob/b8a61cfd7273a9970af18703451931300986a33e/docs/public/migration.md) ends at 3.1.1 and omits the [3.1.2 validation changes](https://github.com/PSCHKLLR/flutter_true_time/blob/b8a61cfd7273a9970af18703451931300986a33e/CHANGELOG.md#312). Recheck the next compatible stable release and recompute both hashes for every destination before reviewing ownership.

The scheduled rehearsal now includes a stale exact install pin while GitHub and pub.dev agree. The importer checks direct `flutter pub add package:x.y.z` and `dart pub add package:x.y.z` commands in code blocks on the mapped installation page. Review prose, links, version ranges, other command forms and example compatibility separately.

## Live evidence still required

The [manual preview](https://github.com/PSCHKLLR/PSCHKLLR.github.io/actions/runs/49940202456) at `d8263ea` and [scheduled preview](https://github.com/PSCHKLLR/PSCHKLLR.github.io/actions/runs/49937622411) at `69a1365` passed with imports disabled. Neither exercised a live handoff.

1. Verify the approved stable tag and pub.dev version, confirm all nine files are present, review exact hashes and compare a fresh isolated preview. Record the source SHA, base SHA, proposed paths and browser evidence on #95.
2. Obtain explicit approval before enabling the [controlled writer](PUBLIC_DOCS.md#publication-controls-and-recovery). Record the scheduled run, atomic commit, Pages deployment, matching `build-revision.txt` and production smoke checks. Confirm a repeat produces no commit or deployment.
3. For an authorized rollback, pause project publication and check for in-flight writers. Review a revert restoring the prior owned pages, metadata and manifest together. Preserve unrelated later updates, including statistics. Validate the restored build and record the new rollback commit, matching live revision and smoke results. Leave publication paused until reviewed.
