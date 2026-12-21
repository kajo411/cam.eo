# NexCam — Project Memory

Dokumen ini adalah catatan kerja permanen proyek NexCam. Perbarui setiap kali ada keputusan penting, perubahan fitur, perubahan workflow, hasil build, atau hasil pengujian. Saat melanjutkan proyek, baca dokumen ini lalu periksa kondisi GitHub terbaru; jangan menganggap status build lama masih berlaku.

- Repository: https://github.com/kajo411/nexcam
- Branch utama: `main`
- Workflow build: `.github/workflows/android-build.yml`
- Catatan ini dibuat berdasarkan kondisi repo pada commit `55c009c27a019b3e21d8d67a72405b4adbc3797e`.
- Commit terakhir yang diketahui: `55c009c` — `Rename device checklist to real usage check`.

## Aturan kerja wajib

1. **Jangan membatalkan build yang sedang berjalan.** Jangan gunakan tindakan cancel untuk mengosongkan antrean.
2. Setiap perbaikan dibuat sebagai commit baru dan build terpisah. Build sebelumnya dibiarkan sampai selesai.
3. Hindari force-push dan perubahan yang menimpa pekerjaan aktif.
4. Jika build gagal, periksa penyebabnya, buat perbaikan baru, lalu jalankan build berikutnya. Ulangi sampai berhasil.
5. APK kandidat wajib melewati tes emulator untuk instalasi dan pemeriksaan startup/crash sebelum dinyatakan lolos.
6. Jangan pernah menulis `TESTED BY EMULATOR: PASS` kecuali langkah tes emulator pada build tersebut benar-benar sukses.
7. Semua kandidat rilis dipublikasikan sebagai **Beta** terlebih dahulu. Jangan promosikan ke Stable sebelum pengguna menguji Beta dan menyetujuinya.
8. Saat melanjutkan pekerjaan, periksa status Actions, commit, release, dan isi workflow terbaru. Jangan mengulang status atau nomor build lama tanpa verifikasi.

## Kebijakan perubahan tanpa kejutan — WAJIB

Pengguna meminta agar tidak ada perubahan NexCam yang terjadi diam-diam atau tanpa disadari. Terapkan aturan berikut pada setiap sesi dan setiap commit:

1. **Tidak boleh ada perubahan tersembunyi.** Sebelum mengubah kode, konfigurasi, dependency, workflow, UI, perilaku aplikasi, atau dokumentasi yang berdampak pada produk, jelaskan secara singkat apa yang akan diubah dan alasannya. Untuk tugas yang sudah jelas diminta pengguna, pengumuman singkat cukup; jangan meminta persetujuan berulang untuk detail implementasi yang memang diperlukan.
2. **Batasi ruang lingkup.** Ubah hanya bagian yang diperlukan untuk permintaan aktif. Jangan melakukan refactor, merapikan kode, mengganti desain, mengubah default, menghapus fitur, mengganti dependency, atau mengubah perilaku lain sebagai bonus tanpa permintaan/izin yang jelas.
3. **Jaga keputusan yang sudah disepakati.** Jangan mengubah posisi kontrol, label, warna, alur Photo/Video, pengaturan kamera, format hasil, atau preferensi desain yang sudah disetujui kecuali pengguna memintanya atau perubahan itu mutlak diperlukan. Jika ada konflik, jelaskan dan tanyakan sebelum mengambil keputusan yang mengubah perilaku/UX.
4. **Laporkan setiap perubahan.** Setelah perubahan, berikan ringkasan file yang diubah, perilaku sebelum/sesudah, alasan, dan hal yang sengaja tidak diubah. Cantumkan commit SHA dan tautan build bila ada. Jangan hanya mengatakan “sudah diperbaiki”.
5. **Jangan menyamarkan perubahan sampingan.** Jika saat pengerjaan ditemukan kebutuhan perubahan tambahan di luar ruang lingkup, berhenti sebelum menerapkannya dan jelaskan pilihan serta dampaknya kepada pengguna.
6. **Jangan mengklaim tanpa bukti.** Bedakan perubahan yang baru ditulis, yang berhasil dikompilasi, yang lolos smoke test, dan yang sudah diverifikasi langsung oleh pengguna. Build sukses bukan bukti seluruh fitur bekerja.
7. **Dokumentasikan keputusan.** Perbarui bagian project memory ini untuk keputusan baru, perubahan arsitektur/perilaku, atau pengecualian terhadap aturan. Baca kembali aturan ini sebelum setiap pekerjaan NexCam berikutnya.

**Prinsip utama:** tidak ada perubahan produk yang tidak dilaporkan; tidak ada perubahan di luar permintaan yang dilakukan diam-diam. Otomatisasi build boleh berjalan sesuai workflow yang sudah disepakati, tetapi perubahan source tetap harus transparan dan dapat ditelusuri lewat commit.

## Sasaran produk dan perangkat

- NexCam adalah aplikasi kamera Android yang dikembangkan dari basis Google Jetpack Camera App.
- Target kompatibilitas utama: POCO X8 Pro. Gunakan kemampuan yang memang tersedia pada source dan platform; jangan mengklaim dukungan atau hasil uji perangkat yang belum diverifikasi.
- Prioritas: aplikasi stabil, tidak crash, alur Photo/Video jelas, pengaturan resolusi berfungsi benar, hasil rekaman sesuai pilihan, lalu peningkatan kualitas foto/video secara bertahap.
- Hindari klaim bahwa pemrosesan AI/denoise sudah efektif sebelum hasilnya benar-benar diuji.

## Persyaratan UI dan fitur yang sudah disepakati

- Hilangkan mode Auto/Hybrid capture; pengguna memilih Photo atau Video secara manual.
- Pilihan mode Video harus tetap terlihat dan dapat dipilih.
- Kontrol resolusi video harus membuka popup/dialog pilihan, bukan mengarahkan pengguna ke Settings.
- Pilihan resolusi yang diinginkan: HD 720p, FHD 1080p, UHD 4K.
- Memilih UHD harus benar-benar menghasilkan file UHD, bukan hanya mengubah label UI.
- Rasio video yang ditargetkan: 16:9.
- Icon aplikasi: pilihan desain nomor 1 yang disetujui pengguna; sederhana, bermakna, simetris, dengan nuansa kamera modern.
- Filter dan mode portrait dapat dikembangkan setelah alur inti dan stabilitas terjaga.
- Pengembangan multi-frame/AI denoise sebelumnya belum memberi peningkatan yang memuaskan; jangan menganggap fitur itu selesai.

## Standar checklist setiap GitHub Release

Setiap release changelog wajib berbentuk checklist yang mudah dibaca dan dibagi menjadi bagian berikut:

### Build & Emulator
- Checklist build/kompilasi.
- Checklist instalasi APK di emulator.
- Checklist aplikasi berhasil dibuka dan tetap berjalan.
- Checklist pemeriksaan crash/logcat.
- Cantumkan `TESTED BY EMULATOR: PASS` hanya jika semua kondisi smoke test yang disebutkan benar-benar lulus. Jelaskan batas tesnya; startup smoke test bukan bukti semua fitur kamera berfungsi.

### Fitur Kamera
Periksa dan laporkan secara terpisah, setidaknya:
- Mode Photo.
- Mode Video.
- Perpindahan Photo/Video tanpa crash.
- Popup pilihan HD/FHD/UHD.
- File hasil rekaman sesuai resolusi yang dipilih.
- Rasio video 16:9.
- Thumbnail dan pembukaan Galeri/penampil media.

Centang `[x]` hanya jika tes yang sesuai benar-benar dijalankan dan lulus pada build tersebut. Jika belum diuji, gunakan `[ ]` dan tulis bahwa tes belum dilakukan. Build sukses tidak otomatis berarti fitur lulus.

### Pengecekan real usage
Gunakan label **Pengecekan real usage**, bukan judul pengujian POCO/perangkat fisik. Bagian ini menilai penggunaan langsung, termasuk:
- Alur penggunaan kamera sehari-hari.
- Kualitas foto dan video.
- Performa dan respons aplikasi.
- Stabilitas selama penggunaan.
- Pengalaman penggunaan secara keseluruhan.

Status real usage tetap belum diuji sampai pengguna melakukan penggunaan langsung dan memberikan hasilnya. Target POCO X8 Pro tetap menjadi acuan kompatibilitas, tetapi jangan menandai perangkat telah diuji fisik tanpa bukti.

## Workflow build saat ini

Berdasarkan `.github/workflows/android-build.yml` pada commit yang tercatat:
- Push ke `main` dan `workflow_dispatch` menjalankan build.
- APK dibangun dengan task Gradle `:app:assembleStableDebug`.
- Tes emulator memakai Android API 35 pada GitHub-hosted Ubuntu dengan KVM hardware acceleration diaktifkan secara eksplisit sebelum emulator dijalankan. Langkah ini memasang APK, membuka `com.nexcam.camera`, menunggu 20 detik, memeriksa proses, dan memeriksa logcat untuk crash startup.
- APK artifact memiliki retensi 1 hari.
- GitHub Release dipublikasikan sebagai prerelease/Beta.
- Pembersihan terjadwal menghapus prerelease dengan tag `nexcam-test-` atau `nexcam-beta-` yang berumur lebih dari 24 jam.
- Telegram merupakan langkah opsional dan memerlukan secrets yang sesuai.

**Penting:** smoke test emulator saat ini hanya memvalidasi instalasi dan startup dasar. Ia belum otomatis membuktikan mode Photo/Video, pemilihan resolusi, metadata/resolusi file video, galeri, atau kualitas gambar.

## Strategi emulator cloud

- Tidak perlu membuat repository emulator terpisah untuk saat ini. Build dan smoke test tetap satu pipeline NexCam agar APK yang diuji selalu berasal dari commit/build yang sama.
- Kegagalan emulator pada run #105/#106/#108 bukan crash NexCam: log menunjukkan `adb: device 'emulator-5554' not found` dan `Timeout waiting for emulator to boot`. Emulator action mendeteksi akselerasi Linux nonaktif (`disable-linux-hw-accel: true`).
- Perbaikan diarahkan ke penyebab infrastruktur: aktifkan permission KVM di runner Ubuntu, verifikasi `/dev/kvm` dengan `kvm-ok`, dan set `disable-linux-hw-accel: false` agar emulator memakai akselerasi hardware. Jangan centang hasil emulator sampai job baru benar-benar lulus.
- Trigger push mengabaikan perubahan `project-memory/**` dan `README.md`, supaya pembaruan dokumentasi tidak menghabiskan build Android.

## Riwayat keputusan dan perubahan terakhir

- `55d84ab` — menambahkan checklist pengujian ke changelog release.
- `55c009c` — mengganti item pengecekan perangkat spesifik menjadi **Pengecekan real usage**.
- Workflow utama: `.github/workflows/android-build.yml`.
- Skrip patch proyek: `scripts/prepare-nexcam.py`.
- Tes regresi popup kualitas video pernah ditambahkan pada skrip persiapan source; verifikasi keberadaannya di branch terbaru sebelum mengandalkannya.

## Cara melanjutkan

Saat pengguna mengetik “NexCam” atau meminta melanjutkan proyek:
1. Baca dokumen ini.
2. Periksa commit `main`, workflow, Actions runs yang aktif/terbaru, dan releases.
3. Jangan membatalkan build aktif.
4. Pilih satu perbaikan yang jelas, commit secara aman, dan biarkan build baru berjalan terpisah.
5. Laporkan hasil faktual: commit, run link, langkah yang lulus/gagal, APK/release link jika tersedia, dan tes yang belum dilakukan.
6. Setelah setiap perubahan penting pada keputusan atau pengujian, perbarui dokumen ini agar menjadi catatan proyek yang selalu mengikuti perkembangan.


- Perubahan strategi emulator cloud: aktifkan KVM pada GitHub-hosted Ubuntu dan pertahankan smoke test minimal (install, launch, tunggu 20 detik, cek proses/logcat). Hasil pertama setelah perubahan wajib diverifikasi sebelum dinyatakan lulus.

## Perbaikan UHD setelah uji Beta #115
- Pengguna melaporkan pilihan UHD masih menghasilkan/menampilkan FHD pada pengujian langsung.
- Diagnosis kode: sesi kamera menghitung mode stabilisasi dari preferensi AUTO. Pada kombinasi perangkat tertentu, EIS/video stabilization dapat membuat CameraX menurunkan kualitas stream dari UHD ke FHD.
- Commit `e9b87a5` mengubah resolusi sesi: saat UHD dipilih, mode stabilisasi aktif dipaksa OFF agar UHD diprioritaskan; preferensi stabilisasi pengguna tetap tersimpan dan dipakai lagi saat memilih HD/FHD.
- Ini adalah mitigasi kompatibilitas, belum bukti bahwa POCO X8 Pro sudah menghasilkan file 3840×2160. Verifikasi wajib: tes build, smoke test emulator, lalu pengguna memeriksa resolusi file hasil rekaman di perangkat.


## Follow-up after Beta build #123
- User reports the blur transition still feels abrupt and shows a black frame during Photo/Video and front/rear switching. Build #123's previous transition fix is not accepted as complete.
- User also reports UHD still records at FHD; popup selection alone is not sufficient proof of 4K.
- Commit `89c8a15` updates the source-preparation patch:
  - Wait for CameraX to provide the replacement `SurfaceRequest` before starting the blur; animate over 420 ms and apply blur only to the active viewfinder, not the black background container.
  - Request UHD using SDR dynamic range because some devices expose UHD only for SDR.
- Build run #124 is queued: https://github.com/kajo411/nexcam/actions/runs/50706839343
- These changes are diagnostic/mitigation steps, not confirmed fixes. The UHD file must be verified as 3840×2160 on a real device, and the transition must be visually checked for smoothness and absence of black frames before marking complete.


## Follow-up after UHD still falling back to FHD
- Commit `06bd1fec` changes the CameraX Recorder quality selector: UHD now uses `QualitySelector.from(UHD)` with no lower-quality fallback. HD/FHD retain the previous fallback behavior.
- Existing NexCam patches keep video at 16:9 and request SDR for UHD. The intent is to let the active rear-camera HAL expose/select its real UHD profile, and to prevent a silent FHD recording from being treated as UHD.
- If the HAL does not expose a compatible UHD stream, recording should fail visibly rather than silently downgrade. This is not yet proof that the target POCO firmware exposes a compatible 4K stream; the resulting file must still be checked for 3840×2160 on the real device.
- Release-note template was simplified in commit `61b90c43` to list only the actual UHD fallback behavior change; build/emulator status was removed from the changelog.
- Build for the strict UHD change: https://github.com/kajo411/nexcam/actions/runs/50712900096 (in progress at last check). A second build for the updated release-note template was queued: https://github.com/kajo411/nexcam/actions/runs/50712923624.


## Photo filter implementation — 21 December 2026
- User requested continuing with the photo filter feature. Previously agreed filter labels: OFF, NAT, VIV, HCNAT; filters must affect saved photos, not just a camera preview.
- Added a post-capture photo filter selector with four color looks. Filtered photos are saved as a separate JPEG copy in MediaStore; the original capture remains unchanged. Video media is not filtered.
- Implementation lives in `scripts/prepare-nexcam.py` and generates `NexCamPhotoFilter.kt`, the post-capture filter controls, preview rendering, and filtered-copy save path.
- Commits: `f1b1ddf` (initial filter controls), `3de8779` (save pipeline), `35a8aea` (preview rendering optimization), `ff24affa` (release-note template).
- Build runs triggered by these commits: #165, #166, #167 and #168; do not cancel any active run. Latest known queued run: https://github.com/kajo411/nexcam/actions/runs/50733197718 (run #167); workflow-note update is also queued after commit `ff24affa`.
- Build, emulator startup, and UI interaction are not yet verified for this feature. Do not claim filters are fully tested until build and emulator checks complete. Add a dedicated UI regression test and verify the visual filter output before considering this feature complete.


## Filter build diagnosis update — 21 December 2026
- First intermediate filter commit `f1b1ddf` failed Kotlin compilation because the initial UI wiring referenced the not-yet-added save callback, MediaViewer filter parameter, and PostCaptureLayout slot. Exact diagnostics were limited to those integration gaps.
- Follow-up commit `3de8779` added the filter-controls slot, preview parameter, and filtered-copy save callback. Its build #166 passed Gradle compilation and launcher-icon packaging; KVM setup passed and the Android API 35 smoke test was running at the last check.
- Follow-up commit `35a8aea` caches the filtered preview bitmap across unrelated recompositions. The workflow release-note commit is `ff24affa`; its build #168 also passed Gradle compilation, icon packaging, and KVM setup. Emulator smoke test was still running at the last check.
- README filter documentation commit: `ac45b36`. Project-memory update commit: `babc907`.
- Do not mark the feature complete yet: wait for #168 emulator smoke test and Beta release; then exercise the filter controls on an emulator with a captured image and verify a saved filtered JPEG.


## Beta #168 release and emulator follow-up — 21 December 2026
- Final filter source/release-note commit: `ff24affa63c36fd15879630dd87701bb9b754006`.
- GitHub Actions run #168 completed successfully: Gradle APK build, launcher icon verification, KVM setup, Android API 35 install/launch smoke test, APK artifact upload, and GitHub Release publication all passed.
- Published APK: https://github.com/kajo411/nexcam/releases/download/nexcam-beta-000168-01/app-stable-debug.apk
- Release page: https://github.com/kajo411/nexcam/releases/tag/nexcam-beta-000168-01
- Installed Beta #168 in a separate Limrun Android emulator. App launched, camera permission flow completed, and the camera screen rendered. The emulator's virtual camera feed was black and tapping capture returned `Image Capture Failure`; this prevented manual navigation to the post-capture filter strip and verification of saving a filtered JPEG. This is an emulator camera-input limitation, not an app-launch crash.
- Feature status: filter editor is implemented and compiles; filtered JPEG saving is designed as a separate copy, leaving the original intact. The standard API 35 smoke test passed, but filter interaction and output-file pixel verification remain pending on a device/emulator with a working camera input. Live camera preview filters are not included in this first filter pass.
- Latest docs-only project-memory commit is this update; README and project-memory changes are excluded from Android build triggers.


## Portrait mode implementation — 21 December 2026
- User approved implementation and push of Portrait mode with an f/4.0 look.
- NexCam build preparation script adds an optional CameraX Bokeh capture sub-mode. It is exposed only when the active camera reports native BOKEH extension support; unsupported cameras do not show a fake Portrait option.
- UI label: `PORTRAIT · f/4.0`. The f/4.0 value is a creative-look label, not a physical aperture change; CameraX Extensions controls OEM bokeh processing and does not expose a standard f-number control.
- The original photo capture flow is reused through CameraSessionBinding.SingleCamera. Portrait is a selectable Photo sub-mode, not the default mode.
- Beta v1 baseline remains build #176, source commit `aee7a984e88011c724ac2cbc74dfd398c1eb4251`. Release cleanup workflow now retains Beta #176 and the current build, rather than older #120/#174 releases.
- User-facing changelogs remain limited to features actually added or bugs actually fixed; omit build/emulator/testing status.

## Zoom control refinement after Beta #199 — 21 December 2026
- User tested Beta #199 and reported the zoom control cluster sits too far toward the edge / is not centered enough, and zoom changes feel abrupt rather than smooth.
- Build #199 source commit: `6c05b57e6db8dd02bcf1473ce3913b7587a4e5a3`; GitHub Actions run #199 completed successfully: https://github.com/kajo411/nexcam/actions/runs/50777984859.
- Follow-up source commit `93793aab4c802ce27a9055669168404ea96888b3` updates `scripts/prepare-nexcam.py`:
  - Center the scaled zoom controls within their available weighted layout area, keeping the Filter control at the right.
  - Change zoom-control selection from immediate `setAbsoluteZoom` to the scaffold's animated `animateZoomTo` API; debug-overlay zoom remains immediate.
- This is a source-level refinement only. Verify the next build compiles, then user should confirm the visual centering and zoom transition on device before marking either behavior complete.

## Migrasi signing key permanen — 21 December 2026
- User approved creating a permanent NexCam Android signing key so future Beta APKs can update the installed app without uninstalling each time.
- Build #200 is the current comparison point. Its GitHub Actions run completed successfully: https://github.com/kajo411/nexcam/actions/runs/50780211415.
- APK signer certificate fingerprints were extracted from the actual APK artifacts:
  - Beta #199: `0e9821628126dfe93ab12a3a640998640589ee4d9a0f6516824c438c6103c896`
  - Beta #200: `d4e062052df665636c8e3afd670db4c57d9f39d4a4e1d9281bba43de4337c198`
  - These are different certificates. The current CI debug signing identity is not stable between these runs; do not claim Beta #199 -> #200 in-place update compatibility.
- A permanent upload keystore was generated outside the repository. Alias: `nexcam-upload`; certificate SHA-256: `BE:F5:A3:33:85:B2:09:8A:A4:34:66:12:00:99:FA:76:29:2F:57:BC:E8:AE:04:FE:45:0B:98:59:64:B4:41:44`.
- The keystore and one-time GitHub Secrets value bundle were provided to the user. **Never commit the keystore, passwords, or base64-encoded keystore into the repository or logs.**
- GitHub connector permissions do not expose the Actions Secrets write API. User must add these repository Actions secrets manually before workflow integration/build:
  - `NEXCAM_KEYSTORE_BASE64`
  - `NEXCAM_KEYSTORE_PASSWORD`
  - `NEXCAM_KEY_ALIAS`
  - `NEXCAM_KEY_PASSWORD`
- Migration remains pending. Do not change the build workflow to require signing secrets until the user confirms all four secrets have been added, otherwise the automatic push build would fail.
- Once configured, update only signing configuration and monotonically increasing `versionCode`; preserve `applicationId = com.nexcam.camera`. Use the same key for Beta and later Stable.
- Because the currently installed Beta uses a different signer from the new permanent key, a one-time uninstall/reinstall will be required when switching to the first permanently signed APK. After that migration, future APKs signed by this same key should install as updates and preserve app data.
