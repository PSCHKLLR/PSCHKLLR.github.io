---
title: Architecture
description: How the package advances network-derived time between synchronizations.
---

## Synchronization

The engine derives a UTC anchor from configured network time sources. Between successful syncs, it estimates the current UTC time from elapsed monotonic time.

## Reading time

A reading exposes freshness and estimated uncertainty alongside the UTC timestamp. Applications decide which readings are appropriate for their own use case. See the [published package](https://pub.dev/packages/flutter_true_time/versions/3.0.0) for the read contract.
