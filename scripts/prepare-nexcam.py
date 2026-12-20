#!/usr/bin/env python3
"""Prepare Google's Jetpack Camera App source for the NexCam test build."""
from pathlib import Path
import re
import sys

root = Path(sys.argv[1]).resolve()
gradle = root / "app/build.gradle.kts"
settings = root / "settings.gradle.kts"
strings = root / "app/src/main/res/values/strings.xml"
props = root / "gradle.properties"

for path in (gradle, settings, strings, props):
    if not path.is_file():
        raise SystemExit(f"Required upstream file missing: {path}")

text = gradle.read_text()
old_id = 'applicationId = "com.google.jetpackcamera"'
if text.count(old_id) != 1:
    raise SystemExit("Could not safely locate upstream applicationId")
text = text.replace(old_id, 'applicationId = "com.nexcam.camera"', 1)
# Keep Google's source namespace to avoid risky package-wide refactoring.
gradle.write_text(text)

settings_text = settings.read_text()
settings_text, count = re.subn(r'rootProject\.name\s*=\s*"[^"]+"', 'rootProject.name = "NexCam"', settings_text, count=1)
if count != 1:
    raise SystemExit("Could not safely rename Gradle root project")
settings.write_text(settings_text)

strings_text = strings.read_text()
strings_text, full_count = re.subn(r'(<string name="app_name_full"[^>]*>)[^<]*(</string>)', r'\1NexCam\2', strings_text, count=1)
strings_text, short_count = re.subn(r'(<string name="app_name_short"[^>]*>)[^<]*(</string>)', r'\1NexCam\2', strings_text, count=1)
if full_count != 1 or short_count != 1:
    raise SystemExit("Could not safely set NexCam launcher labels")
strings.write_text(strings_text)

props_text = props.read_text()
props_text, count = re.subn(r'org\.gradle\.jvmargs=.*', 'org.gradle.jvmargs=-Xmx4g -Dfile.encoding=UTF-8', props_text, count=1)
if count != 1:
    raise SystemExit("Could not safely set CI Gradle heap")
props.write_text(props_text)

print("Prepared NexCam: applicationId=com.nexcam.camera, upstream namespace preserved, app label=NexCam.")
