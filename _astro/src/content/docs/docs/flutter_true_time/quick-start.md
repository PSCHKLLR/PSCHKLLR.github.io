---
title: Quick start
description: Initialize the package and wait for a usable time reading.
---

## Read the clock on a native platform

Install the [published release](/docs/flutter_true_time/installation/) and call this function from your app after its startup. The readiness wait returns a reading already sampled against the current policy.

```dart frame="terminal" title="Dart"
import 'package:flutter/widgets.dart';
import 'package:flutter_true_time/flutter_true_time.dart';

Future<void> logNetworkTime() async {
  WidgetsFlutterBinding.ensureInitialized();
  try {
    await TrueTime.initialize();
    final reading = await TrueTime.waitUntilReady();
    debugPrint(reading.utc.toIso8601String());
    debugPrint('Estimated uncertainty: ${reading.uncertainty}');
  } on TrueTimeException catch (error) {
    debugPrint('Network time unavailable: ${error.code}');
  }
}
```

Call `TrueTime.dispose()` when your app no longer needs the shared clock. If you need a reading later, sample it again and check its availability. Browser apps need [explicit web sources](/docs/flutter_true_time/platform-support/#browser-configuration).
