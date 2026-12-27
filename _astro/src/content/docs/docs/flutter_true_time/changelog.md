---
title: "Releases and changelog"
description: "Flutter True Time release notes and migration steps for HTTPS sources, saved anchors, and the TrueTime API."
---

These notes cover the [3.1.3 package](https://pub.dev/packages/flutter_true_time/versions/3.1.3). See [installation](/docs/flutter_true_time/installation/) for the SDK requirements.

## Upgrade from 3.1.2 to 3.1.3

No API or saved anchor migration is required. If your app handles sync failures, check for `staleRefresh`. The previous reading can still be ready. Sample it again before use. Automatic refresh retries with backoff.

For custom sources, include synchronous setup in the [source timeout](/docs/flutter_true_time/configuration/#sources-and-storage). The Android library no longer sets its own Gradle version. Use the Flutter package version in `pubspec.yaml`.

## Upgrade from 3.1.1 to 3.1.2

Check custom sources before upgrading. Each source ID must contain at least one non-whitespace character. If you enable persistence, your clock must also report a nonempty domain. The engine throws `ArgumentError` during setup if either check fails. Valid IDs and existing v2 anchors need no migration.

For Linux guests and containers, review [clock continuity after a pause or restore](/docs/flutter_true_time/platform-support/#linux-clock-continuity).

## Upgrade from 3.0.0 to 3.1.1

Existing event switches and implementations still work. A valid v2 anchor from 3.0.0 remains eligible under the same policy, clock domain, verified epoch and namespace.

- To inspect rejected restores or read advisory metadata, see [offline behavior](/docs/flutter_true_time/offline-and-errors/#after-a-restart). If you use selective imports, include `TrueTimeEnginePersistence` for those engine methods and `SecureAnchorStoreRecovery` for explicit recovery of a corrupt record. Recovery preserves ambiguous data.
- On Android, secure storage now sets `resetOnError` and `migrateOnAlgorithmChange` to false. Plan any required cipher migration in the app. Review [writer coordination](/docs/flutter_true_time/configuration/#sources-and-storage) before sharing a store.
- In 3.1.1, a failed refresh sample preserves a valid anchor. Conflicting endpoint aliases are excluded regardless of response order. Long browser timers no longer fire immediately.

## 3.0.0 release notes

- HTTPS source IDs are opaque, and transport diagnostics omit the configured request URI.
- Synchronization can still succeed when an independent quorum remains after excluding a sample with unsupported projected uncertainty or a sample paired with a monotonic timestamp ahead of receipt.
- The NTP client keeps waiting for a valid reply after discarding an invalid datagram, within the original deadline.
- Failures while cancelling injected scheduler tasks are contained so synchronization, lifecycle transitions, and disposal can complete.
- The optional `retryBootEpoch()` API retries boot-epoch verification without discarding a healthy live reading. It requires a clock and provider that support verified boot continuity. See the [API reference](/docs/flutter_true_time/api/#retry-boot-verification) and [offline behavior](/docs/flutter_true_time/offline-and-errors/#retry-boot-verification).

## Migrate to 3.0.0

1. **Update code that uses HTTPS source IDs.** Change comparisons, logs, or displays that expect the ID to contain the original URL. Use your own labels if your app needs a readable name for each endpoint.
1. **Plan for one fresh sync after upgrade.** Anchors saved under the previous HTTPS source identity need fresh synchronization before they can be restored on a later launch. If the first launch after upgrade is offline and the app has no usable anchor, wait for connectivity and sync before using strict reads. See [readiness and errors](/docs/flutter_true_time/offline-and-errors/).
1. **Update cross-origin Web endpoints.** Return `Age: 0` on HEAD responses and expose both `Date` and `Age` through CORS, for example with `Access-Control-Expose-Headers: Date, Age`. The endpoint must allow the app's origin and return `Cache-Control: no-store`. Native and same-origin responses may omit `Age`. See [browser configuration](/docs/flutter_true_time/platform-support/#browser-configuration).

## Migrate from 1.x

Version 2.0.0 introduced these breaking renames, which also apply when upgrading directly to 3.1.3.

| Through 1.0.0          | From 2.0.0          |
| ---------------------- | ------------------- |
| `TrustedTime`          | `TrueTime`          |
| `TrustedTimeEngine`    | `TrueTimeEngine`    |
| `TrustedTimeConfig`    | `TrueTimeConfig`    |
| `TrustedTimeException` | `TrueTimeException` |

Replace references to the old types in app code and tests. The rename kept the package imports, method names, and persisted anchor schema v2. Also follow the HTTPS migration steps above.

## Migrate from the trusted_time package

Update your dependency and import to `flutter_true_time` and `package:flutter_true_time/flutter_true_time.dart`. For the injectable engine, use `package:flutter_true_time/core.dart`. Follow the rename table for current APIs and review the [read and error contract](/docs/flutter_true_time/offline-and-errors/) and [persistence configuration](/docs/flutter_true_time/configuration/). The migration guide below covers changes required for custom sources, clocks, and stores.

## Release history and sources

- [Published versions on pub.dev](https://pub.dev/packages/flutter_true_time/versions)
- [Full changelog through 3.1.3](https://github.com/PSCHKLLR/flutter_true_time/blob/8d9e0d8a7339859ab328f1fed61c3cf671d05ce2/CHANGELOG.md)
- [3.0.0 upgrade notes](https://github.com/PSCHKLLR/flutter_true_time/blob/8d9e0d8a7339859ab328f1fed61c3cf671d05ce2/README.md#upgrading-to-300)
- [Migration guide](https://github.com/PSCHKLLR/flutter_true_time/blob/8d9e0d8a7339859ab328f1fed61c3cf671d05ce2/docs/MIGRATION.md)
- [Issue tracker](https://github.com/PSCHKLLR/flutter_true_time/issues)
- [3.1.3 source](https://github.com/PSCHKLLR/flutter_true_time/tree/v3.1.3)

PSCHKLLR maintains flutter_true_time independently. Its design and API draw on trusted_time. See the [project license](https://github.com/PSCHKLLR/flutter_true_time/blob/8d9e0d8a7339859ab328f1fed61c3cf671d05ce2/LICENSE) and [full third-party notices](https://github.com/PSCHKLLR/flutter_true_time/blob/8d9e0d8a7339859ab328f1fed61c3cf671d05ce2/THIRD_PARTY_NOTICES.md), including Copyright (c) 2026 TrustedTime Contributors and Copyright 2024-2026 Sahad2701.
