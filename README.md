# NexCam

<p align="center">
  <img src="assets/nexcam-icon.svg" alt="NexCam app icon" width="144" />
</p>

**NexCam** adalah aplikasi kamera Android berbasis Google Jetpack Camera App dan CameraX.

NexCam dibuat agar bisa digunakan di berbagai perangkat Android, bukan hanya satu merek atau model.

## Kompatibilitas

- Minimum Android: **Android 7.0 (API 24)**.
- Bisa dipasang di perangkat Android yang memenuhi versi minimum.
- Fitur kamera mengikuti kemampuan sensor, Camera HAL, encoder, dan firmware masing-masing perangkat.
- UHD/4K, EIS, dan OIS hanya tersedia jika kombinasi perangkat mendukungnya. Hasilnya bisa berbeda antarperangkat.

## Unduh

Buka [Releases NexCam](https://github.com/kajo411/nexcam/releases), pilih build terbaru, lalu unduh APK.

Build beta ditujukan untuk pengujian. Aktifkan izin instalasi aplikasi dari sumber yang kamu percaya jika Android memintanya.

## Build dari source

Butuh Git, Python 3, dan JDK 17 atau lebih baru.

```bash
git clone https://github.com/kajo411/nexcam.git
cd nexcam
git clone --depth 1 https://github.com/google/jetpack-camera-app.git upstream
python3 scripts/prepare-nexcam.py upstream
cd upstream
chmod +x gradlew
./gradlew --no-daemon :app:assembleStableDebug
```

APK tersedia di `upstream/app/build/outputs/apk/stable/debug/`.

## Kredit dan lisensi

NexCam dikembangkan secara independen dengan basis Google [Jetpack Camera App](https://github.com/google/jetpack-camera-app), berlisensi Apache License 2.0. NexCam tidak berafiliasi dengan Google, Xiaomi, atau POCO.
