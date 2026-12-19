---
title: Configuration
description: Choose a PIN length, reshuffling policy, layout, input feedback, accessibility labels and privacy settings in Keypad 1.0.0.
---

## Entry settings

Set `pinLength` on the controller. Pass the remaining settings to `SecureScrambleKeypad`. Use the length expected by your verifier. Changing the length requires a new controller and a fresh entry.

<div class="reference-pairs">

| Option | Type | Default |
| --- | --- | --- |
| `pinLength` | int | Required, at least 1 |
| `controller` | KeypadController | Required |
| `onCompleted` | Async or synchronous PIN handler | null |
| `scrambleAfterEveryTap` | bool | false |

</div>

Supply a stable `onCompleted` method to enable digits and Backspace. Return its verification future so input remains locked while the request is pending. A null handler disables entry on the widget.

The initial layout is always shuffled. For a moving layout, enable `scrambleAfterEveryTap`. It runs after accepted digits only. Deleting a digit keeps the layout. For a predictable layout during one entry, leave the option off and call `reshuffle()` between attempts once unlocked.

## Layout and feedback

<div class="reference-pairs">

| Option | Type | Default |
| --- | --- | --- |
| `spacing` | double | 8 |
| `childAspectRatio` | double | 1 |
| `enableHaptics` | bool | true |
| `enableVisualTapFeedback` | bool | false |

</div>

Give the grid a bounded width. With 300 logical pixels and two 8-pixel gaps, each column gets about 95 pixels. Divide that by the aspect ratio to get cell height. A ratio of 1.5 produces a roughly 63-pixel key. Test the resulting touch targets at the smallest available width. Spacing must be finite and nonnegative. The ratio must be finite and positive.

A changed entry can trigger a light impact. Built-in digit highlighting is optional. Custom keys provide their own visual feedback. All four [builder options](/docs/secure_scramble_keypad/customization/) default to null.

## Privacy defaults

- `enablePlatformSecurity` (bool, true) requests native privacy controls. Turning it off skips native monitoring while lifecycle clearing remains active.
- `lifecycleClearPolicy` (KeypadLifecycleClearPolicy, `onBackground`) clears the entry when hidden, paused or detached. Choose [a stricter policy](/docs/secure_scramble_keypad/lifecycle-and-errors/#choose-a-clearing-policy) for prompts that should clear on lost focus.
- `maskSemantics` (bool, true) replaces digit announcements with “Keypad key”. Provide an accessible option for users who need spoken digits. This setting leaves visible labels unchanged.
