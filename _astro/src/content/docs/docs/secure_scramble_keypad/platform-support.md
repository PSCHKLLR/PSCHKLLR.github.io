---
title: Platform support
description: Compare Android and iOS capture signals, screenshot behavior, device requirements and verification gaps for Secure Scramble Keypad.
---

## Declared platforms

Version 1.0.0 declares Android API 24+ and iOS 15+. Other targets have no native capture monitoring or window protection from this plugin. Check [native setup](/docs/secure_scramble_keypad/installation/) when changing the host application.

## Screen privacy

<div class="reference-pairs">

| Target | What the plugin requests or observes | Limit |
| --- | --- | --- |
| Android API 24–34 | Window protection with `FLAG_SECURE` | No recording callback. A false query cannot rule out recording. |
| Android API 35+ | Window protection and recording detection with the merged permission | Detection depends on a connected Activity and can arrive after capture starts. |
| iOS 15+ | Blur when the app resigns active, detection of recording or mirroring | Screenshots remain possible. iOS 15–16 use the legacy capture path. |

</div>

An active capture signal replaces the keypad with a shield. Protect account details and transaction amounts outside the keypad separately. A camera pointed at the display is outside the reach of these controls.

## Verification scope

The [consumer build matrix](https://github.com/PSCHKLLR/secure_scramble_keypad/actions/runs/50428864000) covers Android and CocoaPods Simulator builds on Flutter 3.27.0 and 3.50.0, plus SwiftPM Simulator on 3.50.0. [Simulator lifecycle tests](https://github.com/PSCHKLLR/secure_scramble_keypad/actions/runs/50454021112) cover blur removal, protection reference counts and capture subscriptions.

The [maintainer’s report](https://github.com/PSCHKLLR/secure_scramble_keypad/blob/a422fe615a7904c06ed74c4f26c4dd3f4ea4e819/README.md#verification-status) includes selected native checks on a Galaxy A16 5G running API 36. Full Flutter lifecycle and recording flows, older Android hardware and physical iOS capture and blur still need device verification. Before deployment, exercise switching apps and starting and stopping capture during a dummy entry on each supported device class.
