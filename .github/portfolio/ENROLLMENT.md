# Portfolio enrollment review

[Issue #94](https://github.com/PSCHKLLR/PSCHKLLR.github.io/issues/94) follows the [pilot rollback](https://github.com/PSCHKLLR/PSCHKLLR.github.io/pull/128). This review uses [portfolio revision 0dffc82](https://github.com/PSCHKLLR/PSCHKLLR.github.io/tree/0dffc82ecbb0243f5a7e1d392a90291d1bb65c0f). No project gains publishing permission from this record.

| Project | Decision | Next evidence |
| --- | --- | --- |
| Flutter True Time | Keep the existing latest-release preview configuration. The live rollback restored the prior 3.0.0 pages. | Review a fresh reconciliation before authorizing any new publication. Enabling scheduled publication can reapply the import. |
| Secure Scramble Keypad | Keep manual. The stable 1.1.0 candidate loses nine existing anchors. | Preserve the anchors in a compatible stable source, then review the four file pairs and obtain handoff approval. |
| Live Note Editor | Keep manual. The registry has no reviewed public repository or package mapping. | Check the native documentation sub-issue of #82 and obtain an approved public source, strategy and file list. |
| Interactive Sparkline Chart | Keep manual. The destination repository remains unverified. | Confirm the owner and exact public destination before reviewing documentation or release mappings. |
| KinConnect | Keep manual by owner policy. | Require explicit owner approval before source review. |

## Keypad dry run

The public [v1.1.0 release](https://github.com/PSCHKLLR/secure_scramble_keypad/releases/tag/v1.1.0) and [pub.dev package](https://pub.dev/packages/secure_scramble_keypad/versions/1.1.0) agreed. The production resolver pinned [the four public inputs](https://github.com/PSCHKLLR/secure_scramble_keypad/tree/adedae71aea33149650e5e2cb228f11ddad86fee/docs/public) at `adedae71aea33149650e5e2cb228f11ddad86fee`. Use only `latest-release` for this proposal. Do not switch to a branch if release checks fail.

| Input under docs/public | Existing route under /docs/secure_scramble_keypad/ | Missing heading IDs in the candidate |
| --- | --- | --- |
| index.md | technical-overview/ | `one-controller-per-entry`, `from-tap-to-submission`, `native-boundary` |
| installation.md | installation/ | `install-the-package`, `check-registration` |
| examples.md | examples/ | `pin-login`, `transaction-approval`, `customize-and-test-recovery` |
| platform-support.md | platform-support/ | `declared-platforms` |

1. In a disposable copy, enable only the keypad for this targeted test. Select the four files above and set `routeMap` for `docs/public/index.md` to `technical-overview`. Preserve the local overview and statistics MDX pages.
2. Run the resolver and transformer. The real ownership check rejected the first handoff. For evaluation only, supply the four local and incoming SHA-256 pairs in memory to `prepare`. Never copy these trial approvals into the registry or handoff file.
3. The candidate changed four Markdown files, the sync manifest and project metadata. A repeat with the same inputs proposed zero changes. Other projects, local MDX pages and statistics snapshots stayed intact.
4. Astro check, the 31-page build and 20 Node tests passed. Compare rendered heading IDs against the original build as well as running `validate.py --root _astro/dist --project-links`. Internal validation failed on three links before public link verification.

| Referring page | Missing destination |
| --- | --- |
| API | `technical-overview/#from-tap-to-submission` |
| Changelog | `installation/#install-the-package` |
| Lifecycle and errors | `installation/#check-registration` |

Every proposed page loses at least one existing heading. Retain all four current pages until the stable candidate preserves deep links and passes the full [public documentation checks](PUBLIC_DOCS.md). Check the published installation instructions, Android and iOS examples, privacy limitations and rights to republish before accepting ownership. A release notification is optional and cannot override these checks.
