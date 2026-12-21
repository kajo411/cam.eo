import 'dart:io';

import 'package:exif/exif.dart';
import 'package:flutter/material.dart';
import 'package:share_plus/share_plus.dart';
import 'package:video_player/video_player.dart';

import '../../../core/constants/app_constants.dart';
import '../data/gallery_repository.dart';

class GalleryPage extends StatefulWidget {
  const GalleryPage({super.key});

  @override
  State<GalleryPage> createState() => _GalleryPageState();
}

class _GalleryPageState extends State<GalleryPage> {
  final GalleryRepository _repository = GalleryRepository();
  List<File> _files = <File>[];
  bool _loading = true;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    final files = await _repository.listMedia();
    if (!mounted) return;
    setState(() {
      _files = files;
      _loading = false;
    });
  }

  Future<void> _open(File file) async {
    await Navigator.of(context).push(
      MaterialPageRoute<void>(
        builder: (_) => _MediaDetailPage(file: file, onDelete: () async {
          await _repository.delete(file);
          if (mounted) Navigator.pop(context);
          await _load();
        }),
      ),
    );
    await _load();
  }

  @override
  Widget build(BuildContext context) => Scaffold(
        appBar: AppBar(
          title: const Text('Gallery'),
          actions: [IconButton(onPressed: _load, icon: const Icon(Icons.refresh))],
        ),
        body: _loading
            ? const Center(child: CircularProgressIndicator(color: AppConstants.accent))
            : _files.isEmpty
                ? const Center(
                    child: Text('Your cam.eo captures will appear here.',
                        style: TextStyle(color: Colors.white54)),
                  )
                : GridView.builder(
                    padding: const EdgeInsets.all(3),
                    gridDelegate: const SliverGridDelegateWithFixedCrossAxisCount(
                      crossAxisCount: 3,
                      crossAxisSpacing: 3,
                      mainAxisSpacing: 3,
                    ),
                    itemCount: _files.length,
                    itemBuilder: (context, index) {
                      final file = _files[index];
                      final video = file.path.toLowerCase().endsWith('.mp4');
                      final raw = file.path.toLowerCase().endsWith('.dng');
                      return GestureDetector(
                        onTap: () => _open(file),
                        child: Stack(
                          fit: StackFit.expand,
                          children: [
                            if (video || raw)
                              ColoredBox(
                                color: const Color(0xFF202020),
                                child: Icon(raw ? Icons.raw_on : Icons.play_circle_outline, size: 38),
                              )
                            else
                              Image.file(file, fit: BoxFit.cover),
                            if (video || raw)
                              Align(
                                alignment: Alignment.bottomRight,
                                child: Padding(
                                  padding: EdgeInsets.all(6),
                                  child: Icon(raw ? Icons.raw_on : Icons.videocam, size: 17),
                                ),
                              ),
                          ],
                        ),
                      );
                    },
                  ),
      );
}

class _MediaDetailPage extends StatefulWidget {
  const _MediaDetailPage({required this.file, required this.onDelete});
  final File file;
  final Future<void> Function() onDelete;

  @override
  State<_MediaDetailPage> createState() => _MediaDetailPageState();
}

class _MediaDetailPageState extends State<_MediaDetailPage> {
  Map<String, IfdTag> _metadata = <String, IfdTag>{};
  bool _metadataLoaded = false;
  VideoPlayerController? _videoController;

  @override
  void initState() {
    super.initState();
    _readMetadata();
    if (widget.file.path.toLowerCase().endsWith('.mp4')) {
      _videoController = VideoPlayerController.file(widget.file)
        ..initialize().then((_) {
          if (mounted) setState(() {});
        });
    }
  }

  @override
  void dispose() {
    _videoController?.dispose();
    super.dispose();
  }

  Future<void> _readMetadata() async {
    if (widget.file.path.toLowerCase().endsWith('.mp4')) {
      if (mounted) setState(() => _metadataLoaded = true);
      return;
    }
    try {
      final bytes = await widget.file.readAsBytes();
      final metadata = await readExifFromBytes(bytes);
      if (mounted) setState(() {
        _metadata = metadata;
        _metadataLoaded = true;
      });
    } catch (_) {
      if (mounted) setState(() => _metadataLoaded = true);
    }
  }

  @override
  Widget build(BuildContext context) {
    final isVideo = widget.file.path.toLowerCase().endsWith('.mp4');
    final isRaw = widget.file.path.toLowerCase().endsWith('.dng');
    final exifLines = _metadata.entries
        .where((entry) => <String>[
              'EXIF DateTimeOriginal',
              'EXIF ExposureTime',
              'EXIF FNumber',
              'EXIF ISOSpeedRatings',
              'EXIF FocalLength',
            ].contains(entry.key))
        .map((entry) => '${entry.key.replaceFirst('EXIF ', '')}: ${entry.value}')
        .join('  ·  ');
    return Scaffold(
      appBar: AppBar(
        actions: [
          IconButton(
            tooltip: 'Share',
            onPressed: () => SharePlus.instance.share(
              ShareParams(files: <XFile>[XFile(widget.file.path)]),
            ),
            icon: const Icon(Icons.share_outlined),
          ),
          IconButton(
            tooltip: 'Delete',
            onPressed: () => _confirmDelete(context),
            icon: const Icon(Icons.delete_outline),
          ),
        ],
      ),
      body: Column(
        children: [
          Expanded(
            child: Center(
              child: isVideo
                  ? _buildVideoPlayer()
                  : isRaw
                      ? const Icon(Icons.raw_on, size: 82, color: Colors.white54)
                      : InteractiveViewer(
                      minScale: 1,
                      maxScale: 5,
                      child: Image.file(widget.file, fit: BoxFit.contain),
                    ),
            ),
          ),
          Container(
            width: double.infinity,
            color: AppConstants.panel,
            padding: const EdgeInsets.all(16),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(widget.file.uri.pathSegments.last, style: const TextStyle(fontSize: 12)),
                const SizedBox(height: 6),
                Text(
                  '${(widget.file.lengthSync() / 1024).toStringAsFixed(1)} KB · ${widget.file.lastModifiedSync()}',
                  style: const TextStyle(color: Colors.white54, fontSize: 11),
                ),
                if (_metadataLoaded && exifLines.isNotEmpty) ...[
                  const SizedBox(height: 8),
                  Text(exifLines, style: const TextStyle(fontSize: 10, color: Colors.white60)),
                ],
              ],
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildVideoPlayer() {
    final player = _videoController;
    if (player == null || !player.value.isInitialized) {
      return const CircularProgressIndicator(color: AppConstants.accent);
    }
    return AspectRatio(
      aspectRatio: player.value.aspectRatio,
      child: Stack(
        alignment: Alignment.center,
        children: [
          VideoPlayer(player),
          IconButton.filledTonal(
            onPressed: () {
              setState(() {
                if (player.value.isPlaying) {
                  player.pause();
                } else {
                  player.play();
                }
              });
            },
            icon: Icon(player.value.isPlaying ? Icons.pause : Icons.play_arrow),
          ),
        ],
      ),
    );
  }

  Future<void> _confirmDelete(BuildContext context) async {
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text('Delete capture?'),
        content: const Text('This removes the cam.eo copy of this file.'),
        actions: [
          TextButton(onPressed: () => Navigator.pop(context, false), child: const Text('CANCEL')),
          TextButton(onPressed: () => Navigator.pop(context, true), child: const Text('DELETE')),
        ],
      ),
    );
    if (confirmed == true) await widget.onDelete();
  }
}
