# cam.eo

**cam.eo** is an independent Android camera project. This branch begins the migration from the original Kotlin/CameraX application to Flutter.

## Flutter migration

Branch: `cam-eo/flutter-migration`

The migration is deliberately staged. The first Flutter foundation includes:

- A full-screen camera preview using the Flutter camera plugin.
- Photo capture and video recording controls.
- Front/rear camera switching.
- Device-reported zoom range and selectable zoom stops.
- Flash auto/off control.
- Basic app lifecycle handling.
- A dark camera interface with a restrained Leica-inspired accent.

This is an early migration foundation, **not feature parity** with the previous Android application. Gallery integration, persistent media saving, advanced camera controls, exposure/focus controls, camera capability discovery, photographic looks, portrait/night/document modes, settings, transitions, and the complete Xiaomi × Leica-inspired interface remain planned work.

## Build and test

Requirements: Flutter stable, Android SDK, and JDK 17.

```bash
flutter pub get
flutter analyze --fatal-infos
flutter test
flutter build apk --debug
```

The debug APK is produced at `build/app/outputs/flutter-apk/app-debug.apk`.

The dedicated Flutter workflow runs analysis, widget tests, an Android debug build, and an emulator install/launch smoke test. Its test APK is retained as a short-lived GitHub Actions artifact while the migration is being validated.

## Release policy

This branch is experimental Beta work. The existing `main` branch and its Android build/release workflow remain untouched during migration. No Stable release should be created without explicit project-owner approval.

## Design direction

The visual and interaction target is an original implementation inspired by the broad Xiaomi × Leica camera experience. It does not copy proprietary assets or imply affiliation with Xiaomi, Leica, Google, or POCO.
