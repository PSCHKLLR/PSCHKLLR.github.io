---
title: Examples
description: Connect a login prompt or transaction approval to an asynchronous verifier, show a safe retry message and discard stale results.
---

## PIN login

Start with the [six-digit app](/docs/secure_scramble_keypad/quick-start/). To connect a real verifier, save the function below as `lib/verify_entry.dart`. Pass in your app’s authenticated request and a callback that continues only while the prompt is current. The verifier returns true for approval and false for rejection.

```dart title="lib/verify_entry.dart"
import 'dart:async';
import 'package:secure_scramble_keypad/secure_scramble_keypad.dart';

Future<void> verifyEntry({
  required String pin,
  required KeypadController controller,
  required Future<bool> Function(String) verify,
  required bool Function() isCurrent,
  required void Function() onApproved,
}) async {
  final revision = controller.privacyRevision;
  bool active() =>
      isCurrent() && controller.privacyRevision == revision;
  final bool approved;
  try {
    approved = await verify(pin).timeout(const Duration(seconds: 15));
  } on TimeoutException {
    if (active()) controller.setError('Check request status.');
    return;
  } on Exception {
    if (active()) controller.setError('Unable to verify PIN.');
    return;
  }
  if (!active()) return;
  if (!approved) {
    controller.setError('PIN rejected.');
    return;
  }
  controller.lock();
  onApproved();
}
```

Return the future from your stable submit method. Use the current route, mounted state and request identity in `isCurrent`. The revision check also ignores results after capture or a lifecycle clear. Dispose the controller as the successful route closes. If the route stays open, release its manual lock only when a new entry is authorized.

The [sample login screen](https://github.com/PSCHKLLR/secure_scramble_keypad/blob/a422fe615a7904c06ed74c4f26c4dd3f4ea4e819/example/lib/screen/pin_login_screen.dart) demonstrates masked progress and retry with a local demo verifier. Keep actual credential checks and rate limiting in the trusted service.

## Transaction approval

Before showing a [confirmation sheet](https://github.com/PSCHKLLR/secure_scramble_keypad/blob/a422fe615a7904c06ed74c4f26c4dd3f4ea4e819/example/lib/screen/transaction_approval_sheet.dart), display the recipient and amount for review. Give the sheet a separate controller. Bind its verifier to one pending transaction ID. Invalidate the request when the user edits the transfer or dismisses the sheet. Close the sheet on confirmed approval.

A timeout ends the local wait while the remote request may still complete. Check its status by ID before retrying. Use a server-side idempotency key to prevent duplicate transfers. Never send a second payment solely because the keypad unlocked.

## Customize and test recovery

Try the [custom buttons and shield](/docs/secure_scramble_keypad/customization/). With a fake verifier, reject the first attempt and delay the next one. Check that Delete is disabled during submission, a rejected PIN leaves a safe message, and the next accepted digit dismisses it. Background the app during verification and confirm an old result cannot approve a new prompt.
