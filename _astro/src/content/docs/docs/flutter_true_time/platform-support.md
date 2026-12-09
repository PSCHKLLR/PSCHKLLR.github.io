---
title: Platform support
description: Platforms declared by the published Flutter plugin.
---

## Declared platforms

The published Flutter plugin declares Android, iOS, Linux, macOS, web, and Windows support.

## Platform differences

Check the [compatibility matrix](https://github.com/PSCHKLLR/flutter_true_time/blob/v3.0.0/docs/COMPATIBILITY.md) and [validation record](https://github.com/PSCHKLLR/flutter_true_time/blob/v3.0.0/docs/VALIDATION.md) for environment and feature coverage.

## Browser configuration

Provide at least two independent HTTPS sources. They must accept HEAD and expose the `Date` response header to browser code. Cross-origin sources must send `Age: 0` and expose `Age` through CORS. Configure `Cache-Control: no-store` and normal TLS verification. The released client excludes redirects, cached responses, and inadequate evidence.

The Android bridge declares network access. Sandboxed macOS apps need the network client entitlement. For restart behavior, see [offline behavior and errors](/docs/flutter_true_time/offline-and-errors/).
