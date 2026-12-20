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
if 'com.microsoft.onnxruntime:onnxruntime-android' not in gradle:
    gradle = gradle.replace(
        "dependencies {",
        'dependencies {\n    implementation("com.microsoft.onnxruntime:onnxruntime-android:1.20.0")',
        1
    )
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

import android.content.Context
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
    fun createFilteredCopy(context: Context, resolver: ContentResolver, source: Uri, preset: String, aiEnabled: Boolean = true, denoiseStrength: Int = 60): Uri? {

        var decoded: Bitmap? = null
        var graded: Bitmap? = null
        var destination: Uri? = null
        var aiApplied = false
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

            val matrix = colorMatrixFor(preset)
            graded = Bitmap.createBitmap(decoded.width, decoded.height, Bitmap.Config.ARGB_8888)
            val paint = Paint(Paint.ANTI_ALIAS_FLAG or Paint.FILTER_BITMAP_FLAG).apply {
                if (matrix != null) colorFilter = ColorMatrixColorFilter(matrix)
            }
            Canvas(graded!!).drawBitmap(decoded!!, 0f, 0f, paint)
            denoiseChromaAndLiftShadows(graded!!)
            // Neural restoration runs after the selected color grade; the original capture stays untouched.
            if (aiEnabled) {
                val restored = LeicamOfflineAiProcessor.enhance(context, graded!!, denoiseStrength)
                if (restored != null) {
                    graded?.recycle()
                    graded = restored
                    aiApplied = true
                }
            }

            val values = ContentValues().apply {
                put(MediaStore.Images.Media.DISPLAY_NAME, "leicam_" + preset + "_" + System.currentTimeMillis() + if (aiApplied) "_AI.jpg" else ".jpg")
                put(MediaStore.Images.Media.MIME_TYPE, "image/jpeg")
                put(MediaStore.Images.Media.DESCRIPTION, "LEICAM filter=" + preset + "; AI=" + aiApplied + "; denoise=" + denoiseStrength + "%" + if (aiApplied) "; Real-ESRGAN ONNX" else if (aiEnabled) "; AI unavailable" else "; AI off")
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

    // Conservative edge-aware chroma smoothing; luminance detail is retained.
    // Also applies a gentle shadow toe lift to reduce crushed near-black tones.
    private fun denoiseChromaAndLiftShadows(bitmap: Bitmap) {
        val width = bitmap.width
        val height = bitmap.height
        if (width < 3 || height < 3) return
        val source = IntArray(width * height)
        val output = IntArray(width * height)
        bitmap.getPixels(source, 0, width, 0, 0, width, height)
        source.copyInto(output)
        fun y(c: Int): Int = (((c shr 16 and 255) * 77 + (c shr 8 and 255) * 150 + (c and 255) * 29) shr 8)
        for (row in 1 until height - 1) {
            for (col in 1 until width - 1) {
                val i = row * width + col
                val center = source[i]
                val cy = y(center)
                var r = 0; var g = 0; var b = 0; var count = 0
                for (dy in -1..1) for (dx in -1..1) {
                    val p = source[i + dy * width + dx]
                    if (kotlin.math.abs(y(p) - cy) <= 22) {
                        r += (p shr 16) and 255
                        g += (p shr 8) and 255
                        b += p and 255
                        count++
                    }
                }
                if (count > 1) {
                    val cr = (center shr 16) and 255
                    val cg = (center shr 8) and 255
                    val cb = center and 255
                    // Blend only 22% toward the local edge-matched average.
                    val nr = (cr * 78 + (r / count) * 22) / 100
                    val ng = (cg * 78 + (g / count) * 22) / 100
                    val nb = (cb * 78 + (b / count) * 22) / 100
                    output[i] = (center and -0x1000000) or (nr shl 16) or (ng shl 8) or nb
                }
            }
        }
        for (i in output.indices) {
            val c = output[i]
            val red = (c shr 16) and 255
            val green = (c shr 8) and 255
            val blue = c and 255
            val luminance = (red * 77 + green * 150 + blue * 29) shr 8
            if (luminance < 48) {
                val lift = ((48 - luminance) * 0.10f).toInt()
                output[i] = (c and -0x1000000) or
                    ((red + lift).coerceAtMost(255) shl 16) or
                    ((green + lift).coerceAtMost(255) shl 8) or
                    (blue + lift).coerceAtMost(255)
            }
        }
        bitmap.setPixels(output, 0, width, 0, 0, width, height)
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

ai_processor_path = root / "app" / "src" / "main" / "kotlin" / "org" / "fossify" / "camera" / "helpers" / "LeicamOfflineAiProcessor.kt"
ai_source_path = Path(__file__).resolve().parent.parent / "ai" / "LeicamOfflineAiProcessor.kt"
if not ai_source_path.is_file():
    raise SystemExit(f"Missing LEICAM offline AI source: {ai_source_path}")
ai_processor_path.write_text(ai_source_path.read_text(encoding="utf-8"), encoding="utf-8")

manifest_file = root / "app" / "src" / "main" / "AndroidManifest.xml"
manifest = manifest_file.read_text(encoding="utf-8")
if "android.permission.INTERNET" not in manifest:
    manifest = re.sub(
        r"(<manifest\b[^>]*>)",
        r'\1\n    <uses-permission android:name="android.permission.INTERNET" />',
        manifest,
        count=1
    )
    manifest_file.write_text(manifest, encoding="utf-8")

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
        app:layout_constraintBottom_toTopOf="@id/leicam_filter_toggle"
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

    <TextView
        android:id="@+id/leicam_filter_toggle"
        android:layout_width="38dp"
        android:layout_height="30dp"
        android:layout_marginBottom="5dp"
        android:background="@drawable/camera_button_background"
        android:gravity="center"
        android:text="L"
        android:textStyle="bold"
        android:textColor="@android:color/white"
        android:textSize="15sp"
        android:contentDescription="LEICAM filters"
        android:clickable="true"
        android:focusable="true"
        app:layout_constraintBottom_toTopOf="@id/camera_mode_holder"
        app:layout_constraintEnd_toEndOf="parent"
        app:layout_constraintStart_toStartOf="parent" />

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
    activity = activity.replace(photo_anchor, photo_anchor + "        binding.filterStrip.beGone()\n        binding.leicamFilterToggle.beVisibleIf(isInPhotoMode())\n", 1)
    video_anchor = "        setupPreviewImage(false)\n        selectVideoTab()\n"
    if video_anchor not in activity:
        raise SystemExit("MainActivity video mode anchor not found")
    activity = activity.replace(video_anchor, video_anchor + "        binding.filterStrip.beGone()\n        binding.leicamFilterToggle.beGone()\n", 1)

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
        val denoiseLabel = TextView(this).apply {
            text = "Denoise 60%"
            textSize = 11f
            setTextColor(0xFFF5F5F5.toInt())
            gravity = android.view.Gravity.CENTER_VERTICAL
            setPadding(8.dp, 0, 4.dp, 0)
        }
        val denoiseSlider = android.widget.SeekBar(this).apply {
            max = 100
            progress = preferences.getInt("denoise_strength", 60).coerceIn(0, 100)
            layoutParams = LinearLayout.LayoutParams(150.dp, 36.dp).apply { marginEnd = 12.dp }
            setOnSeekBarChangeListener(object : android.widget.SeekBar.OnSeekBarChangeListener {
                override fun onProgressChanged(seekBar: android.widget.SeekBar?, progress: Int, fromUser: Boolean) {
                    denoiseLabel.text = "Denoise $progress%"
                    if (fromUser) preferences.edit().putInt("denoise_strength", progress).apply()
                }
                override fun onStartTrackingTouch(seekBar: android.widget.SeekBar?) {}
                override fun onStopTrackingTouch(seekBar: android.widget.SeekBar?) {}
            })
        }
        denoiseLabel.text = "Denoise ${denoiseSlider.progress}%"
        binding.filterOptions.addView(denoiseLabel)
        binding.filterOptions.addView(denoiseSlider)
        refreshSelection()
        binding.filterStrip.beGone()
        binding.leicamFilterToggle.beVisibleIf(isInPhotoMode())
        binding.leicamFilterToggle.isClickable = true
        binding.leicamFilterToggle.isFocusable = true
        binding.leicamFilterToggle.elevation = 24.dp.toFloat()
        binding.filterStrip.elevation = 23.dp.toFloat()
        binding.leicamFilterToggle.setOnClickListener {
            val shouldShow = binding.filterStrip.visibility != android.view.View.VISIBLE
            binding.filterStrip.visibility = if (shouldShow && isInPhotoMode()) {
                android.view.View.VISIBLE
            } else {
                android.view.View.GONE
            }
            if (shouldShow) binding.filterStrip.bringToFront()
            binding.leicamFilterToggle.bringToFront()
        }
        binding.leicamFilterToggle.post {
            binding.leicamFilterToggle.bringToFront()
            binding.leicamFilterToggle.isEnabled = true
        }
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
                                    val preferences = activity.getSharedPreferences(
                                        "leicam_camera", Context.MODE_PRIVATE
                                    )
                                    val selectedFilter = preferences.getString("filter", "original") ?: "original"
                                    val aiEnabled = preferences.getBoolean("ai_enhance", true)
                                    val denoiseStrength = preferences.getInt("denoise_strength", 60)
                                    ensureBackgroundThread {
                                        val filteredUri = LeicamFilterProcessor.createFilteredCopy(
                                            activity.applicationContext, contentResolver, savedUri, selectedFilter, aiEnabled, denoiseStrength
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


# --- LEICAM live preview, 4:3 default, and stabilization controls ----------
my_preview = root / "app" / "src" / "main" / "kotlin" / "org" / "fossify" / "camera" / "interfaces" / "MyPreview.kt"
settings_activity = root / "app" / "src" / "main" / "kotlin" / "org" / "fossify" / "camera" / "activities" / "SettingsActivity.kt"
strings_file = root / "app" / "src" / "main" / "res" / "values" / "strings.xml"
media_size_store = root / "app" / "src" / "main" / "kotlin" / "org" / "fossify" / "camera" / "helpers" / "MediaSizeStore.kt"
image_quality_manager = root / "app" / "src" / "main" / "kotlin" / "org" / "fossify" / "camera" / "helpers" / "ImageQualityManager.kt"

# Expose the selected preset to the actual CameraX preview implementation.
iface = my_preview.read_text(encoding="utf-8")
if "fun setPreviewFilter" not in iface:
    iface = iface.replace("    fun isInPhotoMode(): Boolean\n", "    fun isInPhotoMode(): Boolean\n\n    fun setPreviewFilter(preset: String)\n", 1)
    my_preview.write_text(iface, encoding="utf-8")

activity = main_activity.read_text(encoding="utf-8")
activity = activity.replace(
    '                    preferences.edit().putString("filter", key).apply()\n                    refreshSelection()',
    '                    preferences.edit().putString("filter", key).apply()\n                    mPreview?.setPreviewFilter(key)\n                    refreshSelection()'
)
if "mPreview?.setPreviewFilter(key)" not in activity:
    raise SystemExit("Could not connect filter chips to the camera preview.")
main_activity.write_text(activity, encoding="utf-8")

preview = preview_file.read_text(encoding="utf-8")
if "override fun setPreviewFilter" not in preview:
    preview = preview.replace(
        "import android.graphics.ImageDecoder\n",
        "import android.graphics.ImageDecoder\n",
        1
    ) if "import android.graphics.ImageDecoder\n" in preview else preview
    # Add required graphics and Camera2 interop imports.
    import_anchor = "import android.content.Context\n"
    extra_imports = (
        "import android.graphics.ColorMatrix\n"
        "import android.graphics.ColorMatrixColorFilter\n"
        "import android.graphics.Paint\n"
        "import android.hardware.camera2.CameraCharacteristics\n"
        "import android.hardware.camera2.CameraMetadata\n"
        "import android.hardware.camera2.CaptureRequest\n"
        "import android.hardware.camera2.CameraManager\n"
        "import android.view.View\n"
        "import androidx.camera.camera2.interop.Camera2Interop\n"
        "import androidx.camera.camera2.interop.Camera2CameraInfo\n"
        "import androidx.camera.view.PreviewView.ImplementationMode\n"
    )
    if "import android.graphics.ColorMatrix\n" not in preview:
        preview = preview.replace(import_anchor, import_anchor + extra_imports, 1)

    # Ensure the preview uses TextureView so a hardware color-matrix layer can grade the live feed.
    preview = preview.replace(
        "    init {\n        bindToLifeCycle()\n    }",
        "    init {\n        previewView.implementationMode = ImplementationMode.COMPATIBLE\n"
        "        bindToLifeCycle()\n    }",
        1
    )

    # Apply live color matrix to the PreviewView hardware layer. Reset fully for Original.
    method = r'''
    override fun setPreviewFilter(preset: String) {
        val matrix = when (preset) {
            "natural" -> ColorMatrix().apply { setSaturation(1.08f) }
            "vivid" -> ColorMatrix().apply { setSaturation(1.30f) }
            "warm" -> ColorMatrix(floatArrayOf(
                1.04f, 0f, 0f, 0f, 9f, 0f, 1f, 0f, 0f, 2f,
                0f, 0f, 0.93f, 0f, -7f, 0f, 0f, 0f, 1f, 0f
            ))
            "cool" -> ColorMatrix(floatArrayOf(
                0.94f, 0f, 0f, 0f, -5f, 0f, 1f, 0f, 0f, 1f,
                0f, 0f, 1.06f, 0f, 8f, 0f, 0f, 0f, 1f, 0f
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
        if (matrix == null) {
            previewView.setLayerType(View.LAYER_TYPE_NONE, null)
        } else {
            val layerPaint = Paint(Paint.FILTER_BITMAP_FLAG).apply {
                colorFilter = ColorMatrixColorFilter(matrix)
            }
            previewView.setLayerType(View.LAYER_TYPE_HARDWARE, layerPaint)
        }
        previewView.invalidate()
    }

'''
    anchor = "    private fun bindToLifeCycle() {"
    if anchor not in preview:
        raise SystemExit("CameraXPreview lifecycle anchor not found for live filters.")
    preview = preview.replace(anchor, method + anchor, 1)

    # Reapply persisted preset after the camera session is rebound.
    anchor = "        setupZoomAndFocus()\n        setFlashlightState(config.flashlightState)"
    preview = preview.replace(
        anchor,
        "        setupZoomAndFocus()\n"
        "        setPreviewFilter(activity.getSharedPreferences(\"leicam_camera\", Context.MODE_PRIVATE)\n"
        "            .getString(\"filter\", \"original\") ?: \"original\")\n"
        "        setFlashlightState(config.flashlightState)",
        1
    )
preview_file.write_text(preview, encoding="utf-8")

# Make fresh installations start at the 4:3 photo resolution for each lens.
config = config_file.read_text(encoding="utf-8")
if "var backPhotoAspectRatioInitialized" not in config:
    config = config.replace(
        "    var backVideoResIndex: Int\n",
        "    var backPhotoAspectRatioInitialized: Boolean\n"
        "        get() = prefs.getBoolean(\"back_photo_ratio_initialized\", false)\n"
        "        set(value) = prefs.edit().putBoolean(\"back_photo_ratio_initialized\", value).apply()\n\n"
        "    var frontPhotoAspectRatioInitialized: Boolean\n"
        "        get() = prefs.getBoolean(\"front_photo_ratio_initialized\", false)\n"
        "        set(value) = prefs.edit().putBoolean(\"front_photo_ratio_initialized\", value).apply()\n\n"
        "    var backVideoResIndex: Int\n",
        1
    )
    config_file.write_text(config, encoding="utf-8")

iqm = image_quality_manager.read_text(encoding="utf-8")
old = '''        var index = mediaSizeStore.getCurrentSizeIndex(
            isPhotoCapture = true, isFrontCamera = isFrontCamera
        )
        index = index.coerceAtMost(resolutions.lastIndex).coerceAtLeast(0)
        return resolutions[index]'''
new = '''        var index = mediaSizeStore.getCurrentSizeIndex(
            isPhotoCapture = true, isFrontCamera = isFrontCamera
        )
        val initialized = if (isFrontCamera) {
            activity.config.frontPhotoAspectRatioInitialized
        } else {
            activity.config.backPhotoAspectRatioInitialized
        }
        if (!initialized) {
            val fourByThreeIndex = resolutions.indexOfFirst {
                kotlin.math.abs(it.width.toFloat() / it.height.toFloat() - 4f / 3f) < 0.015f
            }
            if (fourByThreeIndex >= 0) {
                index = fourByThreeIndex
                mediaSizeStore.storeSize(true, isFrontCamera, index)
            }
            if (isFrontCamera) {
                activity.config.frontPhotoAspectRatioInitialized = true
            } else {
                activity.config.backPhotoAspectRatioInitialized = true
            }
        }
        index = index.coerceAtMost(resolutions.lastIndex).coerceAtLeast(0)
        return resolutions[index]'''
if old not in iqm:
    raise SystemExit("ImageQualityManager resolution selection anchor not found.")
iqm = iqm.replace(old, new, 1)
image_quality_manager.write_text(iqm, encoding="utf-8")

# Persist user stabilization preferences and expose switches in Settings.
config = config_file.read_text(encoding="utf-8")
if "var enableOis" not in config:
    config = config.replace(
        "    var maxBrightness: Boolean\n",
        "    var enableOis: Boolean\n"
        "        get() = prefs.getBoolean(\"enable_ois\", true)\n"
        "        set(value) = prefs.edit().putBoolean(\"enable_ois\", value).apply()\n\n"
        "    var enableEis: Boolean\n"
        "        get() = prefs.getBoolean(\"enable_eis\", true)\n"
        "        set(value) = prefs.edit().putBoolean(\"enable_eis\", value).apply()\n\n"
        "    var maxBrightness: Boolean\n",
        1
    )
    config_file.write_text(config, encoding="utf-8")

settings_xml = root / "app" / "src" / "main" / "res" / "layout" / "activity_settings.xml"
sx = settings_xml.read_text(encoding="utf-8")
if "settings_ois_holder" not in sx:
    anchor = '''                <RelativeLayout
                    android:id="@+id/settings_max_brightness_holder"'''
    block = '''                <RelativeLayout
                    android:id="@+id/settings_ois_holder"
                    style="@style/SettingsHolderCheckboxStyle"
                    android:layout_width="match_parent"
                    android:layout_height="wrap_content">
                    <org.fossify.commons.views.MyMaterialSwitch
                        android:id="@+id/settings_ois"
                        style="@style/SettingsSwitchStyle"
                        android:layout_width="match_parent"
                        android:layout_height="wrap_content"
                        android:text="@string/leicam_ois" />
                </RelativeLayout>

                <RelativeLayout
                    android:id="@+id/settings_eis_holder"
                    style="@style/SettingsHolderCheckboxStyle"
                    android:layout_width="match_parent"
                    android:layout_height="wrap_content">
                    <org.fossify.commons.views.MyMaterialSwitch
                        android:id="@+id/settings_eis"
                        style="@style/SettingsSwitchStyle"
                        android:layout_width="match_parent"
                        android:layout_height="wrap_content"
                        android:text="@string/leicam_eis" />
                </RelativeLayout>

'''
    if anchor not in sx:
        raise SystemExit("Settings XML stabilization insertion anchor not found.")
    sx = sx.replace(anchor, block + anchor, 1)
    settings_xml.write_text(sx, encoding="utf-8")

strings = strings_file.read_text(encoding="utf-8")
if "name=\"leicam_ois\"" not in strings:
    strings = strings.replace(
        "</resources>",
        '    <string name="leicam_ois">Optical image stabilization (OIS)</string>\n'
        '    <string name="leicam_eis">Electronic image stabilization (EIS)</string>\n'
        "</resources>",
        1
    )
    strings_file.write_text(strings, encoding="utf-8")

settings = settings_activity.read_text(encoding="utf-8")
if "private fun setupLeicamStabilization()" not in settings:
    settings = settings.replace(
        "        setupCaptureMode()\n",
        "        setupCaptureMode()\n        setupLeicamStabilization()\n",
        1
    )
    method = r'''
    private fun setupLeicamStabilization() = binding.apply {
        settingsOis.isChecked = config.enableOis
        settingsOisHolder.setOnClickListener {
            settingsOis.toggle()
            config.enableOis = settingsOis.isChecked
        }
        settingsEis.isChecked = config.enableEis
        settingsEisHolder.setOnClickListener {
            settingsEis.toggle()
            config.enableEis = settingsEis.isChecked
        }
    }

'''
    anchor = "    private fun setupCaptureMode() {"
    if anchor not in settings:
        raise SystemExit("SettingsActivity stabilization method anchor not found.")
    settings = settings.replace(anchor, method + anchor, 1)
    settings_activity.write_text(settings, encoding="utf-8")

# Only request stabilization modes when the active physical camera advertises them.
preview = preview_file.read_text(encoding="utf-8")
if "private fun supportsCamera2Mode" not in preview:
    helper = r'''
    private fun supportsCamera2Mode(characteristic: CameraCharacteristics.Key<IntArray>, mode: Int): Boolean {
        return try {
            val manager = activity.getSystemService(Context.CAMERA_SERVICE) as CameraManager
            val targetFacing = if (isFrontCameraInUse()) {
                CameraCharacteristics.LENS_FACING_FRONT
            } else {
                CameraCharacteristics.LENS_FACING_BACK
            }
            manager.cameraIdList.any { id ->
                val chars = manager.getCameraCharacteristics(id)
                chars.get(CameraCharacteristics.LENS_FACING) == targetFacing &&
                    (chars.get(characteristic)?.contains(mode) == true)
            }
        } catch (_: Exception) {
            false
        }
    }

'''
    anchor = "    private fun buildPreview(resolution: Size, rotation: Int): Preview {"
    if anchor not in preview:
        raise SystemExit("CameraXPreview preview builder anchor not found.")
    preview = preview.replace(anchor, helper + anchor, 1)

    preview = preview.replace(
        '''    private fun buildPreview(resolution: Size, rotation: Int): Preview {
        return Preview.Builder()
            .setTargetRotation(rotation)
            .setResolutionSelector(getResolutionSelector(resolution))
            .build().apply {''',
        '''    private fun buildPreview(resolution: Size, rotation: Int): Preview {
        val builder = Preview.Builder()
            .setTargetRotation(rotation)
            .setResolutionSelector(getResolutionSelector(resolution))
        if (config.enableEis && supportsCamera2Mode(
                CameraCharacteristics.CONTROL_AVAILABLE_VIDEO_STABILIZATION_MODES,
                CameraMetadata.CONTROL_VIDEO_STABILIZATION_MODE_ON
            )) {
            Camera2Interop.Extender(builder).setCaptureRequestOption(
                CaptureRequest.CONTROL_VIDEO_STABILIZATION_MODE,
                CameraMetadata.CONTROL_VIDEO_STABILIZATION_MODE_ON
            )
        }
        return builder.build().apply {''',
        1
    )

    preview = preview.replace(
        '''    private fun buildImageCapture(resolution: Size, rotation: Int): ImageCapture {
        return Builder()
            .setCaptureMode(getCaptureMode())
            .setFlashMode(flashMode)
            .setJpegQuality(config.photoQuality)
            .setTargetRotation(rotation)
            .setResolutionSelector(getResolutionSelector(resolution))
            .build()
    }''',
        '''    private fun buildImageCapture(resolution: Size, rotation: Int): ImageCapture {
        val builder = Builder()
            .setCaptureMode(getCaptureMode())
            .setFlashMode(flashMode)
            .setJpegQuality(config.photoQuality)
            .setTargetRotation(rotation)
            .setResolutionSelector(getResolutionSelector(resolution))
        if (config.enableOis && supportsCamera2Mode(
                CameraCharacteristics.LENS_INFO_AVAILABLE_OPTICAL_STABILIZATION,
                CameraMetadata.LENS_OPTICAL_STABILIZATION_MODE_ON
            )) {
            Camera2Interop.Extender(builder).setCaptureRequestOption(
                CaptureRequest.LENS_OPTICAL_STABILIZATION_MODE,
                CameraMetadata.LENS_OPTICAL_STABILIZATION_MODE_ON
            )
        }
        return builder.build()
    }''',
        1
    )
    preview_file.write_text(preview, encoding="utf-8")

print("LEICAM enhancements: live viewfinder color grading, first-run 4:3 photo default, OIS/EIS settings with Camera2 capability checks.")


# --- LEICAM tactile zoom presets with eased transitions -------------------
my_preview_zoom = root / "app/src/main/kotlin/org/fossify/camera/interfaces/MyPreview.kt"
zoom_iface = my_preview_zoom.read_text(encoding="utf-8")
if "fun setLeicamZoom" not in zoom_iface:
    zoom_iface = zoom_iface.replace(
        "    fun isInPhotoMode(): Boolean\n",
        "    fun isInPhotoMode(): Boolean\n\n    fun setLeicamZoom(ratio: Float)\n",
        1
    )
    my_preview_zoom.write_text(zoom_iface, encoding="utf-8")

preview = preview_file.read_text(encoding="utf-8")
if "private var leicamZoomAnimator" not in preview:
    preview = preview.replace(
        "import android.annotation.SuppressLint\n",
        "import android.annotation.SuppressLint\n"
        "import android.animation.ValueAnimator\n"
        "import android.view.animation.DecelerateInterpolator\n",
        1
    )
    preview = preview.replace(
        "    private var simpleLocationManager: SimpleLocationManager? = null\n",
        "    private var simpleLocationManager: SimpleLocationManager? = null\n"
        "    private var leicamZoomAnimator: ValueAnimator? = null\n",
        1
    )
    anchor = "    override fun isInPhotoMode(): Boolean {"
    method = r'''
    override fun setLeicamZoom(ratio: Float) {
        val activeCamera = camera ?: return
        val zoomState = activeCamera.cameraInfo.zoomState.value ?: return
        val target = ratio.coerceIn(zoomState.minZoomRatio, zoomState.maxZoomRatio)
        val start = zoomState.zoomRatio
        leicamZoomAnimator?.cancel()
        if (abs(target - start) < 0.015f) {
            activeCamera.cameraControl.setZoomRatio(target)
            return
        }
        leicamZoomAnimator = ValueAnimator.ofFloat(start, target).apply {
            duration = 360L
            interpolator = DecelerateInterpolator(1.6f)
            addUpdateListener { animator ->
                val value = animator.animatedValue as Float
                camera?.cameraControl?.setZoomRatio(value)
            }
            start()
        }
    }

'''
    if anchor not in preview:
        raise SystemExit("CameraXPreview isInPhotoMode anchor missing for zoom.")
    preview = preview.replace(anchor, method + anchor, 1)

    # Reset zoom to the 1x default for each newly bound camera/lens.
    preview = preview.replace(
        "        setupZoomAndFocus()\n",
        "        setupZoomAndFocus()\n        setLeicamZoom(1f)\n",
        1
    )
    preview_file.write_text(preview, encoding="utf-8")

layout = layout_file.read_text(encoding="utf-8")
if 'android:id="@+id/leicam_zoom_controls"' not in layout:
    zoom_layout = '''    <LinearLayout
        android:id="@+id/leicam_zoom_controls"
        android:layout_width="wrap_content"
        android:layout_height="40dp"
        android:layout_marginBottom="6dp"
        android:gravity="center"
        android:orientation="horizontal"
        app:layout_constraintBottom_toTopOf="@id/shutter"
        app:layout_constraintEnd_toEndOf="parent"
        app:layout_constraintStart_toStartOf="parent">

        <TextView
            android:id="@+id/leicam_zoom_1x"
            android:layout_width="48dp"
            android:layout_height="36dp"
            android:background="@drawable/camera_button_background"
            android:gravity="center"
            android:text="1x"
            android:textColor="@android:color/white"
            android:textSize="13sp"
            android:clickable="true"
            android:focusable="true" />

        <TextView
            android:id="@+id/leicam_zoom_2x"
            android:layout_width="48dp"
            android:layout_height="36dp"
            android:layout_marginStart="8dp"
            android:background="@drawable/camera_button_background"
            android:gravity="center"
            android:text="2x"
            android:textColor="@android:color/white"
            android:textSize="13sp"
            android:clickable="true"
            android:focusable="true" />

        <TextView
            android:id="@+id/leicam_zoom_5x"
            android:layout_width="48dp"
            android:layout_height="36dp"
            android:layout_marginStart="8dp"
            android:background="@drawable/camera_button_background"
            android:gravity="center"
            android:text="5x"
            android:textColor="@android:color/white"
            android:textSize="13sp"
            android:clickable="true"
            android:focusable="true" />
    </LinearLayout>

'''
    if 'android:id="@+id/filter_strip"' not in layout:
        raise SystemExit("Filter strip missing; cannot position zoom presets.")
    layout = layout.replace('    <HorizontalScrollView\n        android:id="@+id/filter_strip"', zoom_layout + '    <HorizontalScrollView\n        android:id="@+id/filter_strip"', 1)
    # Keep the zoom row directly above the shutter; move mode tabs up to make room.
    layout = re.sub(
        r'(<RelativeLayout\s+android:id="@\+id/camera_mode_holder"[\s\S]*?app:layout_constraintBottom_toTopOf="@id/)shutter(")',
        r'\1leicam_zoom_controls\2',
        layout,
        count=1,
    )
    if 'app:layout_constraintBottom_toTopOf="@id/leicam_zoom_controls"' not in layout:
        raise SystemExit("Could not anchor camera mode controls above LEICAM zoom row.")
    layout_file.write_text(layout, encoding="utf-8")

activity = main_activity.read_text(encoding="utf-8")
if "private fun setupLeicamZoomControls()" not in activity:
    activity = activity.replace(
        "        setupLeicamFilters()\n",
        "        setupLeicamFilters()\n        setupLeicamZoomControls()\n",
        1
    )
    method = r'''
    private fun setupLeicamZoomControls() = binding.apply {
        fun selectZoom(ratio: Float) {
            mPreview?.setLeicamZoom(ratio)
            val selectedColor = 0xFFF5F5F5.toInt()
            val normalColor = 0x66000000
            val selectedText = 0xFF111111.toInt()
            val normalText = 0xFFFFFFFF.toInt()
            listOf(
                leicamZoom1x to 1f,
                leicamZoom2x to 2f,
                leicamZoom5x to 5f
            ).forEach { (view, value) ->
                val active = value == ratio
                view.background = GradientDrawable().apply {
                    shape = GradientDrawable.RECTANGLE
                    cornerRadius = 40f
                    setColor(if (active) selectedColor else normalColor)
                    setStroke(1, if (active) selectedColor else 0x66FFFFFF)
                }
                view.setTextColor(if (active) selectedText else normalText)
            }
        }
        leicamZoom1x.setOnClickListener { selectZoom(1f) }
        leicamZoom2x.setOnClickListener { selectZoom(2f) }
        leicamZoom5x.setOnClickListener { selectZoom(5f) }
        selectZoom(1f)
    }

'''
    anchor = "    private fun animateCameraToggle() {"
    if anchor not in activity:
        raise SystemExit("MainActivity animateCameraToggle anchor missing for zoom controls.")
    activity = activity.replace(anchor, method + anchor, 1)
    main_activity.write_text(activity, encoding="utf-8")

print("LEICAM zoom presets: 1x default, 2x, 5x with eased 360ms CameraX zoom transitions.")




# --- LEICAM fixed photo aspect ratio preference and lower-right filter icon ---
# Persist the chosen still-photo aspect ratio and filter the Camera2 size list.
config = config_file.read_text(encoding="utf-8")
if "var leicamPhotoAspectRatio" not in config:
    anchor = "    var enableOis: Boolean\n"
    block = (
        "    var leicamPhotoAspectRatio: String\n"
        "        get() = \"4:3\"\n"
        "        set(@Suppress(\"UNUSED_PARAMETER\") value) { prefs.edit().putString(\"leicam_photo_aspect_ratio\", \"4:3\").apply() }\n\n"
    )
    if anchor not in config:
        raise SystemExit("Config OIS insertion anchor not found for photo aspect ratio.")
    config = config.replace(anchor, block + anchor, 1)
    config_file.write_text(config, encoding="utf-8")

settings_xml = root / "app" / "src" / "main" / "res" / "layout" / "activity_settings.xml"
sx = settings_xml.read_text(encoding="utf-8")
if "settings_leicam_photo_aspect_ratio_holder" not in sx:
    anchor = '''                <RelativeLayout
                    android:id="@+id/settings_ois_holder"'''
    block = '''                <RelativeLayout
                    android:id="@+id/settings_leicam_photo_aspect_ratio_holder"
                    style="@style/SettingsHolderTextViewStyle"
                    android:layout_width="match_parent"
                    android:layout_height="wrap_content">
                    <org.fossify.commons.views.MyTextView
                        android:id="@+id/settings_leicam_photo_aspect_ratio_label"
                        style="@style/SettingsTextLabelStyle"
                        android:layout_width="wrap_content"
                        android:layout_height="wrap_content"
                        android:text="@string/leicam_photo_aspect_ratio" />
                    <org.fossify.commons.views.MyTextView
                        android:id="@+id/settings_leicam_photo_aspect_ratio"
                        style="@style/SettingsTextValueStyle"
                        android:layout_width="wrap_content"
                        android:layout_height="wrap_content"
                        android:layout_below="@id/settings_leicam_photo_aspect_ratio_label"
                        tools:text="4:3" />
                </RelativeLayout>

'''
    if anchor not in sx:
        raise SystemExit("Settings OIS XML anchor not found for aspect ratio selector.")
    sx = sx.replace(anchor, block + anchor, 1)
    settings_xml.write_text(sx, encoding="utf-8")

strings = strings_file.read_text(encoding="utf-8")
if 'name="leicam_photo_aspect_ratio"' not in strings:
    strings = strings.replace(
        "</resources>",
        '    <string name="leicam_photo_aspect_ratio">Photo aspect ratio</string>\n'
        "</resources>",
        1
    )
    strings_file.write_text(strings, encoding="utf-8")

settings = settings_activity.read_text(encoding="utf-8")
if "private fun setupLeicamPhotoAspectRatio()" not in settings:
    settings = settings.replace(
        "        setupLeicamStabilization()\n",
        "        setupLeicamStabilization()\n        setupLeicamPhotoAspectRatio()\n",
        1
    )
    method = r'''
    private fun setupLeicamPhotoAspectRatio() = binding.apply {
        fun refreshAspectRatio() {
            settingsLeicamPhotoAspectRatio.text = config.leicamPhotoAspectRatio
        }
        refreshAspectRatio()
        settingsLeicamPhotoAspectRatioHolder.setOnClickListener {
            config.leicamPhotoAspectRatio = "4:3"
            config.backPhotoResIndex = 0
            config.frontPhotoResIndex = 0
            refreshAspectRatio()
        }
    }

'''
    anchor = "    private fun setupLeicamStabilization()"
    if anchor not in settings:
        raise SystemExit("Settings stabilization method anchor not found for ratio selector.")
    settings = settings.replace(anchor, method + anchor, 1)
    settings_activity.write_text(settings, encoding="utf-8")

iqm = image_quality_manager.read_text(encoding="utf-8")
if "val requestedRatio = activity.config.leicamPhotoAspectRatio" not in iqm:
    old = '''        return listOf(fullScreenSize) + imageQualities.filter { it.camSelector == cameraSelector }
            .flatMap { it.qualities }
            .sortedByDescending { it.pixels }
            .distinctBy { it.getAspectRatio(activity) }
            .sortedByDescending {
                it.getAspectRatio(activity).split(":").firstOrNull()?.toIntOrNull()
            }
            .filter { it.isSupported(fullScreenSize.isSixteenToNine()) }'''
    new = '''        val allResolutions = listOf(fullScreenSize) + imageQualities.filter { it.camSelector == cameraSelector }
            .flatMap { it.qualities }
            .sortedByDescending { it.pixels }
            .distinctBy { it.getAspectRatio(activity) }
            .sortedByDescending {
                it.getAspectRatio(activity).split(":").firstOrNull()?.toIntOrNull()
            }
            
        val requestedRatio = "4:3"
        val ratioParts = requestedRatio.split(":")
        val targetRatio = if (ratioParts.size == 2) {
            ratioParts[0].toFloatOrNull()?.div(ratioParts[1].toFloatOrNull() ?: 1f)
        } else null
        val matching = if (targetRatio != null) {
            allResolutions.filter {
                kotlin.math.abs(it.width.toFloat() / it.height.toFloat() - targetRatio) < 0.015f
            }
        } else emptyList()
        return matching.ifEmpty { allResolutions }'''
    if old not in iqm:
        raise SystemExit("ImageQualityManager supported-resolution block not found for ratio filter.")
    iqm = iqm.replace(old, new, 1)
    image_quality_manager.write_text(iqm, encoding="utf-8")

# Put the filter shortcut on the lower-right edge above the zoom row.
layout = layout_file.read_text(encoding="utf-8")
toggle_start = layout.find('android:id="@+id/leicam_filter_toggle"')
if toggle_start < 0:
    raise SystemExit("LEICAM filter toggle view missing.")
toggle_end = layout.find("/>", toggle_start)
toggle_xml = layout[toggle_start:toggle_end]
toggle_xml = toggle_xml.replace('app:layout_constraintBottom_toTopOf="@id/camera_mode_holder"', 'app:layout_constraintBottom_toTopOf="@id/leicam_zoom_controls"')
toggle_xml = toggle_xml.replace('app:layout_constraintStart_toStartOf="parent"', 'android:layout_marginEnd="18dp"')
if 'android:layout_marginEnd="18dp"' not in toggle_xml:
    toggle_xml = toggle_xml.replace('android:layout_width="38dp"', 'android:layout_width="38dp"\n        android:layout_marginEnd="18dp"')
layout = layout[:toggle_start] + toggle_xml + layout[toggle_end:]
layout_file.write_text(layout, encoding="utf-8")

print("LEICAM Settings: persistent 4:3 / 16:9 photo aspect ratio; filter shortcut moved to lower-right.")


# --- LEICAM 12MP / 50MP 4:3 capture selector and final UI polish -------------
from pathlib import Path as _Path

_iqm_path = root / "app/src/main/kotlin/org/fossify/camera/helpers/ImageQualityManager.kt"
_iqm = _iqm_path.read_text(encoding="utf-8")

# Include Camera2 high-resolution JPEG outputs regardless of the upstream
# latency preference, so a sensor's full-resolution still mode can be offered.
_capture_sizes_old = '''                        val imageSizes = if (activity.config.captureMode == CaptureMode.MAXIMIZE_QUALITY) {
                            standardImageSizes + configMap.getHighResolutionOutputSizes(ImageFormat.JPEG)
                                .map { MySize(it.width, it.height) }
                        } else {
                            standardImageSizes
                        }'''
_capture_sizes_new = '''                        val imageSizes = standardImageSizes +
                            configMap.getHighResolutionOutputSizes(ImageFormat.JPEG)
                                .map { MySize(it.width, it.height) }'''
if _capture_sizes_old in _iqm:
    _iqm = _iqm.replace(_capture_sizes_old, _capture_sizes_new, 1)

# Offer only 4:3 photo sizes: the closest available mode to 12MP and the
# highest genuine high-resolution mode at or above 40MP. No 16:9 option.
import re as _re
_supported_pattern = r"    fun getSupportedResolutions\(cameraSelector: CameraSelector\): List<MySize> \{[\s\S]*?\n    \}\n\n    private fun getFullScreenResolution"
_supported_replacement = '''    fun getSupportedResolutions(cameraSelector: CameraSelector): List<MySize> {
        val fourByThreeSizes = imageQualities
            .filter { it.camSelector == cameraSelector }
            .flatMap { it.qualities }
            .filter {
                kotlin.math.abs(it.width.toFloat() / it.height.toFloat() - 4f / 3f) < 0.02f
            }
            .distinctBy { it.pixels }

        val twelveMp = fourByThreeSizes.minByOrNull {
            kotlin.math.abs(it.pixels - 12_000_000)
        }
        val fiftyMp = fourByThreeSizes
            .filter { it.pixels >= 40_000_000 }
            .maxByOrNull { it.pixels }

        return listOfNotNull(twelveMp, fiftyMp).distinctBy { it.pixels }
    }

    private fun getFullScreenResolution'''
_iqm, _iqm_count = _re.subn(_supported_pattern, _supported_replacement, _iqm, count=1)
if _iqm_count != 1:
    raise SystemExit("Could not install LEICAM 12MP/50MP resolution list.")
_iqm_path.write_text(_iqm, encoding="utf-8")

# Give the two 4:3 modes stable, distinct IDs for the resolution selector.
_ids_path = root / "app/src/main/res/values/leicam_ids.xml"
_ids_path.write_text('''<?xml version="1.0" encoding="utf-8"?>
<resources>
    <item name="leicam_photo_12mp" type="id" />
    <item name="leicam_photo_50mp" type="id" />
</resources>
''', encoding="utf-8")

_size_path = root / "app/src/main/kotlin/org/fossify/camera/models/MySize.kt"
_size = _size_path.read_text(encoding="utf-8")
_old_button_ids = '''    fun getButtonId(): Int = when {
        isFullScreen -> R.id.photo_full
        isSixteenToNine() -> R.id.photo_16x9
        isFourToThree() -> R.id.photo_4x3
        isSquare() -> R.id.photo_1x1
        else -> throw UnsupportedOperationException("This size $this is not supported")
    }'''
_new_button_ids = '''    fun getButtonId(): Int = when {
        isFullScreen -> R.id.photo_full
        isFourToThree() && pixels < 20_000_000 -> R.id.leicam_photo_12mp
        isFourToThree() -> R.id.leicam_photo_50mp
        isSixteenToNine() -> R.id.photo_16x9
        isSquare() -> R.id.photo_1x1
        else -> throw UnsupportedOperationException("This size $this is not supported")
    }'''
if _old_button_ids not in _size:
    raise SystemExit("MySize.getButtonId anchor missing.")
_size = _size.replace(_old_button_ids, _new_button_ids, 1)
# Camera2 full-resolution JPEG modes can be a few pixels off the nominal 4:3
# ratio; accept a small tolerance so their labels and icons remain supported.
_size = _size.replace(
    "private fun isFourToThree() = ratio == 4 / 3f",
    "private fun isFourToThree() = kotlin.math.abs(ratio - 4f / 3f) < 0.02f",
    1
)
_size_path.write_text(_size, encoding="utf-8")

# Two available choices should open the selector instead of cycling silently.
_preview_path = root / "app/src/main/kotlin/org/fossify/camera/implementations/CameraXPreview.kt"
_preview_source = _preview_path.read_text(encoding="utf-8")
if "if (resolutions.size > 2)" in _preview_source:
    _preview_source = _preview_source.replace("if (resolutions.size > 2)", "if (resolutions.size > 1)", 1)
_preview_path.write_text(_preview_source, encoding="utf-8")

# Show explicit 12MP / 50MP labels rather than indistinguishable aspect icons.
_main_path = root / "app/src/main/kotlin/org/fossify/camera/activities/MainActivity.kt"
_main_source = _main_path.read_text(encoding="utf-8")
_old_create_button = '''            setShadowIcon(resolutionOption.imageDrawableResId)
            id = resolutionOption.buttonViewId'''
_new_create_button = '''            id = resolutionOption.buttonViewId
            if (id == R.id.leicam_photo_12mp || id == R.id.leicam_photo_50mp) {
                text = if (id == R.id.leicam_photo_12mp) "12MP" else "50MP"
                icon = null
            } else {
                setShadowIcon(resolutionOption.imageDrawableResId)
            }'''
if _old_create_button in _main_source:
    _main_source = _main_source.replace(_old_create_button, _new_create_button, 1)
_main_path.write_text(_main_source, encoding="utf-8")

# Raise the zoom choice row slightly to prevent collisions with the shutter area.
_layout_path = root / "app/src/main/res/layout/activity_main.xml"
_layout_source = _layout_path.read_text(encoding="utf-8")
_layout_source = _re.sub(
    r'(android:id="@\+id/leicam_zoom_controls"[\s\S]*?android:layout_marginBottom=")6dp(")',
    r'\g<1>16dp\2',
    _layout_source,
    count=1
)
# The filter shortcut is a compact red-accented text button, not the old "L".
_filter_id_at = _layout_source.find('android:id="@+id/leicam_filter_toggle"')
if _filter_id_at >= 0:
    _filter_end_at = _layout_source.find("/>", _filter_id_at)
    _filter_xml = _layout_source[_filter_id_at:_filter_end_at]
    _filter_xml = _filter_xml.replace('android:layout_width="38dp"', 'android:layout_width="50dp"')
    _filter_xml = _filter_xml.replace('android:text="L"', 'android:text="Filter"')
    _filter_xml = _filter_xml.replace('android:textColor="@android:color/white"', 'android:textColor="#FFFF5252"')
    _filter_xml = _filter_xml.replace('android:textSize="15sp"', 'android:textSize="10sp"')
    if 'android:textStyle="bold"' not in _filter_xml:
        _filter_xml += '\n        android:textStyle="bold"'
    _layout_source = _layout_source[:_filter_id_at] + _filter_xml + _layout_source[_filter_end_at:]
_layout_path.write_text(_layout_source, encoding="utf-8")

print("LEICAM final selector: 4:3 only, real supported 12MP/50MP modes, raised zoom controls, red Filter label.")


# --- LEICAM spacing refinement: lifted filter tray ------------------------
# Keep the filter choices clear of the lower controls.
_layout_path = root / "app/src/main/res/layout/activity_main.xml"
_layout_source = _layout_path.read_text(encoding="utf-8")
# Lift the filter choices clear of the lower controls; retain their spacing
# relative to the Filter shortcut so the tray opens as one balanced group.
_filter_strip_at = _layout_source.find('android:id="@+id/filter_strip"')
if _filter_strip_at >= 0:
    _filter_strip_end = _layout_source.find("</HorizontalScrollView>", _filter_strip_at)
    _filter_strip_xml = _layout_source[_filter_strip_at:_filter_strip_end]
    _filter_strip_xml = _re.sub(
        r'android:layout_marginBottom="\d+dp"',
        'android:layout_marginBottom="22dp"',
        _filter_strip_xml,
        count=1
    )
    _layout_source = (
        _layout_source[:_filter_strip_at] +
        _filter_strip_xml +
        _layout_source[_filter_strip_end:]
    )
_layout_path.write_text(_layout_source, encoding="utf-8")

print("LEICAM filter tray spacing refined: lifted 22dp.")

# --- LEICAM upper filter placement and global tactile feedback --------------
# Place the Filter shortcut directly above the Video / Photo mode selector.
_layout_path = root / "app/src/main/res/layout/activity_main.xml"
_layout_source = _layout_path.read_text(encoding="utf-8")
_filter_id_at = _layout_source.find('android:id="@+id/leicam_filter_toggle"')
if _filter_id_at < 0:
    raise SystemExit("LEICAM Filter control is missing.")
_filter_end_at = _layout_source.find("/>", _filter_id_at)
_filter_xml = _layout_source[_filter_id_at:_filter_end_at]
_filter_xml = _filter_xml.replace(
    'app:layout_constraintBottom_toTopOf="@id/leicam_zoom_controls"',
    'app:layout_constraintBottom_toTopOf="@id/camera_mode_holder"'
)
_filter_xml = _filter_xml.replace('android:layout_marginEnd="18dp"', '')
if 'app:layout_constraintStart_toStartOf="parent"' not in _filter_xml:
    _filter_xml += '\n        app:layout_constraintStart_toStartOf="parent"'
if 'app:layout_constraintEnd_toEndOf="parent"' not in _filter_xml:
    _filter_xml += '\n        app:layout_constraintEnd_toEndOf="parent"'
_layout_source = _layout_source[:_filter_id_at] + _filter_xml + _layout_source[_filter_end_at:]
_layout_path.write_text(_layout_source, encoding="utf-8")

# Add tactile feedback to all clickable controls, including upstream controls,
# LEICAM zoom/resolution controls, and the dynamically-created filter chips.
_main_path = root / "app/src/main/kotlin/org/fossify/camera/activities/MainActivity.kt"
_main_source = _main_path.read_text(encoding="utf-8")
if "private fun setupLeicamHaptics()" not in _main_source:
    _main_source = _main_source.replace(
        "import android.graphics.Bitmap\n",
        "import android.graphics.Bitmap\n"
        "import android.view.HapticFeedbackConstants\n"
        "import android.view.MotionEvent\n"
        "import android.view.View\n"
        "import android.view.ViewGroup\n",
        1
    )
    _haptics_method = r'''
    private fun setupLeicamHaptics() {
        fun attach(view: View) {
            if (view.isClickable || view.isLongClickable) {
                view.isHapticFeedbackEnabled = true
                view.setOnTouchListener { target, event ->
                    if (event.actionMasked == MotionEvent.ACTION_UP && target.isEnabled) {
                        target.performHapticFeedback(HapticFeedbackConstants.VIRTUAL_KEY)
                    }
                    false
                }
            }
            if (view is ViewGroup) {
                for (index in 0 until view.childCount) {
                    attach(view.getChildAt(index))
                }
            }
        }
        binding.root.post { attach(binding.root) }
    }

'''
    _anchor = "    private fun animateCameraToggle() {"
    if _anchor not in _main_source:
        raise SystemExit("MainActivity haptics insertion anchor missing.")
    _main_source = _main_source.replace(_anchor, _haptics_method + _anchor, 1)

if "        setupLeicamHaptics()\n" not in _main_source:
    _main_source = _main_source.replace(
        "        setupLeicamZoomControls()\n",
        "        setupLeicamZoomControls()\n        setupLeicamHaptics()\n",
        1
    )
    if "        setupLeicamHaptics()\n" not in _main_source:
        raise SystemExit("Could not hook global LEICAM haptics initialization.")
_main_path.write_text(_main_source, encoding="utf-8")

print("LEICAM UI: Filter shortcut raised above Video/Photo tabs; tactile feedback enabled for clickable controls.")



# --- LEICAM visible post-capture AI processing state -----------------------
# Keep the camera responsive while the original JPEG is safely saved and the
# enhanced copy is generated in the background.
_processing_listener = root / "app/src/main/kotlin/org/fossify/camera/implementations/CameraXPreviewListener.kt"
_processing_activity = root / "app/src/main/kotlin/org/fossify/camera/activities/MainActivity.kt"
_processing_layout = root / "app/src/main/res/layout/activity_main.xml"

_listener_source = _processing_listener.read_text(encoding="utf-8")
if "fun onImageProcessingStarted()" not in _listener_source:
    _listener_source = _listener_source.replace(
        "    fun onPhotoCaptureEnd()\n",
        "    fun onPhotoCaptureEnd()\n"
        "    fun onImageProcessingStarted() {}\n"
        "    fun onImageProcessingFinished() {}\n",
        1
    )
    _processing_listener.write_text(_listener_source, encoding="utf-8")

_preview_source = preview_file.read_text(encoding="utf-8")
_old_processing_callback = '''                                    activity.runOnUiThread { listener.onPhotoCaptureEnd() }
                                    val preferences = activity.getSharedPreferences(
                                        "leicam_camera", Context.MODE_PRIVATE
                                    )'''
_new_processing_callback = '''                                    activity.runOnUiThread {
                                        listener.onPhotoCaptureEnd()
                                        listener.onImageProcessingStarted()
                                    }
                                    val preferences = activity.getSharedPreferences(
                                        "leicam_camera", Context.MODE_PRIVATE
                                    )'''
if _old_processing_callback in _preview_source:
    _preview_source = _preview_source.replace(
        _old_processing_callback, _new_processing_callback, 1
    )
    _preview_source = _preview_source.replace(
        '''                                        activity.runOnUiThread {
                                            listener.onMediaSaved(filteredUri ?: savedUri)
                                        }''',
        '''                                        activity.runOnUiThread {
                                            listener.onImageProcessingFinished()
                                            listener.onMediaSaved(filteredUri ?: savedUri)
                                        }''',
        1
    )
    preview_file.write_text(_preview_source, encoding="utf-8")
elif "listener.onImageProcessingStarted()" not in _preview_source:
    raise SystemExit("Could not locate LEICAM post-capture callback for processing state.")

_layout_source = _processing_layout.read_text(encoding="utf-8")
if 'android:id="@+id/leicam_processing_overlay"' not in _layout_source:
    _overlay = '''    <LinearLayout
        android:id="@+id/leicam_processing_overlay"
        android:layout_width="wrap_content"
        android:layout_height="wrap_content"
        android:orientation="horizontal"
        android:gravity="center"
        android:paddingStart="18dp"
        android:paddingEnd="18dp"
        android:paddingTop="12dp"
        android:paddingBottom="12dp"
        android:background="#D9161616"
        android:elevation="32dp"
        android:visibility="gone"
        app:layout_constraintBottom_toBottomOf="parent"
        app:layout_constraintEnd_toEndOf="parent"
        app:layout_constraintStart_toStartOf="parent"
        app:layout_constraintTop_toTopOf="parent">

        <ProgressBar
            android:layout_width="20dp"
            android:layout_height="20dp"
            android:indeterminate="true"
            android:indeterminateTint="@android:color/white" />

        <TextView
            android:layout_width="wrap_content"
            android:layout_height="wrap_content"
            android:layout_marginStart="12dp"
            android:text="Processing image"
            android:textColor="@android:color/white"
            android:textSize="14sp"
            android:fontFamily="sans-serif-medium" />
    </LinearLayout>

'''
    _overlay_anchor = '    <FrameLayout\n        android:id="@+id/top_options"'
    if _overlay_anchor not in _layout_source:
        raise SystemExit("Could not find top options anchor for processing overlay.")
    _layout_source = _layout_source.replace(_overlay_anchor, _overlay + _overlay_anchor, 1)
    _processing_layout.write_text(_layout_source, encoding="utf-8")

_activity_source = _processing_activity.read_text(encoding="utf-8")
if "override fun onImageProcessingStarted()" not in _activity_source:
    _processing_methods = '''
    override fun onImageProcessingStarted() {
        runOnUiThread {
            if (!isDestroyed) binding.leicamProcessingOverlay.beVisible()
        }
    }

    override fun onImageProcessingFinished() {
        runOnUiThread {
            if (!isDestroyed) binding.leicamProcessingOverlay.beGone()
        }
    }

'''
    _processing_anchor = "    override fun onPhotoCaptureStart() {"
    if _processing_anchor not in _activity_source:
        raise SystemExit("Could not find MainActivity photo capture callback anchor.")
    _activity_source = _activity_source.replace(
        _processing_anchor, _processing_methods + _processing_anchor, 1
    )
    _processing_activity.write_text(_activity_source, encoding="utf-8")

print("LEICAM: visible Processing image indicator is shown during background AI enhancement.")
