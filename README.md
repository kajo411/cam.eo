# cam.eo

cam.eo is an independent Android camera application built with Flutter 3.x and Dart null-safety.

## Identity

- Display name: `cam.eo`
- Dart package: `cam_eo`
- Android application ID / Kotlin namespace: `com.eo.cam`

## Current Flutter implementation

- Full-screen camera viewfinder with a dark, Leica-inspired visual language.
- Rear/front camera selection, flash, tap-to-focus, tap-to-expose, exposure compensation, zoom controls, focal crop presets, self timer, grid, accelerometer level, and a live luma histogram.
- Photo, video, portrait, night, Pro, and document modes.
- Authentic and Vibrant looks are applied to the viewfinder and processed JPEG output.
- Photo watermark includes cam.eo branding, device model, focal length, capture date, and available EXIF exposure details.
- Optional GPS geotagging; front-camera mirroring; shutter sound preference.
- Video recording with pause/resume and maximum/1080p/720p camera-plugin quality presets where supported.
- Night capture uses a three-frame exposure bracket and a bounded-resolution blend.
- Portrait capture uses on-device face detection with a feathered blur approximation around the detected subject and a simulated f/1.4–f/16 aperture control.
- Pro mode uses a native Camera2 preview/capture session with manual ISO, shutter time, Kelvin white balance, manual focus, JPEG, and DNG where the device advertises RAW support.
- In-app gallery with image zoom, video playback, EXIF display, share, and deletion.
- Settings persist across launches.
- Blur/fade camera transitions animate mode and lens changes.

## Build and test

Requirements: Flutter stable, Android SDK, and JDK 17.

```bash
flutter create --platforms android --project-name cam_eo --org com.eo .
flutter pub get
flutter analyze --no-fatal-infos --fatal-warnings
flutter test
flutter build apk --debug
```

APK: `build/app/outputs/flutter-apk/app-debug.apk`.

The dedicated Flutter Beta workflow runs dependency resolution, analysis, widget tests, an Android debug APK build, and an emulator install/launch smoke test before publishing a short-lived GitHub prerelease. Beta prereleases older than 24 hours are automatically deleted; Stable releases are not touched.

## Hardware-dependent behavior

Camera2 manual sensor and RAW support vary by device and lens. Video resolutions and frame rates are constrained by the camera plugin and device-reported stream configurations. Document mode currently provides a guided frame and capture; automatic document-corner detection and perspective correction are not implemented. Portrait blur is an on-device face-guided approximation, not a depth map or semantic person segmentation. Night fusion is a three-frame exposure blend and does not perform motion alignment.

The UI is an original implementation inspired by broad Xiaomi × Leica camera UX conventions. It does not use proprietary assets or imply affiliation.
