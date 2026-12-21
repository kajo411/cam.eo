import 'dart:async';
import 'dart:math' as math;
import 'dart:ui' show ImageFilter;

import 'package:camera/camera.dart';
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:sensors_plus/sensors_plus.dart';

import '../../../core/constants/app_constants.dart';
import '../../gallery/presentation/gallery_page.dart';
import '../../settings/data/settings_controller.dart';
import '../../settings/presentation/settings_page.dart';
import '../data/camera_engine.dart';
import '../domain/camera_look.dart';
import '../domain/camera_mode.dart';
import 'camera_providers.dart';
import 'widgets/camera_mode_carousel.dart';
import 'widgets/camera_overlays.dart';
import 'widgets/pro_controls_panel.dart';
import 'widgets/portrait_aperture_control.dart';
import 'widgets/camera_top_bar.dart';
import 'widgets/shutter_button.dart';
import 'widgets/zoom_selector.dart';

class CameraPage extends ConsumerStatefulWidget {
  const CameraPage({super.key});

  @override
  ConsumerState<CameraPage> createState() => _CameraPageState();
}

class _CameraPageState extends ConsumerState<CameraPage>
    with WidgetsBindingObserver {
  Offset? _reticle;
  StreamSubscription<AccelerometerEvent>? _accelerometerSubscription;
  double _levelAngle = 0;
  double _zoomAtScaleStart = 1;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
    Future<void>.microtask(() async {
      final settingsController = ref.read(settingsControllerProvider.notifier);
      await settingsController.load();
      final settings = ref.read(settingsControllerProvider);
      final engine = ref.read(cameraEngineProvider);
      engine.gridEnabled = settings.grid;
      engine.levelEnabled = settings.level;
      engine.watermarkEnabled = settings.watermark;
      engine.geotagEnabled = settings.geotag;
      engine.mirrorFrontCamera = settings.mirrorFrontCamera;
      engine.shutterSoundEnabled = settings.shutterSound;
      await engine.initialize();
      await engine.setResolution(settings.resolution);
    });
    _accelerometerSubscription = accelerometerEventStream().listen(
      (event) {
        if (!mounted) return;
        setState(() => _levelAngle = math.atan2(event.x, event.y));
      },
      onError: (_) {},
    );
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    unawaited(ref.read(cameraEngineProvider).onLifecycleChanged(state));
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    unawaited(_accelerometerSubscription?.cancel());
    super.dispose();
  }

  Future<void> _openGallery() async {
    await Navigator.of(context).push(
      MaterialPageRoute<void>(builder: (_) => const GalleryPage()),
    );
  }

  Future<void> _openSettings() async {
    await Navigator.of(context).push(
      MaterialPageRoute<void>(builder: (_) => const SettingsPage()),
    );
  }

  void _showError(CameraEngine engine) {
    final message = engine.error;
    if (message == null || !mounted) return;
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (!mounted || engine.error != message) return;
      ScaffoldMessenger.of(context)
        ..hideCurrentSnackBar()
        ..showSnackBar(SnackBar(
          content: Text(message),
          duration: const Duration(seconds: 3),
          action: SnackBarAction(label: 'DISMISS', onPressed: engine.clearError),
        ));
      engine.clearError();
    });
  }

  @override
  Widget build(BuildContext context) {
    final engine = ref.watch(cameraEngineProvider);
    _showError(engine);
    final settings = ref.watch(settingsControllerProvider);
    final controller = engine.controller;
    final ready = engine.ready;

    return Scaffold(
      backgroundColor: Colors.black,
      body: SafeArea(
        child: Column(
          children: [
            CameraTopBar(
              flash: engine.flash,
              gridEnabled: engine.gridEnabled,
              levelEnabled: engine.levelEnabled,
              histogramEnabled: engine.histogramEnabled,
              timerSeconds: engine.timerSeconds,
              onFlash: () => engine.setFlash(
                engine.flash == FlashMode.off ? FlashMode.auto : FlashMode.off,
              ),
              onGrid: () {
                final value = !engine.gridEnabled;
                setState(() => engine.gridEnabled = value);
                ref.read(settingsControllerProvider.notifier).update(grid: value);
              },
              onLevel: () {
                final value = !engine.levelEnabled;
                setState(() => engine.levelEnabled = value);
                ref.read(settingsControllerProvider.notifier).update(level: value);
              },
              onHistogram: () => engine.setHistogramEnabled(!engine.histogramEnabled),
              onTimer: () => _chooseTimer(engine),
              onSettings: _openSettings,
            ),
            Expanded(
              child: Stack(
                fit: StackFit.expand,
                children: [
                  AnimatedSwitcher(
                    duration: const Duration(milliseconds: 380),
                    switchInCurve: Curves.easeOutCubic,
                    switchOutCurve: Curves.easeInCubic,
                    transitionBuilder: (child, animation) {
                      final blur = Tween<double>(begin: 12, end: 0).animate(
                        CurvedAnimation(parent: animation, curve: Curves.easeOut),
                      );
                      return AnimatedBuilder(
                        animation: blur,
                        child: child,
                        builder: (context, child) => Opacity(
                          opacity: animation.value,
                          child: ImageFiltered(
                            imageFilter: ImageFilter.blur(sigmaX: blur.value, sigmaY: blur.value),
                            child: child!,
                          ),
                        ),
                      );
                    },
                    child: ready && engine.mode == CameraMode.pro && engine.proTextureId != null
                        ? KeyedSubtree(
                            key: ValueKey<String>('pro-${engine.proTextureId}'),
                            child: _buildProPreview(engine.proTextureId!),
                          )
                        : ready && controller != null
                            ? KeyedSubtree(
                                key: ValueKey<String>('${engine.mode}-${engine.isFrontCamera}'),
                                child: _buildPreview(engine, controller, settings.aspectRatio),
                              )
                            : _buildUnavailable(engine),
                  ),
                  if (engine.gridEnabled && ready)
                    const IgnorePointer(child: CustomPaint(painter: GridPainter())),
                  if (engine.levelEnabled && ready)
                    IgnorePointer(child: LevelIndicator(angle: _levelAngle)),
                  if (engine.histogramEnabled && ready)
                    Positioned(right: 14, top: 18, child: HistogramOverlay(values: engine.histogramValues)),
                  if (engine.mode == CameraMode.document && ready)
                    const IgnorePointer(child: DocumentFrameOverlay()),
                  if (ready && engine.mode != CameraMode.pro)
                    Positioned(
                      left: 6,
                      top: 0,
                      bottom: 0,
                      child: Center(
                        child: ExposureRail(
                          value: engine.exposure,
                          minimum: engine.minExposure,
                          maximum: engine.maxExposure,
                          onChanged: engine.setExposure,
                        ),
                      ),
                    ),
                  if (_reticle != null && ready)
                    Positioned(
                      left: _reticle!.dx - 26,
                      top: _reticle!.dy - 26,
                      child: const FocusReticle(),
                    ),
                  if (engine.countdown > 0)
                    Center(
                      child: Text(
                        '${engine.countdown}',
                        style: const TextStyle(
                          fontSize: 88,
                          fontWeight: FontWeight.w200,
                          color: Colors.white,
                        ),
                      ),
                    ),
                  if (!ready && engine.initializing)
                    const Center(child: CircularProgressIndicator(color: AppConstants.accent)),
                  if (!ready && engine.permissionDenied)
                    _PermissionNotice(onRetry: engine.restoreCamera),
                  if (engine.mode == CameraMode.pro && ready)
                    const Positioned(
                      left: 14,
                      right: 14,
                      bottom: 12,
                      child: ProModeNotice(),
                    ),
                ],
              ),
            ),
            if (ready && engine.mode == CameraMode.portrait)
              PortraitApertureControl(engine: engine),
            if (ready && engine.mode == CameraMode.pro)
              ProControlsPanel(engine: engine),
            if (ready && engine.mode != CameraMode.pro) ...[
              _LookSelector(
                selected: engine.look,
                onChanged: (value) => setState(() => engine.look = value),
              ),
              ZoomSelector(
                zoom: engine.zoom,
                minZoom: engine.minZoom,
                maxZoom: engine.maxZoom,
                focalLength: engine.focalLength,
                onZoom: engine.setZoom,
                onFocalLength: engine.setFocalLength,
              ),
            ],
            if (ready)
              CameraModeCarousel(selected: engine.mode, onSelected: engine.setMode),
            ShutterButton(
              mode: engine.mode,
              recording: engine.recording,
              paused: engine.recordingPaused,
              busy: engine.busy,
              latestMediaPath: engine.latestMediaPath,
              onCapture: engine.recording ? engine.stopRecording : engine.capture,
              onPause: engine.toggleRecordingPause,
              onGallery: _openGallery,
              onSwitchCamera: engine.switchCamera,
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildProPreview(int textureId) => Center(
        child: AspectRatio(
          aspectRatio: 4 / 3,
          child: Texture(textureId: textureId),
        ),
      );

  Widget _buildPreview(CameraEngine engine, CameraController controller, String ratio) {
    final aspect = switch (ratio) {
      '16:9' => 9 / 16,
      '1:1' => 1.0,
      _ => 3 / 4,
    };
    return LayoutBuilder(
      builder: (context, constraints) => GestureDetector(
        behavior: HitTestBehavior.opaque,
        onScaleStart: (_) => _zoomAtScaleStart = engine.zoom,
        onScaleUpdate: (details) {
          if ((details.scale - 1).abs() > 0.015) {
            engine.setZoom(_zoomAtScaleStart * details.scale);
          }
        },
        onTapDown: (details) {
          final point = Offset(
            details.localPosition.dx / constraints.maxWidth,
            details.localPosition.dy / constraints.maxHeight,
          );
          engine.focusAt(point);
          setState(() => _reticle = details.localPosition);
          Future<void>.delayed(const Duration(seconds: 2), () {
            if (mounted) setState(() => _reticle = null);
          });
        },
        child: Center(
          child: AspectRatio(
            aspectRatio: aspect,
            child: ClipRect(
              child: ColorFiltered(
                colorFilter: engine.look.filter,
                child: CameraPreview(controller),
              ),
            ),
          ),
        ),
      ),
    );
  }

  Widget _buildUnavailable(CameraEngine engine) => Container(
        color: const Color(0xFF080808),
        alignment: Alignment.center,
        padding: const EdgeInsets.all(28),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            const Icon(Icons.camera_alt_outlined, size: 46, color: Colors.white54),
            const SizedBox(height: 16),
            Text(engine.error ?? 'Preparing camera', textAlign: TextAlign.center,
                style: const TextStyle(color: Colors.white70)),
            const SizedBox(height: 16),
            if (!engine.initializing)
              OutlinedButton(onPressed: engine.restoreCamera, child: const Text('TRY AGAIN')),
          ],
        ),
      );

  Future<void> _chooseTimer(CameraEngine engine) async {
    final selected = await showModalBottomSheet<int>(
      context: context,
      backgroundColor: AppConstants.panel,
      builder: (context) => SafeArea(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            const ListTile(title: Text('SELF TIMER')),
            for (final seconds in <int>[0, 3, 5, 10])
              ListTile(
                title: Text(seconds == 0 ? 'Off' : '$seconds seconds'),
                trailing: engine.timerSeconds == seconds
                    ? const Icon(Icons.check, color: AppConstants.accent)
                    : null,
                onTap: () => Navigator.pop(context, seconds),
              ),
          ],
        ),
      ),
    );
    if (selected != null) await engine.setTimer(selected);
  }
}

class _PermissionNotice extends StatelessWidget {
  const _PermissionNotice({required this.onRetry});
  final VoidCallback onRetry;

  @override
  Widget build(BuildContext context) => Center(
        child: Padding(
          padding: const EdgeInsets.all(26),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              const Icon(Icons.no_photography_outlined, size: 42),
              const SizedBox(height: 12),
              const Text('Allow camera access to start shooting.', textAlign: TextAlign.center),
              const SizedBox(height: 14),
              FilledButton(onPressed: onRetry, child: const Text('GRANT ACCESS')),
            ],
          ),
        ),
      );
}

class _LookSelector extends StatelessWidget {
  const _LookSelector({required this.selected, required this.onChanged});
  final CameraLook selected;
  final ValueChanged<CameraLook> onChanged;

  @override
  Widget build(BuildContext context) => Padding(
        padding: const EdgeInsets.only(top: 8, bottom: 2),
        child: Row(
          mainAxisAlignment: MainAxisAlignment.center,
          children: CameraLook.values.map((look) {
            final active = selected == look;
            return TextButton(
              onPressed: () => onChanged(look),
              child: Text(
                look.label,
                style: TextStyle(
                  color: active ? AppConstants.accent : Colors.white54,
                  fontSize: 10,
                  letterSpacing: 1.4,
                  fontWeight: active ? FontWeight.w600 : FontWeight.w300,
                ),
              ),
            );
          }).toList(),
        ),
      );
}

class ProModeNotice extends StatelessWidget {
  const ProModeNotice({super.key});

  @override
  Widget build(BuildContext context) => DecoratedBox(
        decoration: BoxDecoration(
          color: Colors.black.withValues(alpha: 0.72),
          borderRadius: BorderRadius.circular(10),
        ),
        child: const Padding(
          padding: EdgeInsets.all(12),
          child: Text(
            'PRO · Camera2 capability data is available. Manual sensor controls and DNG capture require a dedicated native capture session.',
            textAlign: TextAlign.center,
            style: TextStyle(fontSize: 11, color: Colors.white70),
          ),
        ),
      );
}
