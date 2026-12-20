#!/usr/bin/env python3
"""Add LEICAM native-resolution capture and single-frame detail processing."""
from pathlib import Path
import re
import sys

root = Path(sys.argv[1]).resolve()
base = root / "app/src/main"
iqm_path = base / "kotlin/org/fossify/camera/helpers/ImageQualityManager.kt"
my_size_path = base / "kotlin/org/fossify/camera/models/MySize.kt"
main_path = base / "kotlin/org/fossify/camera/activities/MainActivity.kt"
preview_path = base / "kotlin/org/fossify/camera/implementations/CameraXPreview.kt"
processor_path = base / "kotlin/org/fossify/camera/helpers/LeicamFilterProcessor.kt"
layout_path = base / "res/layout/activity_main.xml"

# Expose only the genuine 12MP 4:3 mode; never synthesize a 50MP output.
iqm = iqm_path.read_text(encoding="utf-8")
if "MySize(8160, 6120)" not in iqm:
    iqm = iqm.replace(
        "return listOfNotNull(twelveMp, fiftyMp).distinctBy { it.pixels }",
        "return listOfNotNull(twelveMp).distinctBy { it.pixels }",
        1
    )
    iqm_path.write_text(iqm, encoding="utf-8")

# Keep the native resolution selector unchanged; only its genuine 12MP option is exposed.
main = main_path.read_text(encoding="utf-8")

# Add a compact HDR mode selector beside Filter, with persisted Auto HDR / Off state.
if 'android:id="@+id/leicam_hdr_toggle"' not in layout_path.read_text(encoding="utf-8"):
    layout = layout_path.read_text(encoding="utf-8")
    hdr_view = """    <TextView
        android:id="@+id/leicam_hdr_toggle"
        android:layout_width="68dp"
        android:layout_height="30dp"
        android:layout_marginEnd="8dp"
        android:layout_marginBottom="5dp"
        android:background="@drawable/camera_button_background"
        android:gravity="center"
        android:text="HDR Auto"
        android:textColor="#FFFF5252"
        android:textSize="10sp"
        android:textStyle="bold"
        android:contentDescription="Toggle Auto HDR"
        android:clickable="true"
        android:focusable="true"
        app:layout_constraintBottom_toTopOf="@id/camera_mode_holder"
        app:layout_constraintEnd_toStartOf="@id/leicam_filter_toggle" />

"""
    anchor = '    <TextView\n        android:id="@+id/leicam_filter_toggle"'
    if anchor not in layout:
        raise SystemExit("Could not find Filter control to place HDR selector.")
    layout = layout.replace(anchor, hdr_view + anchor, 1)
    layout_path.write_text(layout, encoding="utf-8")

if "private fun setupLeicamHdrToggle()" not in main:
    # Make sure the toggle is initialized with the existing LEICAM controls.
    hook = "        setupLeicamFilters()\n"
    if hook not in main:
        raise SystemExit("Could not find LEICAM filter setup hook.")
    main = main.replace(hook, hook + "        setupLeicamHdrToggle()\n", 1)
    method = r'''
    private fun setupLeicamHdrToggle() {
        val preferences = getSharedPreferences("leicam_camera", MODE_PRIVATE)
        fun refresh() {
            val enabled = preferences.getBoolean("hdr_auto", true)
            binding.leicamHdrToggle.text = if (enabled) "HDR Auto" else "HDR Off"
            binding.leicamHdrToggle.setTextColor(
                if (enabled) 0xFFFF5252.toInt() else 0xFFF5F5F5.toInt()
            )
        }
        refresh()
        binding.leicamHdrToggle.setOnClickListener {
            preferences.edit()
                .putBoolean("hdr_auto", !preferences.getBoolean("hdr_auto", true))
                .apply()
            refresh()
        }
    }

'''
    anchor = "    private fun animateCameraToggle() {"
    if anchor not in main:
        raise SystemExit("Could not find MainActivity method insertion point for HDR.")
    main = main.replace(anchor, method + anchor, 1)

main_path.write_text(main, encoding="utf-8")

# Extend the safe JPEG-copy pipeline with optional single-frame detail processing.
processor = processor_path.read_text(encoding="utf-8")
processor = processor.replace(
    """                if (info.size.width.toLong() * info.size.height.toLong() > 24_000_000L) {
                    decoder.setTargetSampleSize(2)
                }""",
    """                // Keep the camera's native capture dimensions; no synthetic upscaling.
                if (info.size.width.toLong() * info.size.height.toLong() > 24_000_000L) {
                    decoder.setTargetSampleSize(2)
                }""",
    1
)
processor = processor.replace(
    """            denoiseChromaAndLiftShadows(graded!!)

            val values = ContentValues().apply {""",
    """            // Sensor ISP handles capture denoising; avoid destructive single-frame smoothing.

            val values = ContentValues().apply {""",
    1
)
if "private fun applySingleFrameAutoHdr" not in processor:
    helper = r"""
    // Single-frame detail mode: edge-aware chroma denoise and restrained
    // luminance micro-contrast. Not a replacement for multi-frame sensor HDR.
    private fun applySingleFrameAutoHdr(bitmap: Bitmap) {
        val width = bitmap.width
        val height = bitmap.height
        if (width < 3 || height < 3) return
        val source = IntArray(width * height)
        val output = IntArray(width * height)
        bitmap.getPixels(source, 0, width, 0, 0, width, height)
        source.copyInto(output)
        fun luminance(c: Int): Int =
            (((c shr 16 and 255) * 77 + (c shr 8 and 255) * 150 + (c and 255) * 29) shr 8)

        for (row in 1 until height - 1) {
            for (col in 1 until width - 1) {
                val i = row * width + col
                val center = source[i]
                val centerY = luminance(center)
                var sumR = 0
                var sumG = 0
                var sumB = 0
                var count = 0
                var sumY = 0
                for (dy in -1..1) for (dx in -1..1) {
                    val p = source[i + dy * width + dx]
                    val py = luminance(p)
                    sumY += py
                    if (kotlin.math.abs(py - centerY) <= 20) {
                        sumR += (p shr 16) and 255
                        sumG += (p shr 8) and 255
                        sumB += p and 255
                        count++
                    }
                }
                val r = (center shr 16) and 255
                val g = (center shr 8) and 255
                val b = center and 255
                val nr = if (count > 1) (r * 72 + (sumR / count) * 28) / 100 else r
                val ng = if (count > 1) (g * 72 + (sumG / count) * 28) / 100 else g
                val nb = if (count > 1) (b * 72 + (sumB / count) * 28) / 100 else b
                val detail = ((centerY - sumY / 9) * 0.30f).toInt().coerceIn(-14, 14)
                output[i] = (center and -0x1000000) or
                    ((nr + detail).coerceIn(0, 255) shl 16) or
                    ((ng + detail).coerceIn(0, 255) shl 8) or
                    (nb + detail).coerceIn(0, 255)
            }
        }
        bitmap.setPixels(output, 0, width, 0, 0, width, height)
    }

    private fun colorMatrixFor(preset: String): ColorMatrix? {
"""
    processor = processor.replace(
        "    private fun colorMatrixFor(preset: String): ColorMatrix? {",
        helper,
        1
    )
processor_path.write_text(processor, encoding="utf-8")

# Pass selected modes to the post-capture image processor.
preview = preview_path.read_text(encoding="utf-8")

# Configure Camera2 sensor ISP using the best supported NR and edge modes.
import_anchor = "import androidx.camera.core.Camera\n"
import_block = (
    "import android.hardware.camera2.CameraCharacteristics\n"
    "import android.hardware.camera2.CaptureRequest\n"
    "import androidx.camera.camera2.interop.Camera2CameraInfo\n"
    "import androidx.camera.camera2.interop.Camera2Interop\n"
)
if "import androidx.camera.camera2.interop.Camera2Interop" not in preview:
    if import_anchor not in preview:
        raise SystemExit("Camera2 ISP import anchor missing.")
    preview = preview.replace(import_anchor, import_block + import_anchor, 1)
old_builder = """    private fun buildImageCapture(resolution: Size, rotation: Int): ImageCapture {
        return Builder()
            .setCaptureMode(getCaptureMode())
            .setFlashMode(flashMode)
            .setJpegQuality(config.photoQuality)
            .setTargetRotation(rotation)
            .setResolutionSelector(getResolutionSelector(resolution))
            .build()
    }"""
new_builder = """    private fun buildImageCapture(resolution: Size, rotation: Int): ImageCapture {
        val builder = Builder()
            .setCaptureMode(getCaptureMode())
            .setFlashMode(flashMode)
            .setJpegQuality(config.photoQuality)
            .setTargetRotation(rotation)
            .setResolutionSelector(getResolutionSelector(resolution))
        val cameraInfo = cameraProvider?.availableCameraInfos
            ?.let { infos -> runCatching { cameraSelector.filter(infos).firstOrNull() }.getOrNull() }
        if (cameraInfo != null) {
            val camera2Info = Camera2CameraInfo.from(cameraInfo)
            val highQuality = activity.getSharedPreferences("leicam_camera", Context.MODE_PRIVATE)
                .getBoolean("hdr_auto", true)
            val nrModes = camera2Info.getCameraCharacteristic(
                CameraCharacteristics.NOISE_REDUCTION_AVAILABLE_NOISE_REDUCTION_MODES
            )
            val nrMode = when {
                highQuality && nrModes?.contains(CaptureRequest.NOISE_REDUCTION_MODE_HIGH_QUALITY) == true -> CaptureRequest.NOISE_REDUCTION_MODE_HIGH_QUALITY
                nrModes?.contains(CaptureRequest.NOISE_REDUCTION_MODE_FAST) == true -> CaptureRequest.NOISE_REDUCTION_MODE_FAST
                nrModes?.contains(CaptureRequest.NOISE_REDUCTION_MODE_HIGH_QUALITY) == true -> CaptureRequest.NOISE_REDUCTION_MODE_HIGH_QUALITY
                else -> null
            }
            if (nrMode != null) Camera2Interop.Extender(builder).setCaptureRequestOption(CaptureRequest.NOISE_REDUCTION_MODE, nrMode)
            val edgeModes = camera2Info.getCameraCharacteristic(CameraCharacteristics.EDGE_AVAILABLE_EDGE_MODES)
            val edgeMode = when {
                highQuality && edgeModes?.contains(CaptureRequest.EDGE_MODE_HIGH_QUALITY) == true -> CaptureRequest.EDGE_MODE_HIGH_QUALITY
                edgeModes?.contains(CaptureRequest.EDGE_MODE_FAST) == true -> CaptureRequest.EDGE_MODE_FAST
                edgeModes?.contains(CaptureRequest.EDGE_MODE_HIGH_QUALITY) == true -> CaptureRequest.EDGE_MODE_HIGH_QUALITY
                else -> null
            }
            if (edgeMode != null) Camera2Interop.Extender(builder).setCaptureRequestOption(CaptureRequest.EDGE_MODE, edgeMode)
        }
        return builder.build()
    }"""
if old_builder in preview:
    preview = preview.replace(old_builder, new_builder, 1)
elif "Camera2Interop.Extender(builder)" not in preview:
    raise SystemExit("ImageCapture builder anchor missing for Camera2 ISP tuning.")

old_callback = """                                    val selectedFilter = activity.getSharedPreferences(
                                        "leicam_camera", Context.MODE_PRIVATE
                                    ).getString("filter", "original") ?: "original"
                                    ensureBackgroundThread {
                                        val filteredUri = LeicamFilterProcessor.createFilteredCopy(
                                            contentResolver, savedUri, selectedFilter,
                                            preferences.getBoolean("ai_enhance", false)
                                        )"""
new_callback = """                                    val preferences = activity.getSharedPreferences(
                                        "leicam_camera", Context.MODE_PRIVATE
                                    )
                                    val selectedFilter = preferences.getString("filter", "original") ?: "original"
                                    ensureBackgroundThread {
                                        val filteredUri = LeicamFilterProcessor.createFilteredCopy(
                                            contentResolver, savedUri, selectedFilter
                                        )"""
if old_callback in preview:
    preview = preview.replace(old_callback, new_callback, 1)
elif "LeicamFilterProcessor.createFilteredCopy(" not in preview:
    raise SystemExit("Could not find post-capture filter callback.")
preview_path.write_text(preview, encoding="utf-8")

print("Installed native 12MP capture and Auto HDR / Off single-frame detail processing.")


# --- LEICAM optional AI-light enhancement ----------------------------------
# This is a local adaptive image-processing pass (not a cloud or generative model).
# It is opt-in and leaves the original capture untouched.
_layout = layout_path.read_text(encoding="utf-8")
if 'android:id="@+id/leicam_ai_toggle"' not in _layout:
    _ai_view = """    <TextView
        android:id="@+id/leicam_ai_toggle"
        android:layout_width="42dp"
        android:layout_height="30dp"
        android:layout_marginEnd="6dp"
        android:layout_marginBottom="5dp"
        android:background="@drawable/camera_button_background"
        android:gravity="center"
        android:text="AI"
        android:textColor="#FFF5F5F5"
        android:textSize="11sp"
        android:textStyle="bold"
        android:contentDescription="Toggle AI light enhancement"
        android:clickable="true"
        android:focusable="true"
        app:layout_constraintBottom_toTopOf="@id/camera_mode_holder"
        app:layout_constraintEnd_toStartOf="@id/leicam_hdr_toggle" />

"""
    _anchor = '    <TextView\n        android:id="@+id/leicam_hdr_toggle"'
    if _anchor not in _layout:
        raise SystemExit("AI Enhance: HDR toggle layout anchor not found.")
    _layout = _layout.replace(_anchor, _ai_view + _anchor, 1)
    layout_path.write_text(_layout, encoding="utf-8")

_main = main_path.read_text(encoding="utf-8")
if "private fun setupLeicamAiToggle()" not in _main:
    _hook = "        setupLeicamHdrToggle()\n"
    if _hook not in _main:
        raise SystemExit("AI Enhance: HDR initialization hook not found.")
    _main = _main.replace(_hook, _hook + "        setupLeicamAiToggle()\n", 1)
    _method = r'''
    private fun setupLeicamAiToggle() {
        val preferences = getSharedPreferences("leicam_camera", MODE_PRIVATE)
        fun refresh() {
            val enabled = preferences.getBoolean("ai_enhance", false)
            binding.leicamAiToggle.text = if (enabled) "AI ON" else "AI"
            binding.leicamAiToggle.setTextColor(
                if (enabled) 0xFFFF5252.toInt() else 0xFFF5F5F5.toInt()
            )
            binding.leicamAiToggle.contentDescription =
                if (enabled) "AI light enhancement enabled" else "Enable AI light enhancement"
        }
        refresh()
        binding.leicamAiToggle.setOnClickListener {
            preferences.edit()
                .putBoolean("ai_enhance", !preferences.getBoolean("ai_enhance", false))
                .apply()
            refresh()
        }
    }

'''
    _anchor = "    private fun animateCameraToggle() {"
    if _anchor not in _main:
        raise SystemExit("AI Enhance: MainActivity method insertion anchor not found.")
    _main = _main.replace(_anchor, _method + _anchor, 1)
    main_path.write_text(_main, encoding="utf-8")

_preview = preview_path.read_text(encoding="utf-8")
_old = 'val selectedFilter = preferences.getString("filter", "original") ?: "original"'
_new = 'val selectedFilter = preferences.getString("filter", "original") ?: "original"'
if _old in _preview:
    _preview = _preview.replace(_old, _new, 1)
elif _new not in _preview:
    raise SystemExit("AI Enhance: capture preference anchor not found.")
preview_path.write_text(_preview, encoding="utf-8")

_processor = processor_path.read_text(encoding="utf-8")
_ai_call = '            if (aiEnabled) applySingleFrameAutoHdr(graded!!)'
if _ai_call not in _processor:
    _marker = '            // Sensor ISP handles capture denoising; avoid destructive single-frame smoothing.'
    if _marker not in _processor:
        raise SystemExit("AI Enhance: processor insertion anchor not found.")
    _processor = _processor.replace(_marker, _ai_call + "\n", 1)

_old_name = 'put(MediaStore.Images.Media.DISPLAY_NAME, "leicam_" + preset + "_" + System.currentTimeMillis() + ".jpg")'
_new_name = 'put(MediaStore.Images.Media.DISPLAY_NAME, if (preset == "ai_light") "leicam_" + System.currentTimeMillis() + "_AI.jpg" else "leicam_" + preset + "_" + System.currentTimeMillis() + ".jpg")'
if _old_name in _processor:
    _processor = _processor.replace(_old_name, _new_name, 1)
elif _new_name not in _processor:
    raise SystemExit("AI Enhance: output filename anchor not found.")

_desc = 'put(MediaStore.Images.Media.DESCRIPTION, if (preset == "ai_light") "LEICAM AI Enhanced: Yes (light on-device processing)" else "LEICAM filter: " + preset)'
if _desc not in _processor:
    _meta_anchor = '                put(MediaStore.Images.Media.MIME_TYPE, "image/jpeg")'
    if _meta_anchor not in _processor:
        raise SystemExit("AI Enhance: MediaStore metadata anchor not found.")
    _processor = _processor.replace(_meta_anchor, _meta_anchor + "\n                " + _desc, 1)
processor_path.write_text(_processor, encoding="utf-8")

print("LEICAM optional AI-light enhancement enabled; original capture remains unchanged.")


# Use a rolling three-row window to keep the optional enhancement memory-safe
# at native 12MP resolution instead of allocating two full-frame IntArrays.
import re as _re
_processor = processor_path.read_text(encoding="utf-8")
_safe_ai = r'''    private fun applySingleFrameAutoHdr(bitmap: Bitmap) {
        val width = bitmap.width
        val height = bitmap.height
        if (width < 3 || height < 3) return

        // Source-informed edge-aware denoising: spatial + luminance range weights.
        // This is deterministic local processing, not a neural-network model.
        fun yOf(c: Int): Int =
            (((c ushr 16 and 255) * 77 + (c ushr 8 and 255) * 150 + (c and 255) * 29) shr 8)

        fun cbOf(c: Int, y: Int): Int =
            (128 + ((((c and 255) - y) * 144) shr 8)).coerceIn(0, 255)

        fun crOf(c: Int, y: Int): Int =
            (128 + (((((c ushr 16) and 255) - y) * 183) shr 8)).coerceIn(0, 255)

        var top = IntArray(width)
        var middle = IntArray(width)
        var bottom = IntArray(width)
        val output = IntArray(width)
        bitmap.getPixels(top, 0, width, 0, 0, width, 1)
        bitmap.getPixels(middle, 0, width, 0, 1, width, 1)

        for (row in 2 until height) {
            bitmap.getPixels(bottom, 0, width, 0, row, width, 1)
            for (col in 1 until width - 1) {
                val center = middle[col]
                val centerY = yOf(center)
                var weightSum = 0
                var ySum = 0
                var cbSum = 0
                var crSum = 0

                for (dy in -1..1) {
                    val line = when (dy) {
                        -1 -> top
                        0 -> middle
                        else -> bottom
                    }
                    for (dx in -1..1) {
                        val sample = line[col + dx]
                        val sampleY = yOf(sample)
                        val difference = kotlin.math.abs(sampleY - centerY)
                        val rangeWeight = when {
                            difference <= 5 -> 256
                            difference <= 11 -> 176
                            difference <= 20 -> 88
                            difference <= 34 -> 28
                            else -> 4
                        }
                        val spatialWeight = if (dx == 0 && dy == 0) 4
                            else if (dx == 0 || dy == 0) 2 else 1
                        val weight = rangeWeight * spatialWeight
                        weightSum += weight
                        ySum += sampleY * weight
                        cbSum += cbOf(sample, sampleY) * weight
                        crSum += crOf(sample, sampleY) * weight
                    }
                }

                val averageY = ySum / weightSum.coerceAtLeast(1)
                val averageCb = cbSum / weightSum.coerceAtLeast(1)
                val averageCr = crSum / weightSum.coerceAtLeast(1)

                // Stronger chroma cleanup in dark regions; restrained luma blending
                // protects fine texture, hair, foliage and lettering.
                val chromaMix = if (centerY < 72) 0.52f else if (centerY < 150) 0.40f else 0.28f
                val lumaMix = if (centerY < 72) 0.24f else 0.13f
                val cleanY = (centerY * (1f - lumaMix) + averageY * lumaMix).toInt()
                val cleanCb = (cbOf(center, centerY) * (1f - chromaMix) + averageCb * chromaMix).toInt()
                val cleanCr = (crOf(center, centerY) * (1f - chromaMix) + averageCr * chromaMix).toInt()

                // Thresholded micro-detail recovery, avoiding amplification of tiny noise.
                val detail = if (kotlin.math.abs(centerY - averageY) >= 3) {
                    ((centerY - averageY) * 0.20f).toInt().coerceIn(-7, 7)
                } else 0
                val finalY = (cleanY + detail).coerceIn(0, 255)
                val cb = cleanCb - 128
                val cr = cleanCr - 128
                val red = (finalY + ((cr * 359) shr 8)).coerceIn(0, 255)
                val green = (finalY - ((cb * 88 + cr * 183) shr 8)).coerceIn(0, 255)
                val blue = (finalY + ((cb * 454) shr 8)).coerceIn(0, 255)

                output[col] = (center and -0x1000000) or
                    (red shl 16) or (green shl 8) or blue
            }
            output[0] = middle[0]
            output[width - 1] = middle[width - 1]
            bitmap.setPixels(output, 0, width, 0, row - 1, width, 1)
            val previous = top
            top = middle
            middle = bottom
            bottom = previous
        }
    }

'''
_pattern = r'    private fun applySingleFrameAutoHdr\(bitmap: Bitmap\) \{.*?(?=    private fun colorMatrixFor\(preset: String\): ColorMatrix\?)'
_processor, _count = _re.subn(_pattern, _safe_ai, _processor, count=1, flags=_re.DOTALL)
if _count != 1:
    raise SystemExit("AI Enhance: could not install memory-safe row-window processor.")
processor_path.write_text(_processor, encoding="utf-8")
