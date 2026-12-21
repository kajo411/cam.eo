# cam.eo

cam.eo is an independent Android camera application. This branch is the Flutter migration of the previous native Android implementation.

## Current implementation

- Flutter 3.x / Dart null-safety, package `cam_eo`.
- Android application ID and Kotlin namespace: `com.eo.cam`.
- Dark camera interface, camera preview, flash, front/rear switching, focus and exposure point, zoom, timer, video record/pause/resume.
- Photo/video files stored in the app's private media folder and exported to Android's media gallery when the platform permits.
- Grid, accelerometer-based level, focus reticle, photo looks, focal-length crop presets, and gallery viewer.
- Settings persisted with SharedPreferences.
- Camera2 capability inspection through a native Kotlin MethodChannel.

## Build

Flutter stable and Android SDK/JDK 17 are required.

```bash
flutter pub get
flutter analyze --fatal-warnings
flutter test
flutter build apk --debug
```

APK: `build/app/outputs/flutter-apk/app-debug.apk`.

The Flutter Beta workflow performs analysis, tests, APK build, and an Android emulator install/launch smoke test. Artifacts are short-lived while this branch is under development.

## Camera capability notes

The camera plugin owns the active preview/capture session. Camera2 characteristics are queried natively, but those values do not automatically enable manual ISO, shutter-time, RAW/DNG, or sensor controls in the plugin session. Pro mode reports that limitation instead of claiming controls are active. Portrait depth blur, true multi-frame night fusion, and video 4K/60 capability selection still depend on device-specific capture pipelines and are not represented as completed features.

The app's visual direction is an original design informed by broad Xiaomi × Leica camera UX conventions; it does not use proprietary assets or claim affiliation.
