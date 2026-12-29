# Scheduled pilot verification

[Issue #95](https://github.com/PSCHKLLR/PSCHKLLR.github.io/issues/95) records the completed live pilot. This record covers the offline rehearsal and live pilot for [#82](https://github.com/PSCHKLLR/PSCHKLLR.github.io/issues/82). Keep `PORTFOLIO_SYNC_APPROVED` unset. Owner approval covered one publication by PR merge and one read-only replay. The owner separately approved and merged the rollback. Recurring publication remains disabled.

## Repeat the rehearsal

Use the [validation environment](../../README.md#validate) with Git and Python 3.12. From the repository root run the focused rehearsal and then the complete suite.

```sh
python3 -m unittest discover -s .github/portfolio -p test_scheduled_pilot.py -v
python3 -m unittest discover -s .github/portfolio
```

[The rehearsal](test_scheduled_pilot.py) uses a temporary Git repository without a remote. It serves mocked Git trees, package and release records to the production resolver. It runs scheduled preparation, checks the change set, applies the verified bundle locally and compares Git trees after each revert. A separate recovery case refreshes both statistics snapshots after a simulated bad import.

| Simulated event | Expected changed paths |
| --- | --- |
| First stable release 3.10.0 | Add `_astro/src/content/docs/docs/sample/installation.md` and update `sync-manifest.json` and `project-metadata.json` in `_astro/src/data/` |
| Same release on the next schedule | None |
| Stable 3.11.0 without a notification | Modify the same three files once |
| Same 3.11.0 on the next schedule | None |
| Failed refresh or unapproved handoff | No change to the trusted checkout |
| Revert the update, then the initial import | Exact 3.10.0 tree, then the original local tree |
| Pause after a newer statistics commit | Restore the prior page, manifest and metadata. The disabled project produces no changes. |
| Resume with corrected 3.11.1 | Update only those three paths. Both newer statistics files survive. The replay is empty. |

## Operator acceptance

Use the [operator runbook](../../README.md#operate-project-documentation-sync) with the [case matrix](#coverage-by-parent-case). These are the boundaries of the evidence for [#96](https://github.com/PSCHKLLR/PSCHKLLR.github.io/issues/96).

| Area | Verified scope | Remaining decisions and limits |
| --- | --- | --- |
| TC01–TC12, TC14–TC17 | Offline fixtures exercise the resolver, validation and writer. The [pilot](#flutter-true-time-313-pilot) adds manual and scheduled previews, owner publication and replay. | The owner approved a one-time merge. Recurring writes remain off. A preview does not prove a live App write. |
| TC13 | [#129](https://github.com/PSCHKLLR/PSCHKLLR.github.io/pull/129) added the [optional workflow](RELEASE_NOTIFICATION.md). Mocked delivery and scheduled recovery passed. [Flutter True Time #145](https://github.com/PSCHKLLR/flutter_true_time/pull/145) and [#146](https://github.com/PSCHKLLR/flutter_true_time/pull/146) merged the opt-in caller and tests into source `trunk`. | [#113](https://github.com/PSCHKLLR/flutter_true_time/issues/113) still needs separate activation approval, an authorized stable release and live delivery and recovery evidence. |
| TC18 | [#130](https://github.com/PSCHKLLR/PSCHKLLR.github.io/pull/130) records [eligibility and deferrals](ENROLLMENT.md). The keypad trial broke three incoming links. | [Keypad #2](https://github.com/PSCHKLLR/secure_scramble_keypad/issues/2) has owner approval but awaits compatible docs and enrollment. Live Note Editor remains manual pending an approved public source. Interactive Sparkline needs a verified destination. KinConnect remains manual. |
| TC19–TC20 | The [live rollback](#production-rollback) verified Pages and all nine restored routes. The new offline rehearsal covers pausing, preserving later statistics and resuming after correction. | Live resumption requires fresh approval. The owner deferred the live Pages switch and return, accepting separate local fallback and production Actions checks. |

The [Actions deployment after #131](https://github.com/PSCHKLLR/PSCHKLLR.github.io/actions/runs/52192771399) passed production smoke and served `7b81eb2a0dac1a8d1d21cbed7f9531e1ac2a6fc0` at [the revision marker](https://pschkllr.github.io/build-revision.txt). The root fallback passed local link and Chromium checks. With simulated Pages API responses, the workflow source check allowed deployment only for `workflow`. Branch mode, an unknown source and an API error all withheld the deployment flag.

The [post-rollback scheduled preview](https://github.com/PSCHKLLR/PSCHKLLR.github.io/actions/runs/52179682541) staged 3.1.3 again and skipped both writers. While the site serves the restored local pages, a preview can keep proposing the same import. Review that diff before authorizing future writes.

### Independent review results

At [revision 7b81eb2](https://github.com/PSCHKLLR/PSCHKLLR.github.io/tree/7b81eb2a0dac1a8d1d21cbed7f9531e1ac2a6fc0), an independent Codex subagent followed the walkthrough below in a clean detached checkout using Python 3.12 and Node 24.22.3. It verified the deployment and marker above and ran the [focused rehearsal](#repeat-the-rehearsal), [fallback checks](../../README.md#emergency-pages-fallback) and [Astro validation](../../README.md#validate).

- All four rehearsal tests passed within the 60-test Python suite. The second project's local page blocked transfer until both hashes matched. The approved fixture recorded the correct owner and replayed without changes.
- The paused fixture restored the 3.10.0 installation page, manifest and metadata. Both newer statistics snapshots survived the repair and the corrected 3.11.1 update. The next schedule proposed no changes.
- The root site passed seven public link checks and Chromium navigation. Astro built 31 pages, passed 20 Node tests and 40 public link checks, and passed Chromium checks including search, clipboard and the custom 404. Live branch-mode 404 routing remains part of the deferred switch.

### Second-reader walkthrough

A second reader should follow the README from a clean checkout and record their results on #96. Use only local fixtures for destructive steps. Do not grant credentials or change production settings as part of this exercise.

1. Run the focused suite above. Trace the second project from collision rejection to approved hashes, then find its owner and the empty replay in the assertions.
2. Trace the pause and recovery case. Identify the verified revision, the two snapshots that stay newer, the three restored paths and the corrected version. Explain why a whole-tree reset would lose data.
3. Follow [the fallback procedure](../../README.md#emergency-pages-fallback) locally. Compare the root smoke test with the Astro build and theme smoke test. In [Portfolio checks](../workflows/portfolio.yml), identify the source check that gates artifact upload and deployment. Compare the revision marker to a successful production run.
4. Record the reader, revision, commands, observed results and any unresolved steps. Record any future live source switch separately from this local exercise.

## Coverage by parent case

| Case | Evidence and remaining work |
| --- | --- |
| TC01 | [Resolver](test_sync_projects.py) verifies the tag, commit and Git blob. The rehearsal checks the generated page, metadata and owner digest. |
| TC02 | Both scheduled replays return empty changes. [Writer tests](test_publication.py) cover the no-write path. See the [post-merge replay](#flutter-true-time-313-pilot). |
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
| TC13 | The rehearsal discovers 3.11.0 on schedule without any caller. [Notification tests](test_notify_release.py) cover the optional [transport](RELEASE_NOTIFICATION.md). Live caller verification remains with Flutter True Time #113. |
| TC14 | Simulated registry lag prevents replacement. Rendering tests distinguish documented and published versions and withhold the verified package link. |
| TC15 | Writer tests check validation dependencies and failure handling. A disposable build with an edited generated file was rejected during #90. |
| TC16 | Writer tests reject missing or expired credentials and branch protection conflicts. Node tests check the App installation scope. |
| TC17 | A second project's existing page blocks the entire candidate until both reviewed hashes match. Local MDX is excluded from handoff. |
| TC18 | The rehearsal adds another repository through configuration with the same resolver and writer. Review the [sidebar and local overview](PUBLIC_DOCS.md#check-the-static-documentation) separately for real onboarding. |
| TC19 | [Pages verified the integration revision](https://github.com/PSCHKLLR/PSCHKLLR.github.io/actions/runs/49940133253). The [3.1.3 pilot](#flutter-true-time-313-pilot) verified the exact owner-merged revision in production. |
| TC20 | Local reverts restored both fixture trees and the exact pre-pilot tree. The [live rollback](#production-rollback) restored all nine pages. |

## Flutter True Time v3.1.2 review

At [portfolio base 3206d65](https://github.com/PSCHKLLR/PSCHKLLR.github.io/tree/3206d6508d768e6ab4e291a23165c29c05d5d97c), all nine mapped pages have local owners. The [stable tag](https://github.com/PSCHKLLR/flutter_true_time/tree/b8a61cfd7273a9970af18703451931300986a33e/docs/public) contains all nine files. Its package version and SDK constraints agree with [pub.dev](https://pub.dev/packages/flutter_true_time/versions/3.1.2).

**Hold the handoff.** The [installation command](https://github.com/PSCHKLLR/flutter_true_time/blob/b8a61cfd7273a9970af18703451931300986a33e/docs/public/installation.md) pins 3.1.1. The [migration guide](https://github.com/PSCHKLLR/flutter_true_time/blob/b8a61cfd7273a9970af18703451931300986a33e/docs/public/migration.md) ends at 3.1.1 and omits the [3.1.2 validation changes](https://github.com/PSCHKLLR/flutter_true_time/blob/b8a61cfd7273a9970af18703451931300986a33e/CHANGELOG.md#312). Recheck the next compatible stable release and recompute both hashes for every destination before reviewing ownership.

The scheduled rehearsal now includes a stale exact install pin while GitHub and pub.dev agree. The importer checks direct `flutter pub add package:x.y.z` and `dart pub add package:x.y.z` commands in code blocks on the mapped installation page. Review prose, links, version ranges, other command forms and example compatibility separately.

### Offline rehearsal with corrected source pages

The published package and documentation came from separate revisions. Keep the stable import blocked until a compatible release contains the reviewed pages.

- **Portfolio** — [ebd6802](https://github.com/PSCHKLLR/PSCHKLLR.github.io/tree/ebd68023c46cef7d4be00bf019af803d82d4f89d) plus the manifest typing fix and strategy checks. A populated JSON manifest exposed a TypeScript error that an empty manifest hid. Astro now checks the imported string against the reviewed registry at runtime.
- **Package** — The [3.1.2 archive](https://pub.dev/packages/flutter_true_time/versions/3.1.2) matched pub.dev SHA-256 `df0c9e69f4ec1f37b8580ad15f1d3178c4b74ff4e36b9d8da43c5ae1b2c3a016`. All 26 files in `lib/` and `example/lib/` matched the tag. SDK constraints agreed. This check did not run Flutter or test a device.
- **Documentation** — [Merged corrections](https://github.com/PSCHKLLR/flutter_true_time/pull/137) retained all 24 existing source headings. The build rejected package identifiers in four page descriptions. [PR #138](https://github.com/PSCHKLLR/flutter_true_time/pull/138) corrected those fields at [c259245](https://github.com/PSCHKLLR/flutter_true_time/tree/c259245c61d4a88a6efdd185a5d830c3587007b6/docs/public).

In a disposable checkout, load the nine registry paths from the documentation commit above. Run `transform` and `prepare` with a branch fixture pinned to that commit, a null documentation version and separate 3.1.2 release and package facts. Use temporary matching hash pairs only in the fixture. The real registry stays on disabled `latest-release`. This exercise skips remote resolution and both publication jobs.

1. The first transfer failed without handoff hashes. The simulated transfer changed nine Markdown pages, the manifest and metadata. The two local MDX pages stayed intact. Replaying the same candidate produced no writes or removals.
2. All 55 Python tests, Astro check, the 31-page build, 20 Node tests, internal links and Chromium smoke checks passed. At 320, 390 and 1440 px all nine topics fit the viewport, linked to the pinned source and showed **Unreleased** alongside pub.dev 3.1.2. Copying the installation command returned `flutter pub add flutter_true_time:3.1.2`.
3. Reverting the fixture restored the exact pre-import Git tree including the registry. Astro check, build, Node tests and internal links passed again.

<details>
<summary>Offline SHA-256 comparison by destination topic</summary>

These hashes identify this rehearsal only. Recompute them against the eventual release and current local files before requesting approval.

```text
topic               local SHA-256                                                     preview SHA-256
api                 4399e33834ab6c9aadae5d942024ab24dc9f4888f9b837b185b641fc63492ad5  aed88bb3cc2b0f27cef2a5d181c12d4022b284f248060f45f898bcf7b2d80354
architecture        4d981ec44df81c6289f070d6b2883c7f09a39e6b76b648f719721b8f34e79b54  59ba893e71e74b2d632c36d022e4e6020854d6ea4b3c0efc946945098024ea3e
changelog           25149d7e40d561c952bf4772ed0461d50570f6ddce6703139c4c7cfa87b55d12  f0c85de7e3cf018ac524ce6158ee6736fbf0a4d2821a1bdfefb26b1642c7369a
configuration       6250630dd9a5ea46236a1c9cdd74ae82708c716d709ce79e4c2630fea4500653  40d945c7fe4993a0cda3164578cc354de001688911e8cb365d22c5a1b0a09cf7
examples            1d349f60ac79ca94e95c8d8351b9866d699f288561788c7909bbf6fe6e2bd999  5f36eee1fea6367bd65e86211500f66880308510abb6e4b1c94da51f1bb21cda
installation        c3d5e50562c232e024db1e2337863053d7613c9c7c0ba0dbfe3332ecd7a9ba37  fa3eb87d3f7ca64518ce45c9cace1a499e98b43fd5ef98c8146b71e008d407e0
offline-and-errors  f8f35168bc35d76cef98cdbdc8589f0addde51564efc684fc6bd83bc268b05f7  99c7fc33ddc0565ca5ef5c2a145410a16048bcfe83f51f17b7b36f54b654c6e8
platform-support    f91793919de187128d9a1705ac8f5120ea3ced0b3ee977550b331296b28b723f  66440f5161c524103786756690247bdb0b1b671d06681325d2cba45ea990f517
quick-start         0fab991bcff5dfee419340e6b9d46d9d2b7372f8e49cdb0958629446417cc2f0  20cf0268f9ad479b478108a24ff3bdbe8b61db88b969581d2b1b637b46be3725
```

</details>

## Flutter True Time 3.1.3 pilot

The [stable source](https://github.com/PSCHKLLR/flutter_true_time/tree/8d9e0d8a7339859ab328f1fed61c3cf671d05ce2/docs/public) and [pub.dev release](https://pub.dev/packages/flutter_true_time/versions/3.1.3) agreed. [#123](https://github.com/PSCHKLLR/PSCHKLLR.github.io/pull/123) recorded the [nine hash pairs](handoffs.json). [#124](https://github.com/PSCHKLLR/PSCHKLLR.github.io/pull/124) enabled previews.

- The [manual preview](https://github.com/PSCHKLLR/PSCHKLLR.github.io/actions/runs/52059834071), [first scheduled preview](https://github.com/PSCHKLLR/PSCHKLLR.github.io/actions/runs/52064296567) and [second scheduled preview](https://github.com/PSCHKLLR/PSCHKLLR.github.io/actions/runs/52113928838) proposed the same nine Markdown topics, sync manifest and project metadata. Both write jobs skipped each time. The [read-only App audit](https://github.com/PSCHKLLR/PSCHKLLR.github.io/actions/runs/52059887209) passed.
- The owner merged [#126](https://github.com/PSCHKLLR/PSCHKLLR.github.io/pull/126) into `53bc375`. The merged tree matched the reviewed pilot tree. All nine previous and incoming SHA-256 digests matched the handoff. Both local MDX pages stayed intact.
- [Pages and production Chromium checks](https://github.com/PSCHKLLR/PSCHKLLR.github.io/actions/runs/52134836883) passed. The live build-revision.txt matched `f472152aaa131548aca0c2de1edc0af9ab59937d`. All nine live routes returned HTTP 200 and included 3.1.3 and their respective pinned source links.
- The [read-only replay](https://github.com/PSCHKLLR/PSCHKLLR.github.io/actions/runs/52135214221) on the same revision reported Flutter True Time 3.1.3 unchanged and proposed no file changes. Validation passed, both write jobs skipped, and no commit or deployment followed.
- A disposable checkout of the merge restored the exact first-parent tree with `git revert --no-commit -m 1 HEAD`. The restored tree passed 55 Python tests, Astro check, build, 20 Node tests and internal link checks. No revert was published.

## Production rollback

The [manual preview](https://github.com/PSCHKLLR/PSCHKLLR.github.io/actions/runs/49940202456) at `d8263ea` and [scheduled preview](https://github.com/PSCHKLLR/PSCHKLLR.github.io/actions/runs/49937622411) at `69a1365` passed with imports disabled. Neither exercised a live handoff.

The owner confirmed the publication variable was absent and merged [#128](https://github.com/PSCHKLLR/PSCHKLLR.github.io/pull/128). The [deployment and smoke tests](https://github.com/PSCHKLLR/PSCHKLLR.github.io/actions/runs/52136874452) passed. The live revision matched `0dffc82ecbb0243f5a7e1d392a90291d1bb65c0f`. All nine routes returned HTTP 200, the installation command returned to 3.0.0 and the directory retained its switcher and both quick starts. The restored pages, metadata and manifest matched the pre-pilot files byte for byte.

For an authorized rollback, pause project publication and check for in-flight writers. Review a revert restoring the prior owned pages, metadata and manifest together. Preserve unrelated later updates, including statistics. Validate the restored build and record the new rollback commit, matching live revision and smoke results. Leave publication paused until reviewed.
