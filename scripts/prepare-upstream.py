#!/usr/bin/env python3
"""Prepare a clean Fossify Camera checkout for the leicam app."""

from pathlib import Path
import re
import sys

root = Path(sys.argv[1]).resolve()
gradle_file = root / "app" / "build.gradle.kts"
properties_file = root / "gradle.properties"
strings_file = root / "app" / "src" / "main" / "res" / "values" / "strings.xml"
config_file = root / "app" / "src" / "main" / "kotlin" / "org" / "fossify" / "camera" / "helpers" / "Config.kt"

for required in (gradle_file, properties_file, strings_file, config_file):
    if not required.is_file():
        raise SystemExit(f"Fossify Camera source layout not recognized: missing {required}")

gradle = gradle_file.read_text(encoding="utf-8")

# Keep Fossify's Kotlin namespace (R classes and source packages depend on it),
# while giving the LEICAM application its own installable package ID.
app_id_line = 'applicationId = project.property("APP_ID").toString()'
if app_id_line not in gradle:
    raise SystemExit("Expected Fossify applicationId declaration was not found.")
gradle = gradle.replace(app_id_line, 'applicationId = "com.leicam.camera"', 1)

namespace_line = 'namespace = project.property("APP_ID").toString()'
if namespace_line not in gradle:
    raise SystemExit("Expected Fossify namespace declaration was not found.")
gradle = gradle.replace(namespace_line, 'namespace = "org.fossify.camera"', 1)
gradle_file.write_text(gradle, encoding="utf-8")

properties = properties_file.read_text(encoding="utf-8")
if not re.search(r"(?m)^APP_ID=", properties):
    raise SystemExit("APP_ID property was not found.")
properties = re.sub(r"(?m)^APP_ID=.*$", "APP_ID=org.fossify.camera", properties)
properties_file.write_text(properties, encoding="utf-8")

strings = strings_file.read_text(encoding="utf-8")
strings, count = re.subn(
    r'(<string\s+name="app_launcher_name">).*?(</string>)',
    r'\1leicam\2',
    strings,
    count=1,
    flags=re.DOTALL,
)
if count != 1:
    raise SystemExit("Fossify launcher label was not found.")
strings_file.write_text(strings, encoding="utf-8")

# LEICAM prioritizes still-photo detail. Keep the latency option available in
# Settings, but make high-quality capture the default for fresh installations.
config = config_file.read_text(encoding="utf-8")
config, quality_count = re.subn(
    r'get\(\) = prefs\.getInt\(PHOTO_QUALITY, 80\)',
    'get() = prefs.getInt(PHOTO_QUALITY, 95)',
    config,
    count=1,
)
config, mode_count = re.subn(
    r'CaptureMode\.MINIMIZE_LATENCY\.ordinal',
    'CaptureMode.MAXIMIZE_QUALITY.ordinal',
    config,
    count=1,
)
if quality_count != 1 or mode_count != 1:
    raise SystemExit("Could not safely update LEICAM photo capture defaults.")
config_file.write_text(config, encoding="utf-8")

print("Prepared Fossify Camera as leicam (com.leicam.camera).")
print("LEICAM defaults: maximize photo quality, JPEG quality 95.")

# --- LEICAM capture filters -------------------------------------------------
main_activity = root / "app" / "src" / "main" / "kotlin" / "org" / "fossify" / "camera" / "activities" / "MainActivity.kt"
preview_file = root / "app" / "src" / "main" / "kotlin" / "org" / "fossify" / "camera" / "implementations" / "CameraXPreview.kt"
layout_file = root / "app" / "src" / "main" / "res" / "layout" / "activity_main.xml"
filter_file = root / "app" / "src" / "main" / "kotlin" / "org" / "fossify" / "camera" / "helpers" / "LeicamFilterProcessor.kt"

for required in (main_activity, preview_file, layout_file):
    if not required.is_file():
        raise SystemExit(f"Missing file required for LEICAM filters: {required}")

filter_source = r'''package org.fossify.camera.helpers

import android.content.ContentValues
import android.content.ContentResolver
import android.graphics.Bitmap
import android.graphics.Canvas
import android.graphics.ColorMatrix
import android.graphics.ColorMatrixColorFilter
import android.graphics.Paint
import android.net.Uri
import android.os.Environment
import android.provider.MediaStore
import android.graphics.ImageDecoder

/**
 * Applies a lightweight color grade to a separate JPEG copy.
 * The original camera file is never modified.
 */
object LeicamFilterProcessor {
    fun createFilteredCopy(resolver: ContentResolver, source: Uri, preset: String): Uri? {
        if (preset == "original") return null

        var decoded: Bitmap? = null
        var graded: Bitmap? = null
        var destination: Uri? = null
        return try {
            val imageSource = ImageDecoder.createSource(resolver, source)
            decoded = ImageDecoder.decodeBitmap(imageSource) { decoder, info, _ ->
                // 50 MP originals stay untouched. Process a memory-safe 12.5 MP copy.
                if (info.size.width.toLong() * info.size.height.toLong() > 24_000_000L) {
                    decoder.setTargetSampleSize(2)
                }
                decoder.allocator = ImageDecoder.ALLOCATOR_SOFTWARE
                decoder.isMutableRequired = false
            }

            val matrix = colorMatrixFor(preset) ?: return null
            graded = Bitmap.createBitmap(decoded.width, decoded.height, Bitmap.Config.ARGB_8888)
            val paint = Paint(Paint.ANTI_ALIAS_FLAG or Paint.FILTER_BITMAP_FLAG).apply {
                colorFilter = ColorMatrixColorFilter(matrix)
            }
            Canvas(graded!!).drawBitmap(decoded!!, 0f, 0f, paint)

            val values = ContentValues().apply {
                put(MediaStore.Images.Media.DISPLAY_NAME, "leicam_" + preset + "_" + System.currentTimeMillis() + ".jpg")
                put(MediaStore.Images.Media.MIME_TYPE, "image/jpeg")
                put(MediaStore.Images.Media.RELATIVE_PATH, Environment.DIRECTORY_PICTURES + "/LEICAM")
                put(MediaStore.Images.Media.IS_PENDING, 1)
            }
            destination = resolver.insert(MediaStore.Images.Media.EXTERNAL_CONTENT_URI, values)
                ?: return null

            resolver.openOutputStream(destination!!, "w")?.use { output ->
                if (!graded!!.compress(Bitmap.CompressFormat.JPEG, 96, output)) {
                    throw IllegalStateException("Could not encode filtered image")
                }
            } ?: throw IllegalStateException("Could not open filtered image output")

            val completed = ContentValues().apply {
                put(MediaStore.Images.Media.IS_PENDING, 0)
            }
            resolver.update(destination!!, completed, null, null)
            destination
        } catch (_: Exception) {
            destination?.let { runCatching { resolver.delete(it, null, null) } }
            null
        } finally {
            decoded?.recycle()
            graded?.recycle()
        }
    }

    private fun colorMatrixFor(preset: String): ColorMatrix? {
        return when (preset) {
            "natural" -> ColorMatrix().apply { setSaturation(1.08f) }
            "vivid" -> ColorMatrix().apply { setSaturation(1.30f) }
            "warm" -> ColorMatrix(floatArrayOf(
                1.04f, 0f, 0f, 0f, 9f,
                0f, 1.00f, 0f, 0f, 2f,
                0f, 0f, 0.93f, 0f, -7f,
                0f, 0f, 0f, 1f, 0f
            ))
            "cool" -> ColorMatrix(floatArrayOf(
                0.94f, 0f, 0f, 0f, -5f,
                0f, 1.00f, 0f, 0f, 1f,
                0f, 0f, 1.06f, 0f, 8f,
                0f, 0f, 0f, 1f, 0f
            ))
            "classic" -> ColorMatrix(floatArrayOf(
                0.393f, 0.769f, 0.189f, 0f, 0f,
                0.349f, 0.686f, 0.168f, 0f, 0f,
                0.272f, 0.534f, 0.131f, 0f, 0f,
                0f, 0f, 0f, 1f, 0f
            ))
            "bw" -> ColorMatrix().apply { setSaturation(0f) }
            else -> null
        }
    }
}
'''
filter_file.write_text(filter_source, encoding="utf-8")

layout = layout_file.read_text(encoding="utf-8")
filter_layout = '''    <HorizontalScrollView
        android:id="@+id/filter_strip"
        android:layout_width="match_parent"
        android:layout_height="48dp"
        android:layout_marginBottom="8dp"
        android:clipToPadding="false"
        android:fillViewport="false"
        android:overScrollMode="never"
        android:scrollbars="none"
        android:visibility="gone"
        app:layout_constraintBottom_toTopOf="@id/camera_mode_holder"
        app:layout_constraintEnd_toEndOf="parent"
        app:layout_constraintStart_toStartOf="parent">

        <LinearLayout
            android:id="@+id/filter_options"
            android:layout_width="wrap_content"
            android:layout_height="match_parent"
            android:gravity="center_vertical"
            android:orientation="horizontal"
            android:paddingStart="12dp"
            android:paddingEnd="12dp" />
    </HorizontalScrollView>

'''
if 'android:id="@+id/filter_strip"' not in layout:
    anchor = '    <RelativeLayout\n        android:id="@+id/camera_mode_holder"'
    if anchor not in layout:
        raise SystemExit("Could not find camera mode holder in activity_main.xml")
    layout = layout.replace(anchor, filter_layout + anchor, 1)
layout_file.write_text(layout, encoding="utf-8")

activity = main_activity.read_text(encoding="utf-8")
if "private fun setupLeicamFilters()" not in activity:
    import_anchor = "import android.graphics.Bitmap\n"
    if import_anchor not in activity:
        raise SystemExit("MainActivity Bitmap import anchor not found")
    activity = activity.replace(import_anchor, import_anchor + "import android.graphics.drawable.GradientDrawable\nimport android.widget.TextView\n", 1)

    setup_anchor = "        setTimerModeIcon(config.timerMode)\n"
    if setup_anchor not in activity:
        raise SystemExit("MainActivity initButtons anchor not found")
    activity = activity.replace(setup_anchor, setup_anchor + "        setupLeicamFilters()\n", 1)

    photo_anchor = "        setupPreviewImage(true)\n        selectPhotoTab()\n"
    if photo_anchor not in activity:
        raise SystemExit("MainActivity photo mode anchor not found")
    activity = activity.replace(photo_anchor, photo_anchor + "        binding.filterStrip.beVisible()\n", 1)
    video_anchor = "        setupPreviewImage(false)\n        selectVideoTab()\n"
    if video_anchor not in activity:
        raise SystemExit("MainActivity video mode anchor not found")
    activity = activity.replace(video_anchor, video_anchor + "        binding.filterStrip.beGone()\n", 1)

    method_anchor = "    private fun animateCameraToggle() {"
    method = r'''    private fun setupLeicamFilters() {
        val presets = listOf(
            "original" to "Original",
            "natural" to "Natural",
            "vivid" to "Vivid",
            "warm" to "Warm",
            "cool" to "Cool",
            "classic" to "Classic",
            "bw" to "B&W"
        )
        val preferences = getSharedPreferences("leicam_camera", MODE_PRIVATE)
        var selected = preferences.getString("filter", "original") ?: "original"
        binding.filterOptions.removeAllViews()

        fun refreshSelection() {
            for (index in 0 until binding.filterOptions.childCount) {
                val chip = binding.filterOptions.getChildAt(index) as TextView
                val active = chip.tag == selected
                chip.setTextColor(if (active) 0xFF111111.toInt() else 0xFFF5F5F5.toInt())
                chip.background = GradientDrawable().apply {
                    shape = GradientDrawable.RECTANGLE
                    cornerRadius = 48f
                    setColor(if (active) 0xFFF5F5F5.toInt() else 0x66000000)
                    setStroke(1, if (active) 0xFFF5F5F5.toInt() else 0x66FFFFFF)
                }
            }
        }

        presets.forEach { (key, label) ->
            val chip = TextView(this).apply {
                text = label
                tag = key
                textSize = 12f
                includeFontPadding = false
                gravity = android.view.Gravity.CENTER
                setPadding(16.dp, 9.dp, 16.dp, 9.dp)
                layoutParams = LinearLayout.LayoutParams(
                    LinearLayout.LayoutParams.WRAP_CONTENT,
                    LinearLayout.LayoutParams.WRAP_CONTENT
                ).apply {
                    marginEnd = 8.dp
                }
                setOnClickListener {
                    selected = key
                    preferences.edit().putString("filter", key).apply()
                    refreshSelection()
                }
            }
            binding.filterOptions.addView(chip)
        }
        refreshSelection()
        binding.filterStrip.beVisibleIf(isInPhotoMode())
    }

    private val Int.dp: Int
        get() = (this * resources.displayMetrics.density).toInt()

'''
    if method_anchor not in activity:
        raise SystemExit("MainActivity method insertion anchor not found")
    activity = activity.replace(method_anchor, method + method_anchor, 1)
    main_activity.write_text(activity, encoding="utf-8")

preview = preview_file.read_text(encoding="utf-8")
if "LeicamFilterProcessor.createFilteredCopy" not in preview:
    import_anchor = "import org.fossify.camera.helpers.ImageUtil\n"
    if import_anchor not in preview:
        raise SystemExit("CameraXPreview helper import anchor not found")
    preview = preview.replace(import_anchor, import_anchor + "import org.fossify.camera.helpers.LeicamFilterProcessor\n", 1)

    old_callback = '''                                onImageSaved = { savedUri ->
                                    activity.runOnUiThread {
                                        listener.onPhotoCaptureEnd()
                                        listener.onMediaSaved(savedUri)
                                    }
                                },'''
    new_callback = '''                                onImageSaved = { savedUri ->
                                    activity.runOnUiThread { listener.onPhotoCaptureEnd() }
                                    val selectedFilter = activity.getSharedPreferences(
                                        "leicam_camera", Context.MODE_PRIVATE
                                    ).getString("filter", "original") ?: "original"
                                    ensureBackgroundThread {
                                        val filteredUri = LeicamFilterProcessor.createFilteredCopy(
                                            contentResolver, savedUri, selectedFilter
                                        )
                                        activity.runOnUiThread {
                                            listener.onMediaSaved(filteredUri ?: savedUri)
                                        }
                                    }
                                },'''
    if old_callback not in preview:
        raise SystemExit("CameraXPreview image save callback anchor not found")
    preview = preview.replace(old_callback, new_callback, 1)
    preview_file.write_text(preview, encoding="utf-8")

print("Installed LEICAM photo filter selector and post-capture JPEG filter pipeline.")
print("Original camera image is retained; selected grade is saved as a separate Pictures/LEICAM copy.")
