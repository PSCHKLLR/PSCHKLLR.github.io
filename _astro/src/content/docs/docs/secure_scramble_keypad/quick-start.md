---
title: Quick start
description: Run a Flutter PIN prompt that displays progress, waits for a six-digit submission and disposes its keypad controller.
---

## Run a six-digit keypad

After [installation](/docs/secure_scramble_keypad/installation/), replace `lib/main.dart` in a test app with this example. Run `flutter run` on Android or iOS. Use dummy digits only. The callback simulates a delay and confirms receipt without authenticating anyone.

```dart title="lib/main.dart"
import 'package:flutter/material.dart';
import 'package:secure_scramble_keypad/secure_scramble_keypad.dart';

void main() => runApp(const MaterialApp(home: PinScreen()));

class PinScreen extends StatefulWidget {
  const PinScreen({super.key});

  @override
  State<PinScreen> createState() => _PinScreenState();
}

class _PinScreenState extends State<PinScreen> {
  final controller = KeypadController(pinLength: 6);

  Future<void> submit(String pin) async {
    await Future<void>.delayed(const Duration(seconds: 1));
    if (!mounted) return;
    ScaffoldMessenger.of(context).showSnackBar(
      const SnackBar(content: Text('Demo entry received')),
    );
  }

  @override
  void dispose() {
    controller.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: SafeArea(
        child: Center(
          child: SingleChildScrollView(
            child: SizedBox(
              width: 300,
              child: Column(
                children: [
                  ValueListenableBuilder<KeypadState>(
                    valueListenable: controller,
                    builder: (context, state, _) => Text(
                      state.errorMessage ??
                          '${state.enteredLength} of 6 digits',
                    ),
                  ),
                  SecureScrambleKeypad(
                    controller: controller,
                    onCompleted: submit,
                    scrambleAfterEveryTap: true,
                    maskSemantics: false,
                  ),
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }
}
```

## Check the interaction

Enter a leading zero, delete it and enter six digits. The counter advances after each accepted digit. The layout can change after a digit. During the one-second delay, additional taps are ignored. The count then returns to zero.

This example lets screen readers announce digits. Consider who can hear spoken feedback and offer headphones in shared spaces. The default masks digit labels.

## Connect verification

Replace the delay with an awaited call to your app’s verifier. Pass the PIN as a string to preserve leading zeros. Keep the controller and submit method stable across rebuilds. Use `controller.setError` for a rejected entry, enforce retry limits in the host and check `mounted` before navigating. Never put the PIN in a log, error message or analytics event. See [login and transaction examples](/docs/secure_scramble_keypad/examples/) for a verifier that discards stale results.
