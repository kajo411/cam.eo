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
        "return listOfNotNull(twelveMp, fiftyMp ?: MySize(8160, 6120)).distinctBy { it.pixels }",
        1
    )
    iqm_path.write_text(iqm, encoding="utf-8")

# Mark the selected resolution before the preview rebuilds its capture use case.
main = main_path.read_text(encoding="utf-8")
old_select = "            onSelect.invoke(index, selectedResolution.buttonViewId != clickedViewId)"
new_select = """            getSharedPreferences("leicam_camera", MODE_PRIVATE).edit()
                .putBoolean("upscale_50mp", clickedViewId == R.id.leicam_photo_50mp)
                .apply()
            onSelect.invoke(index, selectedResolution.buttonViewId != clickedViewId)"""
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
    "fun createFilteredCopy(resolver: ContentResolver, source: Uri, preset: String, target50mp: Boolean = false, autoHdr: Boolean = false): Uri? {",
    1
)
processor = processor.replace(
    """                if (info.size.width.toLong() * info.size.height.toLong() > 24_000_000L) {
                    decoder.setTargetSampleSize(2)
                }""",
    """                val sourcePixels = info.size.width.toLong() * info.size.height.toLong()
                // Preserve a genuine sensor 50MP JPEG byte-for-byte instead of
                // decoding it into a smaller bitmap and accidentally losing detail.
                if (target50mp && sourcePixels >= 40_000_000L) {
                    throw IllegalStateException("Native 50MP image: keep original JPEG")
                }
                if (sourcePixels > 24_000_000L) {
                    decoder.setTargetSampleSize(2)
                }""",
    1
)
processor = processor.replace(
    """            denoiseChromaAndLiftShadows(graded!!)

            val values = ContentValues().apply {""",
    """            denoiseChromaAndLiftShadows(graded!!)
            if (autoHdr) applySingleFrameAutoHdr(graded!!)
            // The decoded source is no longer needed; release it before allocating
            // the large output bitmap to reduce peak memory pressure.
            decoded?.recycle()
            decoded = null

            if (target50mp) {
                val upscaled = Bitmap.createScaledBitmap(graded!!, 8160, 6120, true)
                if (upscaled !== graded) {
                    graded?.recycle()
                    graded = upscaled
                }
            }

            val values = ContentValues().apply {""",
    1
)
if "private fun applySingleFrameAutoHdr" not in processor:
    helper = r'''
    // Gentle single-frame highlight compression and shadow lift. This is
    // computational HDR-style tone mapping, not multi-exposure sensor HDR.
    private fun applySingleFrameAutoHdr(bitmap: Bitmap) {
        val width = bitmap.width
        val height = bitmap.height
        val pixels = IntArray(width * height)
        bitmap.getPixels(pixels, 0, width, 0, 0, width, height)
        for (i in pixels.indices) {
            val c = pixels[i]
            val a = c ushr 24
            fun tone(v: Int): Int {
                val x = v / 255f
                val lifted = x + 0.10f * (1f - x) * (1f - x)
                val compressed = lifted / (0.82f + 0.18f * lifted)
                return (compressed * 255f).toInt().coerceIn(0, 255)
            }
            val r = tone((c shr 16) and 255)
            val g = tone((c shr 8) and 255)
            val b = tone(c and 255)
            pixels[i] = (a shl 24) or (r shl 16) or (g shl 8) or b
        }
        bitmap.setPixels(pixels, 0, width, 0, 0, width, height)
    }

'''
    processor = processor.replace("    private fun colorMatrixFor(preset: String): ColorMatrix? {", helper + "    private fun colorMatrixFor(preset: String): ColorMatrix? {", 1)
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
                                    val target50mp = preferences.getBoolean("upscale_50mp", false)
                                    val autoHdr = preferences.getBoolean("hdr_auto", true)
                                    ensureBackgroundThread {
                                        val filteredUri = LeicamFilterProcessor.createFilteredCopy(
                                            contentResolver, savedUri, selectedFilter, target50mp, autoHdr
                                        )"""
if "target50mp = preferences.getBoolean" not in preview:
    if old_callback not in preview:
        raise SystemExit("Could not find existing post-capture filter callback to extend.")
    preview = preview.replace(old_callback, new_callback, 1)
preview_path.write_text(preview, encoding="utf-8")

print("Installed 50MP upscaled output fallback and Auto HDR / Off single-frame processing.")
