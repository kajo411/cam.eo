import 'dart:io';
import 'dart:math' as math;

import 'package:image/image.dart' as img;
import 'package:path_provider/path_provider.dart';

class NightFusionProcessor {
  Future<File> merge(List<File> frames) async {
    if (frames.isEmpty) throw ArgumentError('At least one night frame is required.');
    if (frames.length == 1) return frames.first;

    var firstDecoded = img.decodeImage(await frames.first.readAsBytes());
    if (firstDecoded == null) throw StateError('Night frame could not be decoded.');
    final scale = math.min(1.0, 2560 / math.max(firstDecoded.width, firstDecoded.height));
    final width = (firstDecoded.width * scale).round();
    final height = (firstDecoded.height * scale).round();
    final resized = <img.Image>[];

    img.Image resize(img.Image image) {
      if (image.width == width && image.height == height) return image;
      return img.copyResize(image, width: width, height: height);
    }

    firstDecoded = resize(firstDecoded);
    resized.add(firstDecoded);
    for (final file in frames.skip(1)) {
      final decoded = img.decodeImage(await file.readAsBytes());
      if (decoded != null) resized.add(resize(decoded));
    }
    if (resized.length == 1) return frames.first;

    final merged = resized[resized.length ~/ 2];
    final first = resized.first;
    final last = resized.last;
    for (var y = 0; y < height; y++) {
      for (var x = 0; x < width; x++) {
        final a = first.getPixel(x, y);
        final b = merged.getPixel(x, y);
        final c = last.getPixel(x, y);
        b
          ..r = (b.r * 0.60 + a.r * 0.20 + c.r * 0.20).round()
          ..g = (b.g * 0.60 + a.g * 0.20 + c.g * 0.20).round()
          ..b = (b.b * 0.60 + a.b * 0.20 + c.b * 0.20).round();
      }
    }

    final directory = await getTemporaryDirectory();
    final output = File('${directory.path}/night_fusion_${DateTime.now().microsecondsSinceEpoch}.jpg');
    await output.writeAsBytes(img.encodeJpg(merged, quality: 94), flush: true);
    return output;
  }
}
