import 'dart:io';

import 'package:image/image.dart' as img;

class DocumentProcessor {
  Future<File> process(File source) async {
    final decoded = img.decodeImage(await source.readAsBytes());
    if (decoded == null) return source;
    for (final pixel in decoded) {
      final luminance = pixel.r * 0.299 + pixel.g * 0.587 + pixel.b * 0.114;
      final enhanced = ((luminance - 128) * 1.55 + 128).round().clamp(0, 255);
      pixel
        ..r = enhanced
        ..g = enhanced
        ..b = enhanced;
    }
    final output = File('${source.parent.path}/document_${DateTime.now().microsecondsSinceEpoch}.jpg');
    await output.writeAsBytes(img.encodeJpg(decoded, quality: 95), flush: true);
    return output;
  }
}
