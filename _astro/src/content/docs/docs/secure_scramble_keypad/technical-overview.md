---
title: Keypad architecture
description: Trace a digit from the shuffled Flutter grid to verification and see how the controller separates display state from PIN storage.
---

## One controller per entry

Create a `KeypadController` in the state that owns the prompt. The controller allocates a fixed-length digit buffer and uses `Random.secure()` to shuffle 0 through 9. The widget receives the controller and renders its layout. Rebuilding a parent should keep the same controller and completion method.

`KeypadState` exposes an unmodifiable list of labels in display order, a count, an error and two flags for locking and capture. A progress indicator can listen to this snapshot without seeing any partial PIN. Keep a login prompt and a transaction prompt on separate controllers so their counts, callbacks and locks cannot overlap.

## From tap to submission

1. The non-scrolling grid places nine digits in the first three rows. The bottom row holds an optional action, the remaining digit and Backspace.
2. A digit button supplies its displayed value, independent of its grid position. The widget rejects disabled or stale taps. The controller stores the first accepted digit’s completion callback for the entry.
3. The count advances, any previous error clears and a fresh layout is published if reshuffling is enabled. The same digit can land in the same cell again.
4. At the configured length the controller locks input and publishes the completed count. If a listener replaces that snapshot before dispatch, delivery is suppressed. Otherwise the controller joins the digits into a string, overwrites the buffer and calls the handler.
5. Once the handler settles, the count returns to zero. An independent manual or capture lock still applies.

To show feedback, listen to the controller as in the [quick start](/docs/secure_scramble_keypad/quick-start/). Assigning to `controller.value` directly throws.

## Native boundary

The widget observes Flutter lifecycle changes and talks to `SecureScrambleKeypadPlatform` through a method channel for window protection and capture queries, and an event channel for changes. With protection enabled, the grid waits for setup and the initial query. A positive signal clears input and displays a shield. See [recovery behavior](/docs/secure_scramble_keypad/lifecycle-and-errors/) for unavailable signals.

[Controller source](https://github.com/PSCHKLLR/secure_scramble_keypad/blob/a422fe615a7904c06ed74c4f26c4dd3f4ea4e819/lib/src/controller/keypad_controller.dart) · [Widget source](https://github.com/PSCHKLLR/secure_scramble_keypad/blob/a422fe615a7904c06ed74c4f26c4dd3f4ea4e819/lib/src/widgets/secure_scramble_keypad.dart)
