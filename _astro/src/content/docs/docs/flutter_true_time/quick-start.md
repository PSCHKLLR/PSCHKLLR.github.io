---
title: Quick start
description: Initialize the package and wait for a usable time reading.
---

## Read the clock

After installing the package and initializing Flutter, use the API documented in the [published release](https://pub.dev/packages/flutter_true_time/versions/3.0.0).

```dart
import 'package:flutter_true_time/flutter_true_time.dart';

await TrueTime.initialize();
await TrueTime.waitUntilReady();
final reading = TrueTime.read();
```

Initialization can start a sync before the clock is ready. Await readiness, handle `TrueTimeException` at the call site, and inspect freshness and uncertainty for time-sensitive decisions.
