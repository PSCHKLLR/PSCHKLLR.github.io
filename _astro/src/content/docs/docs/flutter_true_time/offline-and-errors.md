---
title: Offline behavior and errors
description: Handle unavailable, stale, and restored time readings for flutter_true_time.
---

## While disconnected

An existing continuous monotonic anchor can continue to project UTC without the network. Its age and estimated uncertainty increase over time. `now()` requires an anchor inside the configured limits. `read()` can still return a stale reading, so check `availability` before using it for a time-sensitive decision. `estimate()` returns null when there is no continuous anchor.

## After a restart

Restoration requires opt-in persistence and evidence that the clock and boot epoch still match. The default providers can prove continuity on qualifying Android and Linux configurations. On iOS, macOS, Windows, and the web, plan for a fresh network sync after restart. See the [persistence policy](https://github.com/PSCHKLLR/flutter_true_time/blob/v3.0.0/docs/SPECIFICATION.md#persistence-and-restart-policy).

## When a read fails

Catch `TrueTimeException` around initialization, readiness waits, and reads. Show an unavailable or stale state appropriate to the operation. Use `forceResync()` for a deliberate retry and check its outcome. Keep system-wall-clock time separate from network-derived timestamps.
