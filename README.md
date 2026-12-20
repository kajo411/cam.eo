# LEICAM

**A simple, modern Android camera app made with POCO X8 Pro in mind.**

LEICAM is an open-source camera app based on [Fossify Camera](https://github.com/FossifyOrg/Camera). It has a clean, easy-to-use design with useful camera features like photo filters, zoom controls, and resolution options. The project is made to provide a comfortable photo-taking experience, especially on the POCO X8 Pro.

> LEICAM is an independent community project. It is not affiliated with, endorsed by, or an official product of Leica, Xiaomi, or POCO.

## Project goals

- Deliver a clean, modern camera interface with quick access to the controls used most often.
- Keep the app lightweight and maintainable by building on the Fossify Camera open-source codebase.
- Prioritize stability and compatibility on POCO X8 Pro (`klee`).
- Use Android Camera2 capabilities where supported by the device's camera HAL.
- Prefer reliable fallbacks over controls that appear available but are not supported by the hardware.

## Current features

- Leica-inspired LEICAM branding and interface.
- Photo and video capture inherited from the Fossify Camera base.
- Quick zoom presets: **1×, 2×, and 5×**, with animated transitions, constrained by the active camera's supported zoom range.
- Photo filter presets: Original, Natural, Vivid, Warm, Cool, Classic, and B&W.
- **4:3** photo framing, with 12MP and 50MP options when supported by the device.
- Stabilization preferences for OIS/EIS, subject to the active camera and device HAL capabilities.
- Automated Android debug builds through GitHub Actions.

Feature availability can vary by camera, resolution, and firmware. A preference does not guarantee that the device exposes or applies the corresponding hardware feature in every capture mode.

## Camera processing approach

LEICAM aims to use standard Android camera APIs and supported device capabilities. Where available, Camera2 controls and CameraX Extensions may be evaluated for vendor-provided processing modes. If a device mode is unavailable, the app should fall back to the standard camera path.

The proprietary Xiaomi/POCO stock-camera image pipeline is not included. LEICAM therefore does not promise identical image processing or image quality to the stock camera. HDR, RAW capture, and vendor-specific modes should be considered available only after they are implemented and verified on-device.

## Target device

| Item | Target |
|---|---|
| Device | POCO X8 Pro |
| Codename | `klee` |
| Android camera stack | Camera2 / CameraX where supported |
| Base project | [Fossify Camera](https://github.com/FossifyOrg/Camera) |

Other Android devices may build or run, but they are not the primary compatibility target.

## Build

### Automated build

Every push to `main` triggers the **LEICAM Android Build** workflow. You can also start it manually from the repository's **Actions** tab.

1. Open **Actions**.
2. Select **LEICAM Android Build**.
3. Open a successful workflow run.
4. Download the `LEICAM-debug` artifact.
5. Extract the ZIP to access the debug APK.

Build artifacts are temporary and are currently retained for **14 days**. Debug APKs are intended for testing, not as signed production releases.

### Local build

The workflow checks out the latest Fossify Camera source, applies the LEICAM configuration, and builds the Foss debug variant.

Requirements:
- Git
- Python 3
- JDK 17

Example:

```bash
git clone https://github.com/kajo411/leicam.git
cd leicam
git clone --depth 1 https://github.com/FossifyOrg/Camera.git upstream
python3 scripts/prepare-upstream.py upstream
cd upstream
chmod +x gradlew
./gradlew --no-daemon :app:assembleFossDebug
```

The APK is generated under:

```
upstream/app/build/outputs/apk/foss/debug/
```

## Development status

LEICAM is under active development. The POCO X8 Pro is the primary test target, and real-device testing is required for camera behavior that depends on firmware, sensor modes, or the camera HAL.

Planned investigation areas include device capability diagnostics, supported vendor camera extensions, and further image-quality improvements. These are not claims that those features are already implemented.

## Credits and license

- Camera application base: [Fossify Camera](https://github.com/FossifyOrg/Camera).
- LEICAM-specific changes are maintained in this repository.
- The project retains the upstream **GPL-3.0** licensing requirements. See [LICENSE](LICENSE) for the applicable license text and notices.

## Latest build status

[![LEICAM Android Build](https://github.com/kajo411/leicam/actions/workflows/android-build.yml/badge.svg?branch=main)](https://github.com/kajo411/leicam/actions/workflows/android-build.yml)

[View build history and download artifacts](https://github.com/kajo411/leicam/actions/workflows/android-build.yml)
