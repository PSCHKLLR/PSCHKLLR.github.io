---
title: Security and privacy
description: Assess observation and screen capture risks, protect PIN data and separate keypad behavior from application authorization.
---

## What a shuffle changes

A fixed pattern of finger positions becomes less useful when each session starts with a new layout. Reshuffling between digits can also change the position of repeated digits. An observer who sees the labels and taps together can still recover the PIN. External cameras, compromised devices and malicious host code remain risks.

## Minimize PIN exposure

The controller overwrites removed digits and wipes its mutable buffer on clear, submission or disposal. The completion handler receives an immutable Dart string. Clearing the controller cannot erase a string already passed to your app.

- Pass the string directly to a trusted verifier. Preserve leading zeros. Keep it out of widget state, persistent storage, logs, analytics, crash reports and error messages.
- Show a count or masked indicator. Do not include typed digits in a custom accessibility announcement.
- Enforce attempt limits and expiry in the trusted verification service. For a transfer, bind the approval to the specific recipient, amount and current request. Reject expired or superseded results.
- Use the returned future to prevent repeat taps during verification. A local input lock alone cannot enforce a retry policy across sessions.

## Protect the surrounding screen

Android requests `FLAG_SECURE` on the attached window. The native implementation tracks overlapping protection requests and preserves a host flag that was already set. On iOS the plugin blurs the app switcher preview when the app resigns active. **iOS can still take screenshots.**

Recording and mirroring signals are reactive. Frames may be visible before a signal arrives. The capture shield replaces the keypad only. The host must also conceal sensitive balances, names and confirmation details. Review [OS-specific limits](/docs/secure_scramble_keypad/platform-support/#screen-privacy).

## Test before relying on the controls

Use dummy data on each target device. Enter part of a PIN, switch apps, resume, start recording and stop recording. Check the app switcher preview, surrounding information, input count and shield separately. Repeat with a verification request already in flight. Record OS version, device and observed gaps without recording sensitive data. The published version establishes API availability and carries no security certification.
