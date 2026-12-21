import 'dart:io';
import 'dart:math' as math;

import 'package:google_mlkit_face_detection/google_mlkit_face_detection.dart';
import 'package:image/image.dart' as img;

class PortraitProcessor {
  Future<File> process(File source, {required double aperture}) async {
    final detector = FaceDetector(
      options: FaceDetectorOptions(
        performanceMode: FaceDetectorMode.accurate,
        enableLandmarks: false,
        enableContours: false,
        enableClassification: false,
      ),
    );
    try {
      final faces = await detector.processImage(InputImage.fromFilePath(source.path));
      if (faces.isEmpty) return source;

      var original = img.decodeImage(await source.readAsBytes());
      if (original == null) return source;
      final sourceWidth = original.width;
      final sourceHeight = original.height;
      final scale = math.min(1.0, 2560 / math.max(sourceWidth, sourceHeight));
      if (scale < 1) {
        original = img.copyResize(
          original,
          width: (sourceWidth * scale).round(),
          height: (sourceHeight * scale).round(),
        );
      }
      final coordinateScaleX = original.width / sourceWidth;
      final coordinateScaleY = original.height / sourceHeight;
      final blurRadius = ((16 - aperture) / 14.6 * 22 + 2).round().clamp(2, 24);
      final blurred = img.gaussianBlur(original, radius: blurRadius);
      final face = faces.reduce((a, b) =>
          a.boundingBox.width * a.boundingBox.height >= b.boundingBox.width * b.boundingBox.height ? a : b);
      final bounds = face.boundingBox;
      final centerX = bounds.center.dx * coordinateScaleX;
      final centerY = (bounds.center.dy + bounds.height * 0.48) * coordinateScaleY;
      final radiusX = bounds.width * coordinateScaleX * 1.75;
      final radiusY = bounds.height * coordinateScaleY * 2.25;

      for (var y = 0; y < original.height; y++) {
        for (var x = 0; x < original.width; x++) {
          final dx = (x - centerX) / radiusX;
          final dy = (y - centerY) / radiusY;
          final distance = dx * dx + dy * dy;
          if (distance >= 1.35) continue;
          final sharpWeight = ((1.35 - distance) / 0.35).clamp(0.0, 1.0);
          final foreground = original.getPixel(x, y);
          final background = blurred.getPixel(x, y);
          foreground
            ..r = (foreground.r * sharpWeight + background.r * (1 - sharpWeight)).round()
            ..g = (foreground.g * sharpWeight + background.g * (1 - sharpWeight)).round()
            ..b = (foreground.b * sharpWeight + background.b * (1 - sharpWeight)).round();
        }
      }

      final output = File('${source.parent.path}/portrait_${DateTime.now().microsecondsSinceEpoch}.jpg');
      await output.writeAsBytes(img.encodeJpg(original, quality: 94), flush: true);
      return output;
    } finally {
      await detector.close();
    }
  }
}
