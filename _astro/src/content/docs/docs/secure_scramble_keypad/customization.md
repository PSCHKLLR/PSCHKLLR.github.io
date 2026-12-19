---
title: Customization
description: Build accessible digit and backspace buttons, an optional clear action and a privacy shield without bypassing keypad guards.
---

## Replace the keys

Use the supplied tap handlers so the widget can reject stale taps after a lifecycle change. This Material example accepts the controller and stable submit method from the [quick start](/docs/secure_scramble_keypad/quick-start/). Save it as `lib/custom_pad.dart` and call `customPad(controller, submit)` in place of the original keypad.

```dart title="lib/custom_pad.dart"
import 'package:flutter/material.dart';
import 'package:secure_scramble_keypad/secure_scramble_keypad.dart';

Widget customPad(
  KeypadController controller,
  Future<void> Function(String) submit,
) {
  return SecureScrambleKeypad(
    controller: controller,
    onCompleted: submit,
    maskSemantics: false,
    keyBuilder: (context, digit, tap, locked) => FilledButton(
      onPressed: locked ? null : tap,
      child: Text('$digit'),
    ),
    backspaceBuilder: (context, tap) => TextButton(
      onPressed: tap,
      child: const Text('Delete'),
    ),
    leftActionBuilder: (context) {
      final state = controller.value;
      final disabled = state.isLocked || state.enteredLength == 0;
      return TextButton(
        onPressed: disabled ? null : controller.clear,
        child: const Text('Clear'),
      );
    },
    screenCapturedBuilder: (context) => const Text(
      'Stop screen sharing to enter a new PIN.',
    ),
  );
}
```

## Preserve input guards

- `keyBuilder` receives the current digit, a tap callback and a disabled flag. Use the current callback on each rebuild. Calling `addDigit` directly skips widget checks and haptics.
- `backspaceBuilder` receives a nullable callback. Passing it through disables Delete when the entry is empty or locked. The widget provides the Backspace semantics label.
- `leftActionBuilder` owns its action and lock checks. The example disables Clear during submission. An empty cell is the default.
- `screenCapturedBuilder` replaces the grid during reported capture. Its live region should give a short recovery instruction without account or PIN details.

## Check accessibility

With masking enabled, screen readers hear the same label on every digit. In this example, `maskSemantics: false` lets the buttons announce their visible digits. Explain the audible disclosure risk and let users choose a private listening environment. Try TalkBack and VoiceOver with large text, a changed digit order and disabled controls. Verify the current labels and listen for the shield announcement. Avoid using color or vibration alone to convey rejection.
