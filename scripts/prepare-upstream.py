#!/usr/bin/env python3
"""Apply minimal leicam branding to a clean Open Camera checkout."""

from pathlib import Path
import re
import sys

root = Path(sys.argv[1]).resolve()
gradle_file = root / "app" / "build.gradle"
manifest_file = root / "app" / "src" / "main" / "AndroidManifest.xml"

if not gradle_file.is_file() or not manifest_file.is_file():
    raise SystemExit("Open Camera source layout was not recognized; refusing to patch.")

gradle = gradle_file.read_text(encoding="utf-8")
old_id = 'applicationId "net.sourceforge.opencamera"'
new_id = 'applicationId "com.leicam.camera"'
if old_id not in gradle:
    raise SystemExit("Expected upstream applicationId was not found; review upstream changes.")
gradle_file.write_text(gradle.replace(old_id, new_id, 1), encoding="utf-8")

manifest = manifest_file.read_text(encoding="utf-8")
if 'android:label="@string/app_name"' in manifest:
    manifest = manifest.replace('android:label="@string/app_name"', 'android:label="leicam"', 1)
elif 'android:label="Open Camera"' in manifest:
    manifest = manifest.replace('android:label="Open Camera"', 'android:label="leicam"', 1)
else:
    raise SystemExit("Expected app label was not found in AndroidManifest.xml.")
manifest_file.write_text(manifest, encoding="utf-8")

# Add a Leica-inspired, original leicam overlay while retaining Open Camera's
# tested capture pipeline and hidden native controls as the compatibility layer.
activity_file = root / "app" / "src" / "main" / "java" / "net" / "sourceforge" / "opencamera" / "MainActivity.java"
if not activity_file.is_file():
    raise SystemExit("MainActivity.java was not found; refusing to patch the UI.")

activity = activity_file.read_text(encoding="utf-8")
preview_start = activity.find("preview = new Preview(")
if "setupLeicamUi();" not in activity:
    if preview_start < 0:
        raise SystemExit("Preview initialization point was not found; refusing to patch the UI.")
    preview_end = activity.find(");", preview_start) + 2
    if preview_end < 2:
        raise SystemExit("Preview initialization terminator was not found; refusing to patch the UI.")
    activity = activity[:preview_end] + "\n        setupLeicamUi();" + activity[preview_end:]
if "setupLeicamUi();" not in activity:
    if preview_match is None:
        raise SystemExit("Preview initialization point was not found; refusing to patch the UI.")
    activity = activity[:preview_match.end()] + "\\n        setupLeicamUi();" + activity[preview_match.end():]

if "private void setupLeicamUi()" not in activity:
    method = r'''
    // Original leicam camera surface. The existing Open Camera controls remain
    // available underneath as a compatibility layer for device-specific features.
    private void setupLeicamUi() {
        final android.widget.FrameLayout host = (android.widget.FrameLayout)findViewById(android.R.id.content);
        if (host == null || findViewById(0x4c454943) != null) return;

        final android.widget.FrameLayout overlay = new android.widget.FrameLayout(this);
        overlay.setId(0x4c454943);
        overlay.setClipChildren(false);
        overlay.setClipToPadding(false);
        overlay.setBackgroundColor(android.graphics.Color.TRANSPARENT);

        android.widget.LinearLayout shell = new android.widget.LinearLayout(this);
        shell.setOrientation(android.widget.LinearLayout.VERTICAL);
        shell.setPadding(dp(18), dp(14), dp(18), dp(18));
        shell.setGravity(android.view.Gravity.CENTER_HORIZONTAL);
        android.widget.FrameLayout.LayoutParams shellParams = new android.widget.FrameLayout.LayoutParams(
                android.view.ViewGroup.LayoutParams.MATCH_PARENT,
                android.view.ViewGroup.LayoutParams.MATCH_PARENT);
        overlay.addView(shell, shellParams);

        // Preset strip replaces the old branding header for a cleaner camera-first layout.
        android.widget.HorizontalScrollView filtersScroll = new android.widget.HorizontalScrollView(this);
        filtersScroll.setHorizontalScrollBarEnabled(false);
        filtersScroll.setFillViewport(false);
        android.widget.LinearLayout filters = new android.widget.LinearLayout(this);
        filters.setGravity(android.view.Gravity.CENTER_VERTICAL);
        filters.setOrientation(android.widget.LinearLayout.HORIZONTAL);
        filters.setPadding(dp(2), dp(4), dp(2), dp(4));
        addLeicamFilter(filters, "NATURAL", "none");
        addLeicamFilter(filters, "MONO", "mono");
        addLeicamFilter(filters, "SEPIA", "sepia");
        addLeicamFilter(filters, "AQUA", "aqua");
        addLeicamFilter(filters, "SOLAR", "solarize");
        filtersScroll.addView(filters);
        shell.addView(filtersScroll, new android.widget.LinearLayout.LayoutParams(
                android.view.ViewGroup.LayoutParams.MATCH_PARENT, dp(46)));


        // Direct zoom presets; Preview maps requested magnification to supported camera ratios.
        android.widget.LinearLayout zoomRow = new android.widget.LinearLayout(this);
        zoomRow.setGravity(android.view.Gravity.CENTER);
        zoomRow.setOrientation(android.widget.LinearLayout.HORIZONTAL);
        zoomRow.setPadding(0, dp(8), 0, dp(8));
        addLeicamZoom(zoomRow, "1×", 1.0f);
        addLeicamZoom(zoomRow, "2×", 2.0f);
        addLeicamZoom(zoomRow, "5×", 5.0f);
        shell.addView(zoomRow, new android.widget.LinearLayout.LayoutParams(
                android.view.ViewGroup.LayoutParams.MATCH_PARENT, dp(42)));

        // Last captured item preview, refreshed after capture and when the activity resumes.
        final android.widget.ImageView lastShot = new android.widget.ImageView(this);
        lastShot.setTag("leicam_latest_thumbnail");
        lastShot.setScaleType(android.widget.ImageView.ScaleType.CENTER_CROP);
        lastShot.setBackgroundColor(0xff292929);
        android.graphics.drawable.GradientDrawable thumbBg = new android.graphics.drawable.GradientDrawable();
        thumbBg.setColor(0xff292929);
        thumbBg.setCornerRadius(dp(10));
        lastShot.setBackground(thumbBg);
        android.widget.LinearLayout.LayoutParams thumbParams = new android.widget.LinearLayout.LayoutParams(dp(58), dp(58));
        thumbParams.topMargin = dp(8);
        shell.addView(lastShot, thumbParams);
        lastShot.setOnClickListener(v -> {
            android.view.View gallery = findViewById(R.id.gallery);
            if (gallery != null) gallery.performClick();
        });
        refreshLeicamThumbnail(lastShot);
        lastShot.setContentDescription("Latest photo or video");

        android.widget.Space spacer = new android.widget.Space(this);
        shell.addView(spacer, new android.widget.LinearLayout.LayoutParams(1, 0, 1f));

        android.widget.LinearLayout bottom = new android.widget.LinearLayout(this);
        bottom.setOrientation(android.widget.LinearLayout.VERTICAL);
        bottom.setPadding(dp(12), dp(12), dp(12), dp(12));
        android.graphics.drawable.GradientDrawable panel = new android.graphics.drawable.GradientDrawable();
        panel.setColor(0xdd111111);
        panel.setCornerRadius(dp(18));
        bottom.setBackground(panel);

        android.widget.LinearLayout controls = new android.widget.LinearLayout(this);
        controls.setGravity(android.view.Gravity.CENTER);
        controls.setOrientation(android.widget.LinearLayout.HORIZONTAL);
        controls.setPadding(0, dp(12), 0, 0);
        controls.addView(actionLabel("GALLERY", R.id.gallery), new android.widget.LinearLayout.LayoutParams(0, dp(48), 1f));
        controls.addView(actionLabel("SETTINGS", R.id.settings), new android.widget.LinearLayout.LayoutParams(0, dp(48), 1f));

        final android.widget.TextView shutter = label("●", 34, 0xffffffff, true);
        shutter.setGravity(android.view.Gravity.CENTER);
        android.graphics.drawable.GradientDrawable shutterBg = new android.graphics.drawable.GradientDrawable();
        shutterBg.setShape(android.graphics.drawable.GradientDrawable.OVAL);
        shutterBg.setColor(0xfff2f2f2);
        shutterBg.setStroke(dp(3), 0xff999999);
        shutter.setBackground(shutterBg);
        shutter.setOnClickListener(v -> {
            android.view.View capture = findViewById(R.id.take_photo);
            if (capture != null) capture.performClick();
        });
        controls.addView(shutter, new android.widget.LinearLayout.LayoutParams(dp(64), dp(64)));
        controls.addView(actionLabel("LENS", R.id.switch_camera), new android.widget.LinearLayout.LayoutParams(0, dp(48), 1f));
        controls.addView(actionLabel("VIDEO", R.id.switch_video), new android.widget.LinearLayout.LayoutParams(0, dp(48), 1f));
        bottom.addView(controls);
        shell.addView(bottom, new android.widget.LinearLayout.LayoutParams(
                android.view.ViewGroup.LayoutParams.MATCH_PARENT, android.widget.LinearLayout.LayoutParams.WRAP_CONTENT));

        android.widget.FrameLayout.LayoutParams overlayParams = new android.widget.FrameLayout.LayoutParams(
                android.view.ViewGroup.LayoutParams.MATCH_PARENT, android.view.ViewGroup.LayoutParams.MATCH_PARENT);
        host.addView(overlay, overlayParams);
        applyLeicamLegacyControlVisibility();
    }


    private void addLeicamZoom(android.widget.LinearLayout parent, String title, float requested) {
        android.widget.TextView chip = label(title, 12, 0xffeeeeee, true);
        chip.setPadding(dp(18), 0, dp(18), 0);
        android.graphics.drawable.GradientDrawable bg = new android.graphics.drawable.GradientDrawable();
        bg.setColor(requested == 1.0f ? 0xffeeeeee : 0xcc202020);
        bg.setCornerRadius(dp(18));
        chip.setBackground(bg);
        chip.setTextColor(requested == 1.0f ? 0xff111111 : 0xffeeeeee);
        android.widget.LinearLayout.LayoutParams lp = new android.widget.LinearLayout.LayoutParams(
                android.widget.LinearLayout.LayoutParams.WRAP_CONTENT, dp(34));
        lp.setMargins(dp(5), 0, dp(5), 0);
        parent.addView(chip, lp);
        chip.setOnClickListener(v -> {
            try {
                if (preview == null) {
                    android.widget.Toast.makeText(this, "Kamera belum siap", android.widget.Toast.LENGTH_SHORT).show();
                    return;
                }
                java.lang.reflect.Field ratiosField = preview.getClass().getDeclaredField("zoom_ratios");
                ratiosField.setAccessible(true);
                java.util.List<Integer> ratios = (java.util.List<Integer>)ratiosField.get(preview);
                if (ratios == null || ratios.isEmpty()) {
                    android.widget.Toast.makeText(this, "Zoom tidak tersedia", android.widget.Toast.LENGTH_SHORT).show();
                    return;
                }
                int best = 0;
                float bestDiff = Float.MAX_VALUE;
                for (int i = 0; i < ratios.size(); i++) {
                    float actual = ratios.get(i) / 100.0f;
                    float diff = Math.abs(actual - requested);
                    if (diff < bestDiff) { bestDiff = diff; best = i; }
                }
                java.lang.reflect.Method zoomMethod = null;
                for (java.lang.reflect.Method candidate : preview.getClass().getDeclaredMethods()) {
                    if (candidate.getName().equals("zoomTo") && candidate.getParameterTypes().length == 2
                            && candidate.getParameterTypes()[0] == int.class
                            && candidate.getParameterTypes()[1] == boolean.class) {
                        zoomMethod = candidate; break;
                    }
                }
                if (zoomMethod == null) throw new NoSuchMethodException("Preview.zoomTo(int, boolean)");
                zoomMethod.setAccessible(true);
                zoomMethod.invoke(preview, best, true);
                for (int i = 0; i < parent.getChildCount(); i++) {
                    android.view.View item = parent.getChildAt(i);
                    if (item instanceof android.widget.TextView) {
                        boolean active = item == chip;
                        android.graphics.drawable.GradientDrawable selected = new android.graphics.drawable.GradientDrawable();
                        selected.setColor(active ? 0xffeeeeee : 0xcc202020);
                        selected.setCornerRadius(dp(18));
                        item.setBackground(selected);
                        ((android.widget.TextView)item).setTextColor(active ? 0xff111111 : 0xffeeeeee);
                    }
                }
            } catch (Exception e) {
                android.util.Log.w(TAG, "leicam zoom preset failed", e);
            }
        });
    }

    private void refreshLeicamThumbnail(android.widget.ImageView target) {
        try {
            StorageUtils.Media media = applicationInterface.getStorageUtils().getLatestMedia();
            if (media == null || media.uri == null) return;
            android.graphics.Bitmap bitmap;
            if (media.video) {
                bitmap = android.provider.MediaStore.Video.Thumbnails.getThumbnail(
                        getContentResolver(), media.id, android.provider.MediaStore.Video.Thumbnails.MINI_KIND, null);
            } else {
                bitmap = android.provider.MediaStore.Images.Thumbnails.getThumbnail(
                        getContentResolver(), media.id, android.provider.MediaStore.Images.Thumbnails.MINI_KIND, null);
            }
            if (bitmap != null) target.setImageBitmap(bitmap);
        } catch (Exception e) {
            android.util.Log.w(TAG, "leicam thumbnail unavailable", e);
        }
    }

    private int dp(float value) {
        return (int)(value * getResources().getDisplayMetrics().density + 0.5f);
    }

    private android.widget.TextView label(String text, int size, int color, boolean bold) {
        android.widget.TextView view = new android.widget.TextView(this);
        view.setText(text);
        view.setTextSize(size);
        view.setTextColor(color);
        view.setGravity(android.view.Gravity.CENTER);
        if (bold) view.setTypeface(android.graphics.Typeface.DEFAULT, android.graphics.Typeface.BOLD);
        return view;
    }

    private android.widget.TextView actionLabel(String text, int targetId) {
        android.widget.TextView view = label(text, 10, 0xffeeeeee, true);
        view.setLetterSpacing(0.06f);
        view.setOnClickListener(v -> {
            android.view.View target = findViewById(targetId);
            if (target != null) target.performClick();
        });
        return view;
    }

    private void addLeicamFilter(android.widget.LinearLayout parent, String title, String effect) {
        android.widget.TextView chip = label(title, 10, 0xffeeeeee, true);
        chip.setLetterSpacing(0.04f);
        chip.setPadding(dp(13), 0, dp(13), 0);
        android.graphics.drawable.GradientDrawable bg = new android.graphics.drawable.GradientDrawable();
        bg.setColor(effect.equals("none") ? 0xffeeeeee : 0xcc202020);
        bg.setCornerRadius(dp(22));
        chip.setTextColor(effect.equals("none") ? 0xff111111 : 0xfff5f5f5);
        chip.setBackground(bg);
        chip.setElevation(dp(2));
        android.widget.LinearLayout.LayoutParams lp = new android.widget.LinearLayout.LayoutParams(
                android.widget.LinearLayout.LayoutParams.WRAP_CONTENT, dp(34));
        lp.setMargins(0, 0, dp(8), 0);
        parent.addView(chip, lp);
        chip.setOnClickListener(v -> {
            if (applyLeicamColorEffect(effect)) {
                for (int i = 0; i < parent.getChildCount(); i++) {
                    android.view.View item = parent.getChildAt(i);
                    if (item instanceof android.widget.TextView) {
                        android.widget.TextView option = (android.widget.TextView)item;
                        boolean active = item == chip;
                        android.graphics.drawable.GradientDrawable selectedBg = new android.graphics.drawable.GradientDrawable();
                        selectedBg.setColor(active ? 0xffeeeeee : 0xcc202020);
                        selectedBg.setCornerRadius(dp(22));
                        option.setBackground(selectedBg);
                        option.setTextColor(active ? 0xff111111 : 0xfff5f5f5);
                    }
                }
            }
        });
    }

    private boolean applyLeicamColorEffect(String effect) {
        try {
            if (preview == null) {
                android.widget.Toast.makeText(this, "Kamera belum siap", android.widget.Toast.LENGTH_SHORT).show();
                return false;
            }
            // Open Camera keeps its active CameraController as a private Preview field.
            // Use that controller directly; Preview does not expose getCameraController().
            java.lang.reflect.Field field = preview.getClass().getDeclaredField("camera_controller");
            field.setAccessible(true);
            Object controller = field.get(preview);
            if (controller == null) {
                android.widget.Toast.makeText(this, "Kamera belum siap", android.widget.Toast.LENGTH_SHORT).show();
                return false;
            }
            java.lang.reflect.Method setter = controller.getClass().getMethod("setColorEffect", String.class);
            // CameraController.setColorEffect() returns void. A null reflection
            // result therefore means success, not an unsupported preset.
            setter.invoke(controller, effect);
            return true;
        } catch (Exception e) {
            android.widget.Toast.makeText(this, "Gagal menerapkan filter", android.widget.Toast.LENGTH_SHORT).show();
            android.util.Log.w(TAG, "leicam color effect unavailable: " + effect, e);
            return false;
        }
    }

    private void applyLeicamLegacyControlVisibility() {
        int[] ids = { R.id.take_photo, R.id.gallery, R.id.settings, R.id.popup,
                R.id.switch_video, R.id.switch_camera, R.id.exposure, R.id.exposure_lock };
        for (int id : ids) {
            android.view.View view = findViewById(id);
            if (view != null) {
                view.setAlpha(0.0f);
                // Keep the native control clickable: custom proxy buttons invoke performClick().
            }
        }
    }
'''
    # Insert before the final class brace.
    pos = activity.rfind("}")
    if pos < 0:
        raise SystemExit("Could not locate MainActivity class end.")
    activity = activity[:pos] + method + "\n" + activity[pos:]

# Re-apply after Open Camera recalculates its own control placement on resume.
resume_marker = "mainUI.layoutUI();"
resume_patch = resume_marker + "\n        applyLeicamLegacyControlVisibility();"
if resume_patch not in activity:
    if resume_marker not in activity:
        raise SystemExit("MainUI resume layout point was not found.")
    activity = activity.replace(resume_marker, resume_patch, 1)

activity_file.write_text(activity, encoding="utf-8")
print("leicam branding and Leica-inspired camera UI overlay applied.")

