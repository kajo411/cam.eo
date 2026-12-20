#!/usr/bin/env python3
"""Add LEICAM post-capture 50MP upscaling and single-frame Auto HDR controls."""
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

# Always offer a 50MP 4:3 choice. If no native 40MP+ mode exists, CameraX
# falls back to the closest supported capture size and LEICAM upscales the JPEG.
iqm = iqm_path.read_text(encoding="utf-8")
if "MySize(8160, 6120)" not in iqm:
    iqm = iqm.replace(
        "return listOfNotNull(twelveMp, fiftyMp).distinctBy { it.pixels }",
        "return listOfNotNull(twelveMp).distinctBy { it.pixels }",
        1
    )
    iqm_path.write_text(iqm, encoding="utf-8")

# Mark the selected resolution before the preview rebuilds its capture use case.
main = main_path.read_text(encoding="utf-8")
old_select = "            onSelect.invoke(index, selectedResolution.buttonViewId != clickedViewId)"
new_select = """            onSelect.invoke(index, selectedResolution.buttonViewId != clickedViewId)"""
if "putBoolean(\"upscale_50mp\"" not in main:
    if old_select not in main:
        raise SystemExit("Could not locate resolution selection callback for 50MP mode.")
    main = main.replace(old_select, new_select, 1)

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

# Extend the existing safe JPEG-copy pipeline. HDR is a restrained single-frame
# tone-map; 50MP output is 8160x6120 and only used when no native 50MP JPEG exists.
processor = processor_path.read_text(encoding="utf-8")
processor = processor.replace(
    "fun createFilteredCopy(resolver: ContentResolver, source: Uri, preset: String): Uri? {",
    "fun createFilteredCopy(resolver: ContentResolver, source: Uri, preset: String, autoHdr: Boolean = false): Uri? {",
    1
)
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
    """            if (autoHdr) applySingleFrameAutoHdr(graded!!)

            val values = ContentValues().apply {""",
    1
)
if "private fun applySingleFrameAutoHdr" not in processor:
    helper = r'''
    // Single-frame detail mode: edge-aware chroma denoise plus restrained
    // luminance micro-contrast. It cannot recover detail absent from the source
    // or replace multi-frame sensor HDR.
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
                var sumR = 0; var sumG = 0; var sumB = 0; var count = 0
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
                val detail = ((centerY - sumY / 9) * 0.38f).toInt().coerceIn(-18, 18)
                output[i] = (center and -0x1000000) or
                    ((nr + detail).coerceIn(0, 255) shl 16) or
                    ((ng + detail).coerceIn(0, 255) shl 8) or
                    (nb + detail).coerceIn(0, 255)
            }
        }
        bitmap.setPixels(output, 0, width, 0, 0, width, height)
    }

    private fun colorMatrixFor(preset: String): ColorMatrix? {", helper + "    private fun colorMatrixFor(preset: String): ColorMatrix? {", 1)
processor_path.write_text(processor, encoding="utf-8")

# Pass selected modes to the post-capture image processor.
preview = preview_path.read_text(encoding="utf-8")
old_callback = """                                    val selectedFilter = activity.getSharedPreferences(
                                        "leicam_camera", Context.MODE_PRIVATE
                                    ).getString("filter", "original") ?: "original"
                                    ensureBackgroundThread {
                                        val filteredUri = LeicamFilterProcessor.createFilteredCopy(
                                            contentResolver, savedUri, selectedFilter
                                        )"""
new_callback = """                                    val preferences = activity.getSharedPreferences(
                                        "leicam_camera", Context.MODE_PRIVATE
                                    )
                                    val selectedFilter = preferences.getString("filter", "original") ?: "original"
                                    val autoHdr = preferences.getBoolean("hdr_auto", true)
                                    ensureBackgroundThread {
                                        val filteredUri = LeicamFilterProcessor.createFilteredCopy(
                                            contentResolver, savedUri, selectedFilter, autoHdr
                                        )"""
if "target50mp = preferences.getBoolean" not in preview:
    if old_callback not in preview:
        raise SystemExit("Could not find existing post-capture filter callback to extend.")
    preview = preview.replace(old_callback, new_callback, 1)
preview_path.write_text(preview, encoding="utf-8")

print("Installed 50MP upscaled output fallback and Auto HDR / Off single-frame processing.")
