#!/usr/bin/env python3
"""Restore CameraX's compatible quality fallback so UHD selection cannot block video recording."""
from pathlib import Path
import sys

root = Path(sys.argv[1]).resolve()
camera_session = root / "core/camera/src/main/java/com/google/jetpackcamera/core/camera/CameraSession.kt"
source = camera_session.read_text()

strict = """                val qualitySelector = if (quality == androidx.camera.video.Quality.UHD) {
                    QualitySelector.from(quality)
                } else {
                    QualitySelector.from(
                        quality,
                        FallbackStrategy.lowerQualityOrHigherThan(quality)
                    )
                }
                setQualitySelector(qualitySelector)"""

compatible = """                setQualitySelector(
                    QualitySelector.from(
                        quality,
                        FallbackStrategy.lowerQualityOrHigherThan(quality)
                    )
                )"""

count = source.count(strict)
if count != 1:
    raise SystemExit(
        f"Could not safely restore CameraX quality fallback: expected one strict UHD selector, found {count}"
    )

camera_session.write_text(source.replace(strict, compatible, 1))
print("Restored CameraX quality fallback: prefer UHD, continue recording with the next supported quality when UHD is unavailable.")
