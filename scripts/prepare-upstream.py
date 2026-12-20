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
