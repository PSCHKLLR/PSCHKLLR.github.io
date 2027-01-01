---
title: Architecture
description: How the package advances network-derived time between synchronizations.
---

## Synchronization

The engine derives a UTC anchor from configured network time sources. It collects source evidence within a bounded synchronization cycle and checks the configured source and provider requirements. Between successful syncs, it estimates the current UTC time from elapsed monotonic time. See the [synchronization methods](/docs/flutter_true_time/api/#synchronization) for the facade calls and boot verification.

## Reading time

A reading exposes freshness and estimated uncertainty alongside the UTC timestamp. Applications decide which readings are appropriate for their own use case. See the [published package](https://pub.dev/packages/flutter_true_time/versions/3.0.0) for the read contract and the [reading time methods](/docs/flutter_true_time/api/#reading-time) for the facade calls.

## Clock limits

A new sync can correct UTC in either direction. The app can use the reading's uncertainty and freshness to decide whether its policy is satisfied. The release does not authenticate NTP with NTS and does not modify the operating system clock. See the [release specification](https://github.com/PSCHKLLR/flutter_true_time/blob/v3.0.0/docs/SPECIFICATION.md#state-and-synchronization).
