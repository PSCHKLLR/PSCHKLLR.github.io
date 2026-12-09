---
title: Configuration
description: Configure freshness, synchronization and persistence for flutter_true_time 3.0.0.
---

## Read policy

`TrueTime.initialize(config: const TrueTimeConfig(...))` accepts a policy for source collection and reading freshness. The 3.0.0 defaults are a 30-minute foreground refresh interval, a 3-second source timeout, a 5-second synchronization deadline, at least two sources from two named provider groups, a 24-hour maximum anchor age, a 5-second maximum uncertainty, and a 100 ppm drift budget.

Choose the limits for your application's tolerance of stale data. The uncertainty is an estimate under the configured assumptions.

## Sources and storage

Native clients use the built-in NTP sources when `sources` is omitted. Web clients must provide independent HTTPS Date sources that meet the [browser requirements](/docs/flutter_true_time/platform-support/#browser-configuration).

The default clock anchor is in memory. Enable storage with a `PersistenceConfig` using an application-specific namespace, and use one writer per namespace across engines, isolates, and processes. Reinitializing the facade with incompatible options requires an awaited `TrueTime.dispose()` first.

For the exact configuration parameters, see the [3.0.0 facade](https://github.com/PSCHKLLR/flutter_true_time/blob/v3.0.0/lib/src/facade.dart) and [configuration model](https://github.com/PSCHKLLR/flutter_true_time/blob/v3.0.0/lib/src/models.dart).
