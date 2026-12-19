---
title: Lifecycle and errors
description: Choose when to clear a partial PIN, handle asynchronous rejection and recover from missing capture signals or locked input.
---

## Choose a clearing policy

The widget forwards lifecycle changes to the controller. Choose a `KeypadLifecycleClearPolicy` based on what should happen when the user leaves the prompt.

- `onBackground` (default) clears on hidden, paused and detached transitions. An inactive transition alone preserves the count.
- `onInactive` also clears on inactive. Use this when losing focus, even briefly, should require a fresh entry.
- `none` skips lifecycle clearing. Explicitly clear the controller when the flow expires.

A reported capture always clears a partial entry, even under `none`. A matching lifecycle transition invalidates callbacks from old keys. Keep the controller and completion method stable so unrelated rebuilds do not discard progress.

## Diagnose locked input

If digits never respond, check that `onCompleted` is set. For a disabled keypad after entry, inspect the count, `isLocked` and `isScreenCaptured`. Resolve each cause separately.

1. **Manual lock.** `lock()` preserves the entry. Clear it if the flow expires. Call `unlock()` only when retry is allowed.
2. **Submission.** Return the verification future and handle timeout in the app. Input remains locked until the handler settles. Clearing the controller cannot cancel a remote request. Check whether a result still belongs to the active flow before navigating.
3. **Capture.** Wait for capture to stop. The user must enter the PIN again. Ending capture leaves any manual or submission lock in place.

## Handle a failed attempt

For expected rejection, call `setError` with a safe message and render `state.errorMessage` near the prompt. The next accepted digit clears it. To dismiss it explicitly, pass null. Calling `clear()` alone preserves errors.

If the current widget handler throws an `Exception`, the keypad sets “Unable to verify PIN”. A direct caller of `addDigit` must handle errors from its returned future. In either path, distinguish a failed network request from an invalid PIN and apply the host’s retry policy.

## Recover a hidden grid

During native setup and the initial capture query the grid is hidden. A failed setup, failed query or interrupted capture stream can keep it hidden. Check [plugin registration](/docs/secure_scramble_keypad/installation/#check-registration) and platform logs without PIN data. Let the user exit and reopen a fresh prompt after fixing the cause. Avoid silently disabling protection to make the grid reappear.
