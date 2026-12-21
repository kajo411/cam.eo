import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:shared_preferences/shared_preferences.dart';

class CameraSettings {
  const CameraSettings({
    this.aspectRatio = '4:3',
    this.resolution = 'Maximum',
    this.geotag = false,
    this.mirrorFrontCamera = true,
    this.shutterSound = true,
    this.watermark = true,
    this.grid = false,
    this.level = false,
  });

  final String aspectRatio;
  final String resolution;
  final bool geotag;
  final bool mirrorFrontCamera;
  final bool shutterSound;
  final bool watermark;
  final bool grid;
  final bool level;

  CameraSettings copyWith({
    String? aspectRatio,
    String? resolution,
    bool? geotag,
    bool? mirrorFrontCamera,
    bool? shutterSound,
    bool? watermark,
    bool? grid,
    bool? level,
  }) =>
      CameraSettings(
        aspectRatio: aspectRatio ?? this.aspectRatio,
        resolution: resolution ?? this.resolution,
        geotag: geotag ?? this.geotag,
        mirrorFrontCamera: mirrorFrontCamera ?? this.mirrorFrontCamera,
        shutterSound: shutterSound ?? this.shutterSound,
        watermark: watermark ?? this.watermark,
        grid: grid ?? this.grid,
        level: level ?? this.level,
      );
}

class SettingsController extends StateNotifier<CameraSettings> {
  SettingsController() : super(const CameraSettings()) {
    load();
  }

  Future<void> load() async {
    try {
      final prefs = await SharedPreferences.getInstance();
      state = CameraSettings(
      aspectRatio: prefs.getString('aspectRatio') ?? '4:3',
      resolution: prefs.getString('resolution') ?? 'Maximum',
      geotag: prefs.getBool('geotag') ?? false,
      mirrorFrontCamera: prefs.getBool('mirrorFrontCamera') ?? true,
      shutterSound: prefs.getBool('shutterSound') ?? true,
      watermark: prefs.getBool('watermark') ?? true,
      grid: prefs.getBool('grid') ?? false,
        level: prefs.getBool('level') ?? false,
      );
    } catch (_) {
      state = const CameraSettings();
    }
  }

  Future<void> update({
    String? aspectRatio,
    String? resolution,
    bool? geotag,
    bool? mirrorFrontCamera,
    bool? shutterSound,
    bool? watermark,
    bool? grid,
    bool? level,
  }) async {
    state = state.copyWith(
      aspectRatio: aspectRatio,
      resolution: resolution,
      geotag: geotag,
      mirrorFrontCamera: mirrorFrontCamera,
      shutterSound: shutterSound,
      watermark: watermark,
      grid: grid,
      level: level,
    );
    final prefs = await SharedPreferences.getInstance();
    if (aspectRatio != null) await prefs.setString('aspectRatio', aspectRatio);
    if (resolution != null) await prefs.setString('resolution', resolution);
    if (geotag != null) await prefs.setBool('geotag', geotag);
    if (mirrorFrontCamera != null) await prefs.setBool('mirrorFrontCamera', mirrorFrontCamera);
    if (shutterSound != null) await prefs.setBool('shutterSound', shutterSound);
    if (watermark != null) await prefs.setBool('watermark', watermark);
    if (grid != null) await prefs.setBool('grid', grid);
    if (level != null) await prefs.setBool('level', level);
  }
}

final settingsControllerProvider =
    StateNotifierProvider<SettingsController, CameraSettings>(
  (ref) => SettingsController(),
);
