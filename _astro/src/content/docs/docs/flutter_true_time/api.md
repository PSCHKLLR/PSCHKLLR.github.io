---
title: API reference
description: Common Flutter facade methods and types in Flutter True Time 3.0.0.
---

## Initialization and readiness

<div class="reference-pairs">

| API | Behavior in 3.0.0 |
| --- | --- |
| `initialize(...)` | Sets up the facade and starts initialization. Wait for readiness before requiring an in-policy reading. |
| `waitUntilReady({timeout})` | Returns a ready `TimeReading` within the supplied wait or throws. The default wait is five seconds. |

</div>

## Reading time

<div class="reference-pairs">

| API | Behavior in 3.0.0 |
| --- | --- |
| `now()`, `nowUnixMs()`, `nowIso()` | Return UTC in the requested representation and throw when a ready reading is unavailable. |
| `read()` | Returns the reading and its evidence, including stale readings. Throws if continuity is unavailable. |
| `estimate()` | Returns a ready or stale reading, or null when no continuous anchor exists. |

</div>

A `TimeReading` includes UTC, availability, anchor age, uncertainty, source IDs, provider groups, and whether the anchor was restored. A correction can move UTC backward. Use a monotonic timer for durations and an application-level identifier for ordering.

## Synchronization

<div class="reference-pairs">

| API | Behavior in 3.0.0 |
| --- | --- |
| `status`, `events` | Expose availability, synchronization state and diagnostics. |
| `forceResync()` | Starts or joins a synchronization cycle and returns its outcome. |
| [`retryBootEpoch()`](#retry-boot-verification) | Checks for verified boot evidence without starting a network sync. |

</div>

### Retry boot verification

After initialization, call `await TrueTime.retryBootEpoch()` or use `retryBootEpoch()` on a `TrueTimeEngine` instance. Both return `Future<bool>`. Calling the facade before initialization throws `TrueTimeException`.

- `true` means verified boot evidence is available for the current period of continuous clock operation. It does not tell you whether a time reading is fresh.
- `false` means persistence is disabled, evidence is unavailable, or clock continuity changed during the check.

Concurrent calls share one lookup bounded by the source timeout. See [when to retry offline](/docs/flutter_true_time/offline-and-errors/#retry-boot-verification) and the [3.0.0 engine implementation](https://github.com/PSCHKLLR/flutter_true_time/blob/v3.0.0/lib/src/engine.dart#L227-L240).

## Disposal

<div class="reference-pairs">

| API | Behavior in 3.0.0 |
| --- | --- |
| `dispose()` | Releases timers and lifecycle observation. Await it before reinitializing. |

</div>

See the [published package API](https://pub.dev/documentation/flutter_true_time/3.0.0/) and the [release facade source](https://github.com/PSCHKLLR/flutter_true_time/blob/v3.0.0/lib/src/facade.dart).
