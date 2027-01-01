---
title: Offline behavior and errors
description: Handle unavailable, stale, and restored time readings for Flutter True Time.
---

## While disconnected

An existing continuous monotonic anchor can continue to project UTC without the network. Its age and estimated uncertainty increase over time. `now()` requires an anchor inside the configured limits. `read()` can still return a stale reading, so check `availability` before using it for a time-sensitive decision. `estimate()` returns null when there is no continuous anchor. See the [reading time methods](/docs/flutter_true_time/api/#reading-time).

## After a restart

Restoration requires opt-in persistence and evidence that the clock and boot epoch still match. The default providers can prove continuity on qualifying Android and Linux configurations. On iOS, macOS, Windows, and the web, plan for a fresh network sync after restart. See the [persistence policy](https://github.com/PSCHKLLR/flutter_true_time/blob/v3.0.0/docs/SPECIFICATION.md#persistence-and-restart-policy), [initialization and readiness methods](/docs/flutter_true_time/api/#initialization-and-readiness), and [synchronization methods](/docs/flutter_true_time/api/#synchronization).

## Retry boot verification

If persistence is enabled and the boot provider was temporarily unavailable, call [`TrueTime.retryBootEpoch()`](/docs/flutter_true_time/api/#retry-boot-verification) while the app is running. This works offline and preserves a usable live reading. The clock must include sleep time and support boot verification. The provider must supply valid evidence for that clock’s domain.

A later successful sync can save the recovered evidence for the next launch. If you have already restarted without a usable anchor, wait for connectivity and use `forceResync()` to request network time. Retrying boot verification alone cannot supply a missing time reading.

## When a read fails

Catch `TrueTimeException` around initialization, readiness waits, and reads. Show an unavailable or stale state appropriate to the operation. Use `forceResync()` for a deliberate retry and check its outcome. Keep system-wall-clock time separate from network-derived timestamps. See [initialization and readiness](/docs/flutter_true_time/api/#initialization-and-readiness) and [reading time](/docs/flutter_true_time/api/#reading-time).
