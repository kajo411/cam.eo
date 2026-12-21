# NexCam

<p align="center">
  <img src=file_000000000b608211b7d1505791f875a5.png width="144" />
</p>

<p align="center">
  <a href="https://github.com/kajo411/nexcam/actions/workflows/android-build.yml">
    <img src="https://github.com/kajo411/nexcam/actions/workflows/android-build.yml/badge.svg?branch=main" alt="NexCam Android build status" />
  </a>
</p>

**NexCam** is an Android camera app based on Google's Jetpack Camera App and CameraX.

NexCam targets Android 15 (API 35) and newer.

## Compatibility

- Minimum requirement: **Android 15 (API 35)**.
- Live camera filters use Android's hardware-composited RenderEffect pipeline.
- Camera features depend on each device's sensor, Camera HAL, encoder, and firmware.
- UHD/4K, EIS, and OIS are available only when supported by the device. Results may vary between devices.

## Photo filters

The camera screen includes **OFF**, **NAT**, **VIV**, and **BWHC** live viewfinder filters. BWHC applies a monochrome black-and-white look with strong contrast in both the live viewfinder and post-capture editor. Saving a filtered image creates a separate JPEG copy in the camera gallery; the original capture is kept unchanged. Video files are not modified by photo filters.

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
