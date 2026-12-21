# NexCam

<p align="center">
  <img src="https://raw.githubusercontent.com/kajo411/nexcam/main/assets/nexcam-white-lens.png?v=uploaded-icon" alt="NexCam uploaded white camera icon with purple-blue lens and red recording dot" width="144" />
</p>

<p align="center">
  <a href="https://github.com/kajo411/nexcam/actions/workflows/android-build.yml">
    <img src="https://github.com/kajo411/nexcam/actions/workflows/android-build.yml/badge.svg?branch=main" alt="NexCam Android build status" />
  </a>
</p>

**NexCam** is an Android camera app based on Google's Jetpack Camera App and CameraX.

NexCam is designed to run on a wide range of Android devices, not just one brand or model.

## Compatibility

- Minimum requirement: **Android 7.0 (API 24)**.
- Installs on Android devices that meet the minimum requirement.
- Camera features depend on each device's sensor, Camera HAL, encoder, and firmware.
- UHD/4K, EIS, and OIS are available only when supported by the device. Results may vary between devices.

## Download

Visit [NexCam Releases](https://github.com/kajo411/nexcam/releases), choose the latest build, and download the APK.

Beta builds are intended for testing. If prompted, allow installation from a trusted source in your Android settings.

## Build from source

Requirements: Git, Python 3, and JDK 17 or newer.

```bash
git clone https://github.com/kajo411/nexcam.git
cd nexcam
git clone --depth 1 https://github.com/google/jetpack-camera-app.git upstream
python3 scripts/prepare-nexcam.py upstream
cd upstream
chmod +x gradlew
./gradlew --no-daemon :app:assembleStableDebug
```

The APK is generated in `upstream/app/build/outputs/apk/stable/debug/`.

## Credits and license

NexCam is an independent project based on Google's [Jetpack Camera App](https://github.com/google/jetpack-camera-app), licensed under Apache License 2.0. NexCam is not affiliated with Google, Xiaomi, or POCO.
