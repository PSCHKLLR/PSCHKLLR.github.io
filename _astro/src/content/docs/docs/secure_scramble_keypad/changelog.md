---
title: Changelog and migration
description: Move from the Secure Scramble Keypad beta to 1.0.0 and verify the installed Flutter plugin on Android and iOS.
---

## 1.0.0

[Version 1.0.0](https://pub.dev/packages/secure_scramble_keypad/versions/1.0.0) is the first stable API release. It aligns Dart, Android, CocoaPods and example dependency versions. The [package changelog](https://github.com/PSCHKLLR/secure_scramble_keypad/blob/a422fe615a7904c06ed74c4f26c4dd3f4ea4e819/CHANGELOG.md) reports no change to the public API or implementation from 0.1.0-beta.1.

## Upgrade from 0.1.0-beta.1

1. Remove any temporary path override for the keypad. From the app directory, run the [pinned installation command](/docs/secure_scramble_keypad/installation/#install-the-package). Confirm the lockfile lists the hosted 1.0.0 package.
2. Keep the existing controller, builders and completion handler. No symbol renames are required. Rebuild the native app to pick up version metadata.
3. Test a leading zero, deletion, rejected entry, pending verification, app switching and recording with dummy inputs. Check device-specific [privacy limits](/docs/secure_scramble_keypad/security-and-privacy/) before relying on them.

## 0.1.0-beta.1

The [beta](https://pub.dev/packages/secure_scramble_keypad/versions/0.1.0-beta.1) introduced the randomized numeric layout, configurable clearing and custom builders, native privacy controls and sample login and transaction flows. Use the [published versions](https://pub.dev/packages/secure_scramble_keypad/versions) to compare available releases.
