import 'dart:io';

import 'package:path_provider/path_provider.dart';

class GalleryRepository {
  Future<List<File>> listMedia() async {
    final root = await getApplicationDocumentsDirectory();
    final directory = Directory('${root.path}/cam_eo_media');
    if (!await directory.exists()) return <File>[];
    final files = await directory
        .list(followLinks: false)
        .where((entity) => entity is File)
        .cast<File>()
        .toList();
    files.removeWhere((file) {
      final name = file.path.toLowerCase();
      return !(name.endsWith('.jpg') ||
          name.endsWith('.jpeg') ||
          name.endsWith('.png') ||
          name.endsWith('.mp4') || name.endsWith('.dng'));
    });
    files.sort((a, b) => b.lastModifiedSync().compareTo(a.lastModifiedSync()));
    return files;
  }

  Future<void> delete(File file) async {
    if (await file.exists()) await file.delete();
  }
}
