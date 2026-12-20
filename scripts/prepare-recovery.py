#!/usr/bin/env python3
"""Prepare a minimal, unmodified Fossify Camera base branded as LEICAM for crash isolation."""
from pathlib import Path
import re
import sys

root = Path(sys.argv[1]).resolve()
gradle_file = root / "app" / "build.gradle.kts"
properties_file = root / "gradle.properties"
strings_file = root / "app" / "src" / "main" / "res" / "values" / "strings.xml"

for path in (gradle_file, properties_file, strings_file):
    if not path.is_file():
        raise SystemExit(f"Missing expected Fossify file: {path}")

gradle = gradle_file.read_text(encoding="utf-8")
gradle, n1 = re.subn(
    r'applicationId = project\.property\("APP_ID"\)\.toString\(\)',
    'applicationId = "com.leicam.camera"',
    gradle, count=1
)
gradle, n2 = re.subn(
    r'namespace = project\.property\("APP_ID"\)\.toString\(\)',
    'namespace = "org.fossify.camera"',
    gradle, count=1
)
if n1 != 1 or n2 != 1:
    raise SystemExit("Could not safely set LEICAM package identity.")
gradle_file.write_text(gradle, encoding="utf-8")

properties = properties_file.read_text(encoding="utf-8")
properties, n3 = re.subn(r"(?m)^APP_ID=.*$", "APP_ID=org.fossify.camera", properties, count=1)
if n3 != 1:
    raise SystemExit("Could not preserve Fossify source namespace.")
properties_file.write_text(properties, encoding="utf-8")

strings = strings_file.read_text(encoding="utf-8")
strings, n4 = re.subn(
    r'(<string\s+name="app_launcher_name">).*?(</string>)',
    r'\1LEICAM Recovery\2', strings, count=1, flags=re.DOTALL
)
if n4 != 1:
    raise SystemExit("Could not set launcher label.")
strings_file.write_text(strings, encoding="utf-8")

print("Recovery build: clean Fossify Camera, LEICAM package and label only.")
