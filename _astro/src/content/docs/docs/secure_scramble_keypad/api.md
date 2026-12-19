---
title: API reference
description: Public Dart constructors, state fields, methods, builders and platform hooks exported by secure_scramble_keypad 1.0.0.
---

Import `package:secure_scramble_keypad/secure_scramble_keypad.dart`. This page covers the [public exports](https://github.com/PSCHKLLR/secure_scramble_keypad/blob/a422fe615a7904c06ed74c4f26c4dd3f4ea4e819/lib/secure_scramble_keypad.dart) in [1.0.0](https://pub.dev/documentation/secure_scramble_keypad/1.0.0/). Use the package entry point to avoid depending on internal shuffling or channel implementations.

## SecureScrambleKeypad

The const constructor takes named arguments. Only `controller` is required. Flutter calls `createState()` to create the widget’s `State<SecureScrambleKeypad>`. Keep the controller in the owning screen and dispose it there.

<div class="reference-pairs">

| Parameter and type | Default and purpose |
| --- | --- |
| `key: Key?` | null. Flutter widget identity. |
| `controller: KeypadController` | Required. Owns one entry. |
| `onCompleted: FutureOr<void> Function(String)?` | null disables input. A handler receives the completed PIN with leading zeros. |
| `spacing: double` | 8. Finite, nonnegative gap on both axes. |
| `childAspectRatio: double` | 1. Finite positive width divided by height. |
| `enableVisualTapFeedback: bool` | false. Highlight built-in digit taps. |
| `enableHaptics: bool` | true. Request light impact on a changed entry. |
| `scrambleAfterEveryTap: bool` | false. Shuffle after each accepted digit. |
| `enablePlatformSecurity: bool` | true. Request native protection and check for capture. |
| `lifecycleClearPolicy: KeypadLifecycleClearPolicy` | `onBackground`. When to wipe a partial entry. |
| `maskSemantics: bool` | true. Announce a generic label for each digit. |
| `keyBuilder: KeypadKeyBuilder?` | null uses the built-in digit control. |
| `backspaceBuilder: KeypadBackspaceBuilder?` | null uses the built-in delete control. |
| `leftActionBuilder: WidgetBuilder?` | null leaves the bottom-left cell empty. |
| `screenCapturedBuilder: WidgetBuilder?` | null shows the built-in capture warning. |

</div>

## Builders

- `KeypadKeyBuilder` returns a Widget from `(BuildContext context, int digit, VoidCallback onTap, bool isLocked)`. Disable the tap when locked.
- `KeypadBackspaceBuilder` returns a Widget from `(BuildContext context, VoidCallback? onTap)`. A null callback disables deletion.
- Flutter’s `WidgetBuilder` receives the build context and returns a Widget. The app supplies any required action logic. See [custom controls](/docs/secure_scramble_keypad/customization/).

## KeypadController

`KeypadController({required int pinLength})` extends `ValueNotifier<KeypadState>`. A nonpositive length throws `ArgumentError`. Read `pinLength`, `value` and `privacyRevision` (an integer incremented by capture onset or a matching lifecycle clear). Listen with `addListener` and `removeListener` or a `ValueListenableBuilder`. Assigning to `value` throws `UnsupportedError`.

<div class="reference-pairs">

| Method | Behavior |
| --- | --- |
| `addDigit(int digit, {FutureOr<void> Function(String)? onCompleted, bool scrambleAfterEveryTap = false})` | Returns `Future<void>`. The first digit selects the callback. A full entry without one stays editable. An eligible digit outside 0–9 raises `RangeError`. The future propagates callback errors. |
| `backspace()` | Overwrite the last digit. Removing the first releases its handler. |
| `clear()` | Wipe the buffer and handler, preserving errors, layout and locks. |
| `clearIfOwnedBy(FutureOr<void> Function(String) callback)` | Clear only when the stored handler is identical. |
| `lock()` and `unlock()` | Set or release the manual lock. Capture and pending submission retain their own locks. |
| `reshuffle()` | Shuffle labels without changing the count. Locked input prevents shuffling, addition and deletion. |
| `setError(String? message)` | Publish a safe message. Pass null to dismiss. |
| `handleScreenCaptureChanged(bool captured)` | On capture, clear and lock. On end, release the capture lock. |
| `handleAppLifecycleChanged(AppLifecycleState state, {KeypadLifecycleClearPolicy policy = KeypadLifecycleClearPolicy.onBackground})` | Apply the clearing policy. The widget normally forwards lifecycle and capture events. |
| `dispose()` | Wipe the buffer, release the callback and dispose listeners. |

</div>

All listed controller methods except `addDigit` return void. See [entry and submission order](/docs/secure_scramble_keypad/technical-overview/#from-tap-to-submission).

## KeypadState

The constructor takes named arguments. `layout` is a required `List<int>` copied into an unmodifiable list without validating the permutation. The other fields are `enteredLength` (int, 0), `isLocked` (bool, false), `errorMessage` (String?, null) and `isScreenCaptured` (bool, false).

`copyWith` returns a new snapshot. Each field is an optional nullable named argument. Omitting a field or passing null preserves it. Set `clearError: true` to remove an error even when a replacement message is supplied. This flag defaults to false.

## KeypadLifecycleClearPolicy

The enum values are `none`, `onBackground` and `onInactive`. Compare the exact [lifecycle transitions](/docs/secure_scramble_keypad/lifecycle-and-errors/#choose-a-clearing-policy). None can suppress capture clearing.

## SecureScrambleKeypadPlatform

Extend this abstract class using its zero-argument constructor for a platform adapter or test double. The static `instance` getter returns the active implementation. Its setter verifies the platform token. Restore the previous instance after a test.

- `enableScreenProtection()` and `disableScreenProtection()` return `Future<void>`. Balance overlapping requests and preserve any protection set by the host.
- `isScreenCaptured()` returns `Future<bool>`. A false response can also indicate an unavailable signal.
- `expectsCaptureEvents` is a bool getter that defaults to true. Returning false skips subscription while retaining the initial query.
- `onScreenCaptureChanged` exposes a broadcast `Stream<bool>` of start and stop events. Implement this getter and the three methods above in a test double. Their base implementations throw `UnimplementedError`.
