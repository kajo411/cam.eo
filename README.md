# cam.eo

<p align="center">
  <img src=file_000000000b608211b7d1505791f875a5.png width="144" />
</p>

<p align="center">
  <a href="https://github.com/kajo411/cam.eo/actions/workflows/android-build.yml">
    <img src="https://github.com/kajo411/cam.eo/actions/workflows/android-build.yml/badge.svg?branch=main" alt="cam.eo Android build status" />
  </a>
</p>

**cam.eo** is an Android camera app based on Google's Jetpack Camera App and CameraX.

cam.eo targets Android 15 (API 35) and newer.

## Xiaomi × Leica UX redesign progress

**Current estimated progress: 25% — Beta**

The goal is to bring cam.eo as close as practical to the overall Xiaomi × Leica camera experience: visual hierarchy, layout, proportions, camera controls, shooting workflow, feedback, and responsive behavior. This is a product-design target, not a claim of affiliation or permission to copy proprietary assets. Progress is an implementation estimate, not a pixel-similarity measurement.

### Implemented so far

- Leica-inspired visual identity and cam.eo wordmark in the camera interface.
- Refined top-bar status indicators and dark glass-style LOOKS/HDR controls.
- Custom zoom selector with Xiaomi/Leica-inspired focal-length stops.
- Existing camera capture and device-dependent features remain based on CameraX and the upstream app.

### Remaining redesign work

- Rework the complete top toolbar hierarchy, spacing, and control proportions.
- Refine viewfinder overlays, exposure feedback, and status indicators.
- Finish zoom-selector geometry, lens switching, and interaction feedback.
- Redesign shutter, gallery, and camera-switch controls as a coherent bottom control group.
- Rework camera-mode carousel, spacing, and transitions.
- Design and implement the quick-settings panel and its controls.
- Expand and refine Leica-inspired photographic styles and shooting options.
- Verify portrait/landscape layouts, screen sizes, accessibility, and device fallbacks.
- Visually inspect the running app and iterate against reliable Xiaomi camera references.

### Progress milestones

Progress is recorded here whenever the implementation reaches the next 10% milestone. Each update must reflect changes that have actually landed in the repository; do not increase the percentage for plans alone.

| Milestone | Status |
| --- | --- |
| 10% | Achieved |
| 20% | Achieved |
| 30% | Pending |
| 40% | Pending |
| 50% | Pending |
| 60% | Pending |
| 70% | Pending |
| 80% | Pending |
| 90% | Pending |
| 100% | Pending — final design and interaction review |

**Release policy:** cam.eo remains in Beta throughout this redesign. Stable must not be promoted until the project owner explicitly approves it.

## Compatibility

- Minimum requirement: **Android 15 (API 35)**.
- Live camera filters use Android's hardware-composited RenderEffect pipeline.
- Camera features depend on each device's sensor, Camera HAL, encoder, and firmware.
- UHD/4K, EIS, and OIS are available only when supported by the device. Results may vary between devices.

## Photo filters

The camera screen includes **OFF**, **NAT**, **VIV**, and **BWHC** live viewfinder filters. BWHC applies a monochrome black-and-white look with strong contrast in both the live viewfinder and post-capture editor. Saving a filtered image creates a separate JPEG copy in the camera gallery; the original capture is kept unchanged. Video files are not modified by photo filters.

## Download

Visit [cam.eo Releases](https://github.com/kajo411/cam.eo/releases), choose the latest build, and download the APK.

Beta builds are intended for testing. If prompted, allow installation from a trusted source in your Android settings.

## Build from source

Requirements: Git, Python 3, and JDK 17 or newer.

```bash
git clone https://github.com/kajo411/cam.eo.git
cd cam.eo
git clone --depth 1 https://github.com/google/jetpack-camera-app.git upstream
python3 scripts/prepare-nexcam.py upstream
cd upstream
chmod +x gradlew
./gradlew --no-daemon :app:assembleStableDebug
```

The APK is generated in `upstream/app/build/outputs/apk/stable/debug/`.

## Credits and license

cam.eo is an independent project based on Google's [Jetpack Camera App](https://github.com/google/jetpack-camera-app), licensed under Apache License 2.0. cam.eo is not affiliated with Google, Xiaomi, or POCO.
