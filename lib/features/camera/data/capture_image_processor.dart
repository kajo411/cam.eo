import 'dart:io';

import 'package:device_info_plus/device_info_plus.dart';
import 'package:exif/exif.dart';
import 'package:image/image.dart' as img;

import '../domain/camera_look.dart';

class CaptureImageProcessor {
  Future<File> process(
    File source, {
    required CameraLook look,
    required bool watermark,
    required int focalLengthMm,
    bool mirrorHorizontal = false,
    File? metadataSource,
  }) async {
    final bytes = await source.readAsBytes();
    final metadataBytes = metadataSource == null ? bytes : await metadataSource.readAsBytes();
    var decoded = img.decodeImage(bytes);
    if (decoded == null) return source;

    if (mirrorHorizontal) decoded = img.flipHorizontal(decoded);
    final saturation = look == CameraLook.vibrant ? 1.22 : 1.04;
    final contrast = look == CameraLook.vibrant ? 1.05 : 1.015;
    final warmth = look == CameraLook.authentic ? 1.5 : 0.0;

    for (final pixel in decoded) {
      final red = pixel.r.toDouble();
      final green = pixel.g.toDouble();
      final blue = pixel.b.toDouble();
      final luminance = red * 0.2126 + green * 0.7152 + blue * 0.0722;
      pixel
        ..r = (luminance + (red - luminance) * saturation - 128 * (contrast - 1) + 128 + warmth)
            .clamp(0, 255)
        ..g = (luminance + (green - luminance) * saturation - 128 * (contrast - 1) + 128)
            .clamp(0, 255)
        ..b = (luminance + (blue - luminance) * saturation - 128 * (contrast - 1) + 128 - warmth)
            .clamp(0, 255);
    }

    if (watermark) {
      final top = (decoded.height - 30).clamp(0, decoded.height - 1);
      img.fillRect(
        decoded,
        x1: 0,
        y1: top,
        x2: decoded.width - 1,
        y2: decoded.height - 1,
        color: img.ColorRgba8(0, 0, 0, 155),
      );
      Map<String, IfdTag> metadata = <String, IfdTag>{};
      try {
        metadata = await readExifFromBytes(metadataBytes);
      } catch (_) {}
      String value(String key) => metadata[key]?.printable ?? '—';
      String device = 'Android';
      try {
        final info = await DeviceInfoPlugin().androidInfo;
        device = info.model;
      } catch (_) {}
      final stamp = 'cam.eo | $device | ${focalLengthMm}mm | ISO ${value("EXIF ISOSpeedRatings")} | ${value("EXIF ExposureTime")}s | f/${value("EXIF FNumber")} | ${DateTime.now().toIso8601String().substring(0, 16)}';
      img.drawString(
        decoded,
        stamp,
        font: img.arial14,
        x: 12,
        y: mathMin(top + 8, decoded.height - 15),
        color: img.ColorRgb8(255, 255, 255),
      );
    }

    final output = File('${source.parent.path}/processed_${DateTime.now().microsecondsSinceEpoch}.jpg');
    await output.writeAsBytes(img.encodeJpg(decoded, quality: 94), flush: true);
    return output;
  }

  int mathMin(int a, int b) => a < b ? a : b;
}
