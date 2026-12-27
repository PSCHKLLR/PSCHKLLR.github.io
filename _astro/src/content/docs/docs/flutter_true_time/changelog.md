---
title: Releases and changelog
description: Flutter True Time release notes and migration steps for HTTPS sources, saved anchors, and the TrueTime API.
---

These notes cover the [published 3.0.0 package](https://pub.dev/packages/flutter_true_time/versions/3.0.0). See [installation](/docs/flutter_true_time/installation/) for the SDK requirements.

## 3.0.0 release notes

- HTTPS source IDs are opaque, and transport diagnostics omit the configured request URI.
- Synchronization can still succeed when an independent quorum remains after excluding a sample with unsupported projected uncertainty or a sample paired with a monotonic timestamp ahead of receipt.
- The NTP client keeps waiting for a valid reply after discarding an invalid datagram, within the original deadline.
- Failures while cancelling injected scheduler tasks are contained so synchronization, lifecycle transitions, and disposal can complete.
- The optional `retryBootEpoch()` API retries boot-epoch verification without discarding a healthy live reading. It requires a clock and provider that support verified boot continuity. See the [API reference](/docs/flutter_true_time/api/#retry-boot-verification) and [offline behavior](/docs/flutter_true_time/offline-and-errors/#retry-boot-verification).

## Migrate to 3.0.0

1. **Update code that uses HTTPS source IDs.** Change comparisons, logs, or displays that expect the ID to contain the original URL. Use your own labels if your app needs a readable name for each endpoint.
2. **Plan for one fresh sync after upgrade.** Anchors saved under the previous HTTPS source identity need fresh synchronization before they can be restored on a later launch. If the first launch after upgrade is offline and the app has no usable anchor, wait for connectivity and sync before using strict reads. See [readiness and errors](/docs/flutter_true_time/offline-and-errors/).
3. **Update cross-origin Web endpoints.** Return `Age: 0` on HEAD responses and expose both `Date` and `Age` through CORS, for example with `Access-Control-Expose-Headers: Date, Age`. The endpoint must allow the app's origin and return `Cache-Control: no-store`. Native and same-origin responses may omit `Age`. See [browser configuration](/docs/flutter_true_time/platform-support/#browser-configuration).

## Migrate from 1.x

Version 2.0.0 introduced these breaking renames, which also apply when upgrading directly to 3.0.0.

<div class="reference-pairs type-renames">

| Through 1.0.0 | From 2.0.0 |
| --- | --- |
| `TrustedTime` | `TrueTime` |
| `TrustedTimeEngine` | `TrueTimeEngine` |
| `TrustedTimeConfig` | `TrueTimeConfig` |
| `TrustedTimeException` | `TrueTimeException` |

</div>

Replace references to the old types in app code and tests. The rename kept the package imports, method names, and persisted anchor schema v2. If you are jumping to 3.0.0, also follow the HTTPS migration steps above.

## Migrate from the trusted_time package

Update your dependency and import to `flutter_true_time` and `package:flutter_true_time/flutter_true_time.dart`. For the injectable engine, use `package:flutter_true_time/core.dart`. Follow the rename table for current APIs and review the [read and error contract](/docs/flutter_true_time/offline-and-errors/) and [persistence configuration](/docs/flutter_true_time/configuration/). The upstream migration guide covers changes required for custom sources, clocks, and stores.

## Release history and sources

- [Published versions on pub.dev](https://pub.dev/packages/flutter_true_time/versions)
- [Full changelog through 3.0.0](https://github.com/PSCHKLLR/flutter_true_time/blob/v3.0.0/CHANGELOG.md)
- [3.0.0 upgrade notes](https://github.com/PSCHKLLR/flutter_true_time/blob/v3.0.0/README.md#upgrading-to-300)
- [Migration guide](https://github.com/PSCHKLLR/flutter_true_time/blob/v3.0.0/docs/MIGRATION.md)
- [Compatibility and platform evidence](https://github.com/PSCHKLLR/flutter_true_time/blob/v3.0.0/docs/COMPATIBILITY.md)
- [GitHub source](https://github.com/PSCHKLLR/flutter_true_time/tree/v3.0.0)
- [Issue tracker](https://github.com/PSCHKLLR/flutter_true_time/issues)
