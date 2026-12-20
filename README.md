# NexCam

<p align="center">
  <img src="assets/nexcam-icon.svg" alt="NexCam app icon" width="160" />
</p>


**An Android computational photography camera project targeting POCO X8 Pro (Klee).**

NexCam is an independent camera app project based on Google's [Jetpack Camera App](https://github.com/google/jetpack-camera-app), a CameraX, Kotlin and Jetpack Compose reference camera application.

> NexCam is an independent community project. It is not affiliated with or endorsed by Google, Xiaomi, or POCO.

## Development priorities

1. Establish a clean, launchable camera baseline before adding custom features.
2. Keep each feature change isolated and testable.
3. Prioritize camera lifecycle, preview, capture, storage and device compatibility.
4. Add image-quality processing only after the baseline is verified on the target phone.
5. Never represent a software upscale as native sensor resolution or claim hardware stabilization unless the device reports and applies it.

## Target device

| Item | Target |
|---|---|
| Device | POCO X8 Pro |
| Codename | `klee` |
| Camera stack | CameraX / Camera2 where supported |
| Source base | Google Jetpack Camera App |
| Application ID | `com.nexcam.camera` |

Other Android devices may build or run, but real-device validation is required.

## Feature roadmap

### Baseline first
- Google Jetpack Camera App source with NexCam app identity.
- Verify launch, permissions, live preview, photo capture, video capture and media saving.
- Keep upstream camera behavior intact until baseline testing is complete.

### Planned camera controls
- 4:3 photo framing as the preferred default.
- Zoom presets: 1×, 2× and 5×, constrained by device capabilities.
- OIS/EIS only when the active camera and firmware expose the relevant capabilities.
- Resolution choices only when backed by actual supported output sizes.

### Filter set
The intended filter selector is deliberately limited to exactly four entries:
- **OFF** — no color treatment.
- **NAT**
- **VIV**
- **HCNAT**

No extra presets or duplicate filter packs are planned. The filters will be added after the clean camera baseline is stable, and each selection must affect the saved image rather than only the preview UI.

### Computational photography
Planned investigation, not yet implemented or verified:
- Multi-frame capture and frame alignment.
- Motion/ghost rejection before frame fusion.
- Noise reduction that preserves real detail.
- Natural tone mapping and restrained sharpening.
- Optional post-capture enhancement with an original image preserved safely.

The proprietary Google Pixel or Xiaomi stock-camera pipelines are not part of this project. Results will depend on the camera HAL, sensor modes, firmware and device capabilities.

## Build and test releases

Every push to `main` triggers GitHub Actions. A successful build:
1. Checks out the current Google Jetpack Camera App source.
2. Applies NexCam's package ID and launcher name without renaming Google's internal Kotlin namespace.
3. Builds the `stableDebug` APK.
4. Uploads the APK as a workflow artifact.
5. Publishes a GitHub **pre-release** tagged `nexcam-test-<run>-<attempt>`.

Open the [GitHub Releases](https://github.com/kajo411/leicam/releases) page and download the APK from the newest **NexCam Test** pre-release. These are debug test builds, not production-signed releases.

You can also inspect the [GitHub Actions build history](https://github.com/kajo411/leicam/actions).

## Local build

Requirements: Git, Python 3, and JDK 17 or newer.

```bash
git clone https://github.com/kajo411/leicam.git
cd leicam
git clone --depth 1 https://github.com/google/jetpack-camera-app.git upstream
python3 scripts/prepare-nexcam.py upstream
cd upstream
chmod +x gradlew
./gradlew --no-daemon :app:assembleStableDebug
```

The APK is generated under:

```
upstream/app/build/outputs/apk/stable/debug/
```

## Licensing and attribution

The upstream Google Jetpack Camera App is licensed under Apache License 2.0. NexCam must retain the upstream license and copyright notices and include attribution for upstream-derived code. See the upstream [LICENSE](https://github.com/google/jetpack-camera-app/blob/main/LICENSE).

NexCam is under active development. A successful CI build confirms compilation and packaging only; camera behavior and image quality must still be tested on the target device.
