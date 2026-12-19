---
title: Installation
description: Install secure_scramble_keypad 1.0.0 and prepare Android Gradle, CocoaPods or Swift Package Manager for the native plugin.
---

## Install the package

Use Flutter 3.27.0 or newer with Dart 3.6.0 or newer in the 3.x series. From the Flutter app directory, pin the [documented release](https://pub.dev/packages/secure_scramble_keypad/versions/1.0.0).

```sh title="Terminal"
flutter pub add secure_scramble_keypad:1.0.0
```

Check that `pubspec.lock` resolves `secure_scramble_keypad` to `1.0.0`. Commit the lockfile with your application. If dependency resolution fails, check `flutter --version` and the SDK constraints in your app before changing dependency versions.

## Android setup

1. In the app module’s `defaultConfig`, set `minSdk` to at least 24. Keep a higher minimum if the app already requires one.
2. Install Android SDK Platform 36 and JDK 17. Use Android Gradle Plugin 8.9.1 or later with compatible Gradle and Kotlin versions. The Flutter 3.27 template needs an upgrade. The [consumer build](https://github.com/PSCHKLLR/secure_scramble_keypad/actions/runs/50428864000) used AGP 8.10.1, Gradle 8.11.1 and Kotlin 2.2.21 at the minimum Flutter version.
3. Check the merged manifest for `android.permission.DETECT_SCREEN_RECORDING` if you customize manifest merging. The plugin declares this normal permission. No runtime request is needed.

The build SDK and the minimum device API serve different purposes. Installing SDK 36 leaves API 24 devices eligible.

## iOS setup

Set the Runner deployment target to iOS 15.0 or later in every configuration. Use the dependency manager already configured for the app.

- **CocoaPods** — match the deployment target in `ios/Podfile`, run `pod install` from `ios/` and open `Runner.xcworkspace`.
- **Swift Package Manager** — let Flutter integrate the plugin and its generated FlutterFramework dependency. Avoid adding a second copy of the Swift sources manually.

## Check registration

Stop the running app and rebuild with `flutter run` on a [supported target](/docs/secure_scramble_keypad/platform-support/). Hot reload alone cannot register a new native plugin. If a missing-plugin error persists, confirm the dependency resolved in the app you launched, check native build logs and rebuild the host. Try the [quick start](/docs/secure_scramble_keypad/quick-start/) with the app in the foreground.
