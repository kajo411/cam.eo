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

        android.widget.LinearLayout header = new android.widget.LinearLayout(this);
        header.setGravity(android.view.Gravity.CENTER_VERTICAL);
        header.setOrientation(android.widget.LinearLayout.HORIZONTAL);
        android.widget.TextView brand = label("leicam", 19, 0xffffffff, true);
        brand.setLetterSpacing(0.22f);
        header.addView(brand, new android.widget.LinearLayout.LayoutParams(0, dp(38), 1f));
        android.widget.TextView device = label("KLEE  •  CAMERA", 10, 0xffdddddd, false);
        device.setLetterSpacing(0.12f);
        header.addView(device);
        shell.addView(header);

        android.widget.Space spacer = new android.widget.Space(this);
        shell.addView(spacer, new android.widget.LinearLayout.LayoutParams(1, 0, 1f));

        android.widget.LinearLayout bottom = new android.widget.LinearLayout(this);
        bottom.setOrientation(android.widget.LinearLayout.VERTICAL);
        bottom.setPadding(dp(12), dp(12), dp(12), dp(12));
        android.graphics.drawable.GradientDrawable panel = new android.graphics.drawable.GradientDrawable();
        panel.setColor(0xdd111111);
        panel.setCornerRadius(dp(18));
        bottom.setBackground(panel);

        android.widget.HorizontalScrollView filtersScroll = new android.widget.HorizontalScrollView(this);
        filtersScroll.setHorizontalScrollBarEnabled(false);
        android.widget.LinearLayout filters = new android.widget.LinearLayout(this);
        filters.setGravity(android.view.Gravity.CENTER_VERTICAL);
        filters.setOrientation(android.widget.LinearLayout.HORIZONTAL);
        addLeicamFilter(filters, "NATURAL", "none");
        addLeicamFilter(filters, "MONO", "mono");
        addLeicamFilter(filters, "SEPIA", "sepia");
        addLeicamFilter(filters, "AQUA", "aqua");
        addLeicamFilter(filters, "SOLAR", "solarize");
        filtersScroll.addView(filters);
        bottom.addView(filtersScroll, new android.widget.LinearLayout.LayoutParams(
                android.view.ViewGroup.LayoutParams.MATCH_PARENT, dp(42)));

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
        bg.setColor(0xff292929);
        bg.setCornerRadius(dp(20));
        chip.setBackground(bg);
        android.widget.LinearLayout.LayoutParams lp = new android.widget.LinearLayout.LayoutParams(
                android.widget.LinearLayout.LayoutParams.WRAP_CONTENT, dp(34));
        lp.setMargins(0, 0, dp(8), 0);
        parent.addView(chip, lp);
        chip.setOnClickListener(v -> applyLeicamColorEffect(effect));
    }

    private void applyLeicamColorEffect(String effect) {
        try {
            Object controller = preview.getClass().getMethod("getCameraController").invoke(preview);
            if (controller == null) {
                android.widget.Toast.makeText(this, "Camera belum siap", android.widget.Toast.LENGTH_SHORT).show();
                return;
            }
            java.lang.reflect.Method setter = controller.getClass().getMethod("setColorEffect", String.class);
            Object result = setter.invoke(controller, effect);
            if (result == null) {
                android.widget.Toast.makeText(this, "Filter tidak didukung oleh kamera ini", android.widget.Toast.LENGTH_SHORT).show();
            }
        } catch (Exception e) {
            android.widget.Toast.makeText(this, "Filter belum didukung oleh driver kamera", android.widget.Toast.LENGTH_SHORT).show();
            android.util.Log.w(TAG, "leicam color effect unavailable: " + effect, e);
        }
    }

    private void applyLeicamLegacyControlVisibility() {
        int[] ids = { R.id.take_photo, R.id.gallery, R.id.settings, R.id.popup,
                R.id.switch_video, R.id.switch_camera, R.id.exposure, R.id.exposure_lock };
        for (int id : ids) {
            android.view.View view = findViewById(id);
            if (view != null) {
                view.setAlpha(0.0f);
                view.setClickable(false);
                view.setFocusable(false);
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

