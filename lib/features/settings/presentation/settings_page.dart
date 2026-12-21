import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/constants/app_constants.dart';
import '../../camera/presentation/camera_providers.dart';
import '../data/settings_controller.dart';

class SettingsPage extends ConsumerWidget {
  const SettingsPage({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final settings = ref.watch(settingsControllerProvider);
    final controller = ref.read(settingsControllerProvider.notifier);
    final camera = ref.read(cameraEngineProvider);
    return Scaffold(
      appBar: AppBar(title: const Text('Settings')),
      body: ListView(
        children: [
          const _SectionTitle('PHOTO & VIDEO'),
          ListTile(
            title: const Text('Aspect ratio'),
            subtitle: Text(settings.aspectRatio),
            trailing: DropdownButton<String>(
              value: settings.aspectRatio,
              underline: const SizedBox.shrink(),
              items: const <String>['4:3', '16:9', '1:1']
                  .map((value) => DropdownMenuItem(value: value, child: Text(value)))
                  .toList(),
              onChanged: (value) {
                if (value != null) controller.update(aspectRatio: value);
              },
            ),
          ),
          ListTile(
            title: const Text('Capture resolution'),
            subtitle: const Text('Maximum uses the highest size exposed by the camera'),
            trailing: DropdownButton<String>(
              value: settings.resolution,
              underline: const SizedBox.shrink(),
              items: const <String>['Maximum', '4K', '1080p', '720p']
                  .map((value) => DropdownMenuItem(value: value, child: Text(value)))
                  .toList(),
              onChanged: (value) async {
                if (value != null) {
                  await controller.update(resolution: value);
                  await camera.setResolution(value);
                }
              },
            ),
          ),
          const Divider(height: 1),
          const _SectionTitle('CAPTURE'),
          SwitchListTile(
            title: const Text('Geotag photos'),
            value: settings.geotag,
            onChanged: (value) {
              camera.geotagEnabled = value;
              controller.update(geotag: value);
            },
          ),
          SwitchListTile(
            title: const Text('Mirror front camera'),
            value: settings.mirrorFrontCamera,
            onChanged: (value) {
              camera.mirrorFrontCamera = value;
              controller.update(mirrorFrontCamera: value);
            },
          ),
          SwitchListTile(
            title: const Text('Shutter sound'),
            value: settings.shutterSound,
            onChanged: (value) {
              camera.shutterSoundEnabled = value;
              controller.update(shutterSound: value);
            },
          ),
          SwitchListTile(
            title: const Text('cam.eo watermark'),
            value: settings.watermark,
            onChanged: (value) {
              camera.watermarkEnabled = value;
              controller.update(watermark: value);
            },
          ),
          const Divider(height: 1),
          const _SectionTitle('VIEWFINDER'),
          SwitchListTile(
            title: const Text('Rule-of-thirds grid'),
            value: settings.grid,
            onChanged: (value) {
              camera.gridEnabled = value;
              controller.update(grid: value);
            },
          ),
          SwitchListTile(
            title: const Text('Level indicator'),
            value: settings.level,
            onChanged: (value) {
              camera.levelEnabled = value;
              controller.update(level: value);
            },
          ),
          const Padding(
            padding: EdgeInsets.all(20),
            child: Text(
              'Some settings depend on Android camera hardware and vendor support. Unsupported features remain inactive rather than being presented as working camera controls.',
              style: TextStyle(color: AppConstants.muted, fontSize: 11),
            ),
          ),
        ],
      ),
    );
  }
}

class _SectionTitle extends StatelessWidget {
  const _SectionTitle(this.title);
  final String title;

  @override
  Widget build(BuildContext context) => Padding(
        padding: const EdgeInsets.fromLTRB(18, 22, 18, 8),
        child: Text(
          title,
          style: const TextStyle(
            color: AppConstants.accent,
            fontSize: 10,
            letterSpacing: 1.8,
            fontWeight: FontWeight.w600,
          ),
        ),
      );
}
