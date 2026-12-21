import 'dart:io';

import 'package:image/image.dart' as img;

import '../domain/camera_look.dart';

class CaptureImageProcessor {
  Future<File> process(
    File source, {
    required CameraLook look,
    required bool watermark,
    required int focalLengthMm,
  }) async {
    final bytes = await source.readAsBytes();
    final decoded = img.decodeImage(bytes);
    if (decoded == null) return source;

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
      final stamp = 'cam.eo  |  ${focalLengthMm}mm  |  ${DateTime.now().toIso8601String().substring(0, 16)}';
      img.drawString(
        decoded,
        img.arial14,
        12,
        mathMin(top + 8, decoded.height - 15),
        stamp,
        color: img.ColorRgb8(255, 255, 255),
      );
    }

    final output = File('${source.parent.path}/processed_${DateTime.now().microsecondsSinceEpoch}.jpg');
    await output.writeAsBytes(img.encodeJpg(decoded, quality: 94), flush: true);
    return output;
  }

  int mathMin(int a, int b) => a < b ? a : b;
}
