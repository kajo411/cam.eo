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
text, n1 = re.subn(r'namespace\s*=\s*"com\\.google\\.jetpackcamera"', 'namespace = "com.google.jetpackcamera"', text, count=1)
# Keep Google's source namespace to avoid risky package-wide refactoring.
text, n2 = re.subn(r'applicationId\s*=\s*"com\\.google\\.jetpackcamera"', 'applicationId = "com.nexcam.camera"', text, count=1)
if n2 != 1:
    raise SystemExit("Could not safely set NexCam applicationId in app/build.gradle.kts")
gradle.write_text(text)

settings_text = settings.read_text()
settings_text, n3 = re.subn(r'rootProject\.name\s*=\s*"[^"]+"', 'rootProject.name = "NexCam"', settings_text, count=1)
if n3 != 1:
    raise SystemExit("Could not safely rename Gradle root project")
settings.write_text(settings_text)

strings_text = strings.read_text()
strings_text, n4 = re.subn(r'(<string name="app_name_full"[^>]*>)[^<]*(</string>)', r'\1NexCam\2', strings_text, count=1)
strings_text, n5 = re.subn(r'(<string name="app_name_short"[^>]*>)[^<]*(</string>)', r'\1NexCam\2', strings_text, count=1)
if n4 != 1 or n5 != 1:
    raise SystemExit("Could not safely set NexCam launcher labels")
strings.write_text(strings_text)

props_text = props.read_text()
props_text, n6 = re.subn(r'org\.gradle\.jvmargs=.*', 'org.gradle.jvmargs=-Xmx4g -Dfile.encoding=UTF-8', props_text, count=1)
if n6 != 1:
    raise SystemExit("Could not safely set CI Gradle heap")
props.write_text(props_text)

print("Prepared NexCam: applicationId=com.nexcam.camera, upstream namespace preserved, app label=NexCam.")
