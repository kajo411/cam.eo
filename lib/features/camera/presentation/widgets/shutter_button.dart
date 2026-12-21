import 'dart:io';

import 'package:flutter/material.dart';

import '../../../../core/constants/app_constants.dart';
import '../../domain/camera_mode.dart';

class ShutterButton extends StatelessWidget {
  const ShutterButton({
    required this.mode,
    required this.recording,
    required this.paused,
    required this.busy,
    required this.latestMediaPath,
    required this.onCapture,
    required this.onPause,
    required this.onGallery,
    required this.onSwitchCamera,
    super.key,
  });

  final CameraMode mode;
  final bool recording;
  final bool paused;
  final bool busy;
  final String? latestMediaPath;
  final VoidCallback onCapture;
  final VoidCallback onPause;
  final VoidCallback onGallery;
  final VoidCallback onSwitchCamera;

  @override
  Widget build(BuildContext context) => Container(
        padding: const EdgeInsets.fromLTRB(26, 6, 26, 16),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            Row(
              mainAxisAlignment: MainAxisAlignment.spaceBetween,
              children: [
                _GalleryButton(path: latestMediaPath, onTap: onGallery),
                GestureDetector(
                  onTap: busy ? null : onCapture,
                  child: AnimatedContainer(
                    duration: const Duration(milliseconds: 180),
                    width: 76,
                    height: 76,
                    decoration: BoxDecoration(
                      shape: BoxShape.circle,
                      border: Border.all(color: Colors.white, width: 3),
                    ),
                    child: Center(
                      child: AnimatedContainer(
                        duration: const Duration(milliseconds: 180),
                        width: recording ? 28 : 62,
                        height: recording ? 28 : 62,
                        decoration: BoxDecoration(
                          color: recording ? const Color(0xFFE33A32) : Colors.white,
                          borderRadius: BorderRadius.circular(recording ? 7 : 40),
                        ),
                        child: busy
                            ? const Padding(
                                padding: EdgeInsets.all(17),
                                child: CircularProgressIndicator(
                                  strokeWidth: 2,
                                  color: Colors.black,
                                ),
                              )
                            : null,
                      ),
                    ),
                  ),
                ),
                IconButton(
                  tooltip: 'Switch camera',
                  onPressed: recording || busy ? null : onSwitchCamera,
                  icon: const Icon(Icons.cameraswitch_outlined, size: 30),
                ),
              ],
            ),
            if (recording)
              TextButton.icon(
                onPressed: onPause,
                icon: Icon(paused ? Icons.play_arrow : Icons.pause),
                label: Text(paused ? 'RESUME' : 'PAUSE'),
              )
            else
              const Padding(
                padding: EdgeInsets.only(top: 7),
                child: Text(
                  'cam.eo',
                  style: TextStyle(
                    fontSize: 9,
                    letterSpacing: 2.8,
                    color: Colors.white38,
                  ),
                ),
              ),
          ],
        ),
      );
}

class _GalleryButton extends StatelessWidget {
  const _GalleryButton({required this.path, required this.onTap});
  final String? path;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final file = path == null ? null : File(path!);
    final isRaw = path?.toLowerCase().endsWith('.dng') == true;
    return InkWell(
      onTap: onTap,
      borderRadius: BorderRadius.circular(10),
      child: Container(
        width: 54,
        height: 54,
        decoration: BoxDecoration(
          color: AppConstants.panel,
          borderRadius: BorderRadius.circular(10),
          border: Border.all(color: Colors.white24),
        ),
        clipBehavior: Clip.antiAlias,
        child: file != null && file.existsSync() && !isRaw
            ? Image.file(file, fit: BoxFit.cover)
            : Icon(isRaw ? Icons.raw_on : Icons.photo_library_outlined, color: Colors.white70),
      ),
    );
  }
}
