#!/usr/bin/env python3
"""Apply minimal LEICAM branding to a clean Open Camera checkout."""

from pathlib import Path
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
    manifest = manifest.replace('android:label="@string/app_name"', 'android:label="LEICAM"', 1)
elif 'android:label="Open Camera"' in manifest:
    manifest = manifest.replace('android:label="Open Camera"', 'android:label="LEICAM"', 1)
else:
    raise SystemExit("Expected app label was not found in AndroidManifest.xml.")
manifest_file.write_text(manifest, encoding="utf-8")

print("LEICAM applicationId and launcher label applied.")
