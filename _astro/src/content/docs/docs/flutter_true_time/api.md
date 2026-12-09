---
title: API reference
description: Common Flutter facade methods and types in flutter_true_time 3.0.0.
---

| API | Behavior in 3.0.0 |
| --- | --- |
| `initialize(...)` | Sets up the facade and starts initialization. Wait for readiness before requiring an in-policy reading. |
| `waitUntilReady({timeout})` | Returns a ready `TimeReading` within the supplied wait or throws. The default wait is five seconds. |
| `now()`, `nowUnixMs()`, `nowIso()` | Return UTC in the requested representation and throw when a ready reading is unavailable. |
| `read()` | Returns the reading and its evidence, including stale readings. Throws if continuity is unavailable. |
| `estimate()` | Returns a ready or stale reading, or null when no continuous anchor exists. |
| `status`, `events` | Expose availability, synchronization state and diagnostics. |
| `forceResync()` | Starts or joins a synchronization cycle and returns its outcome. |
| `dispose()` | Releases timers and lifecycle observation. Await it before reinitializing. |

A `TimeReading` includes UTC, availability, anchor age, uncertainty, source IDs, provider groups, and whether the anchor was restored. A correction can move UTC backward. Use a monotonic timer for durations and an application-level identifier for ordering.

See the [published package API](https://pub.dev/documentation/flutter_true_time/3.0.0/) and the [release facade source](https://github.com/PSCHKLLR/flutter_true_time/blob/v3.0.0/lib/src/facade.dart).
