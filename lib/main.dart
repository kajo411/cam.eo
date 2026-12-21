import 'dart:async';

import 'package:camera/camera.dart';
import 'package:flutter/material.dart';

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  runApp(const CameoApp());
}

class CameoApp extends StatelessWidget {
  const CameoApp({super.key});

  @override
  Widget build(BuildContext context) => MaterialApp(
        title: 'cam.eo',
        debugShowCheckedModeBanner: false,
        theme: ThemeData(
          brightness: Brightness.dark,
          scaffoldBackgroundColor: Colors.black,
          colorScheme: const ColorScheme.dark(
            primary: Color(0xFFD8B56D),
            surface: Color(0xFF111111),
          ),
          useMaterial3: true,
        ),
        home: const CameraHomePage(),
      );
}

enum CaptureMode { photo, video }

class CameraHomePage extends StatefulWidget {
  const CameraHomePage({super.key});

  @override
  State<CameraHomePage> createState() => _CameraHomePageState();
}

class _CameraHomePageState extends State<CameraHomePage>
    with WidgetsBindingObserver {
  CameraController? _controller;
  List<CameraDescription> _cameras = [];
  int _cameraIndex = 0;
  CaptureMode _mode = CaptureMode.photo;
  bool _initializing = true;
  bool _recording = false;
  bool _busy = false;
  FlashMode _flashMode = FlashMode.off;
  double _zoom = 1;
  double _minZoom = 1;
  double _maxZoom = 1;
  String? _message;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
    unawaited(_initializeCamera());
  }

  Future<void> _initializeCamera() async {
    if (mounted) setState(() => _initializing = true);
    try {
      _cameras = await availableCameras();
      if (_cameras.isEmpty) {
        throw CameraException('NoCamera', 'No camera is available on this device.');
      }
      _cameraIndex = _cameraIndex.clamp(0, _cameras.length - 1).toInt();
      final previous = _controller;
      final next = CameraController(
        _cameras[_cameraIndex],
        ResolutionPreset.max,
        enableAudio: true,
        imageFormatGroup: ImageFormatGroup.jpeg,
      );
      _controller = next;
      await previous?.dispose();
      await next.initialize();
      _minZoom = await next.getMinZoomLevel();
      _maxZoom = await next.getMaxZoomLevel();
      _zoom = _minZoom;
      await next.setFlashMode(_flashMode);
      if (mounted) setState(() => _message = null);
    } on CameraException catch (error) {
      if (mounted) setState(() => _message = error.description ?? error.code);
    } catch (error) {
      if (mounted) setState(() => _message = error.toString());
    } finally {
      if (mounted) setState(() => _initializing = false);
    }
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    final controller = _controller;
    if (controller == null || !controller.value.isInitialized) return;
    if (state == AppLifecycleState.inactive || state == AppLifecycleState.paused) {
      unawaited(controller.dispose());
      _controller = null;
    } else if (state == AppLifecycleState.resumed) {
      unawaited(_initializeCamera());
    }
  }

  Future<void> _switchCamera() async {
    if (_busy || _recording || _cameras.length < 2) return;
    setState(() => _busy = true);
    _cameraIndex = (_cameraIndex + 1) % _cameras.length;
    await _initializeCamera();
    if (mounted) setState(() => _busy = false);
  }

  Future<void> _toggleFlash() async {
    final controller = _controller;
    if (controller == null || !controller.value.isInitialized) return;
    final next = _flashMode == FlashMode.off ? FlashMode.auto : FlashMode.off;
    try {
      await controller.setFlashMode(next);
      if (mounted) setState(() => _flashMode = next);
    } on CameraException catch (error) {
      _showMessage(error.description ?? 'Flash is unavailable');
    }
  }

  Future<void> _setZoom(double value) async {
    final controller = _controller;
    if (controller == null || !controller.value.isInitialized) return;
    final next = value.clamp(_minZoom, _maxZoom).toDouble();
    setState(() => _zoom = next);
    try {
      await controller.setZoomLevel(next);
    } on CameraException catch (error) {
      _showMessage(error.description ?? 'Zoom is unavailable');
    }
  }

  Future<void> _capture() async {
    final controller = _controller;
    if (controller == null || !controller.value.isInitialized || _busy) return;
    setState(() => _busy = true);
    try {
      if (_mode == CaptureMode.photo) {
        final file = await controller.takePicture();
        _showMessage('Photo captured: ${file.name}');
      } else if (_recording) {
        final file = await controller.stopVideoRecording();
        if (mounted) setState(() => _recording = false);
        _showMessage('Video captured: ${file.name}');
      } else {
        await controller.prepareForVideoRecording();
        await controller.startVideoRecording();
        if (mounted) setState(() => _recording = true);
      }
    } on CameraException catch (error) {
      _showMessage(error.description ?? error.code);
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  void _showMessage(String value) {
    if (!mounted) return;
    ScaffoldMessenger.of(context)
      ..hideCurrentSnackBar()
      ..showSnackBar(SnackBar(
        content: Text(value),
        duration: const Duration(seconds: 2),
      ));
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    unawaited(_controller?.dispose());
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final controller = _controller;
    final ready = controller != null && controller.value.isInitialized;
    return Scaffold(
      body: Stack(
        fit: StackFit.expand,
        children: [
          if (ready)
            _CameraPreview(controller: controller)
          else
            const ColoredBox(color: Color(0xFF080808)),
          SafeArea(
            child: Column(
              children: [
                _TopControls(
                  flashEnabled: _flashMode != FlashMode.off,
                  onFlash: _toggleFlash,
                  onSettings: () => _showMessage('Settings are coming in a later migration phase.'),
                ),
                const Spacer(),
                if (_message != null)
                  Padding(
                    padding: const EdgeInsets.all(24),
                    child: Text(_message!, textAlign: TextAlign.center),
                  )
                else if (_initializing)
                  const CircularProgressIndicator(color: Color(0xFFD8B56D)),
                if (ready) _ZoomSelector(
                  zoom: _zoom,
                  minZoom: _minZoom,
                  maxZoom: _maxZoom,
                  onChanged: _setZoom,
                ),
                const SizedBox(height: 24),
                _BottomControls(
                  mode: _mode,
                  recording: _recording,
                  busy: _busy,
                  canSwitch: _cameras.length > 1,
                  onModeChanged: (mode) {
                    if (!_recording) setState(() => _mode = mode);
                  },
                  onCapture: _capture,
                  onSwitch: _switchCamera,
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }
}

class _CameraPreview extends StatelessWidget {
  const _CameraPreview({required this.controller});
  final CameraController controller;

  @override
  Widget build(BuildContext context) {
    final size = controller.value.previewSize;
    if (size == null) return CameraPreview(controller);
    return ClipRect(
      child: FittedBox(
        fit: BoxFit.cover,
        child: SizedBox(
          width: size.height,
          height: size.width,
          child: CameraPreview(controller),
        ),
      ),
    );
  }
}

class _TopControls extends StatelessWidget {
  const _TopControls({
    required this.flashEnabled,
    required this.onFlash,
    required this.onSettings,
  });
  final bool flashEnabled;
  final VoidCallback onFlash;
  final VoidCallback onSettings;

  @override
  Widget build(BuildContext context) => Padding(
        padding: const EdgeInsets.fromLTRB(18, 10, 18, 0),
        child: Row(
          mainAxisAlignment: MainAxisAlignment.spaceBetween,
          children: [
            const Text('cam.eo', style: TextStyle(
              fontSize: 21, fontWeight: FontWeight.w600, letterSpacing: 1.2,
            )),
            Row(children: [
              IconButton(
                tooltip: 'Flash',
                onPressed: onFlash,
                icon: Icon(flashEnabled ? Icons.flash_auto : Icons.flash_off),
              ),
              IconButton(
                tooltip: 'Settings',
                onPressed: onSettings,
                icon: const Icon(Icons.tune_rounded),
              ),
            ]),
          ],
        ),
      );
}

class _ZoomSelector extends StatelessWidget {
  const _ZoomSelector({
    required this.zoom,
    required this.minZoom,
    required this.maxZoom,
    required this.onChanged,
  });
  final double zoom;
  final double minZoom;
  final double maxZoom;
  final ValueChanged<double> onChanged;

  @override
  Widget build(BuildContext context) {
    final stops = <double>{minZoom, 1.0, 2.0, 3.0, maxZoom}
        .where((value) => value >= minZoom && value <= maxZoom)
        .toList()
      ..sort();
    return Row(
      mainAxisAlignment: MainAxisAlignment.center,
      children: stops.map((stop) {
        final selected = (zoom - stop).abs() < 0.08;
        return Padding(
          padding: const EdgeInsets.symmetric(horizontal: 7),
          child: InkWell(
            borderRadius: BorderRadius.circular(24),
            onTap: () => onChanged(stop),
            child: Container(
              padding: const EdgeInsets.symmetric(horizontal: 13, vertical: 9),
              decoration: BoxDecoration(
                color: selected ? const Color(0xFFD8B56D) : Colors.black45,
                borderRadius: BorderRadius.circular(24),
              ),
              child: Text(
                '${stop.toStringAsFixed(stop == stop.roundToDouble() ? 0 : 1)}×',
                style: TextStyle(
                  color: selected ? Colors.black : Colors.white,
                  fontWeight: FontWeight.w600,
                ),
              ),
            ),
          ),
        );
      }).toList(),
    );
  }
}

class _BottomControls extends StatelessWidget {
  const _BottomControls({
    required this.mode,
    required this.recording,
    required this.busy,
    required this.canSwitch,
    required this.onModeChanged,
    required this.onCapture,
    required this.onSwitch,
  });
  final CaptureMode mode;
  final bool recording;
  final bool busy;
  final bool canSwitch;
  final ValueChanged<CaptureMode> onModeChanged;
  final VoidCallback onCapture;
  final VoidCallback onSwitch;

  @override
  Widget build(BuildContext context) => Container(
        padding: const EdgeInsets.fromLTRB(22, 14, 22, 26),
        decoration: const BoxDecoration(
          gradient: LinearGradient(
            begin: Alignment.topCenter,
            end: Alignment.bottomCenter,
            colors: [Colors.transparent, Color(0xCC000000)],
          ),
        ),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            Row(
              mainAxisAlignment: MainAxisAlignment.center,
              children: [
                _ModeButton(label: 'PHOTO', selected: mode == CaptureMode.photo,
                  onTap: () => onModeChanged(CaptureMode.photo)),
                const SizedBox(width: 28),
                _ModeButton(label: 'VIDEO', selected: mode == CaptureMode.video,
                  onTap: () => onModeChanged(CaptureMode.video)),
              ],
            ),
            const SizedBox(height: 24),
            Row(
              mainAxisAlignment: MainAxisAlignment.spaceBetween,
              children: [
                const SizedBox(width: 58, height: 58),
                GestureDetector(
                  onTap: busy ? null : onCapture,
                  child: AnimatedContainer(
                    duration: const Duration(milliseconds: 180),
                    width: 76,
                    height: 76,
                    decoration: BoxDecoration(
                      shape: BoxShape.circle,
                      border: Border.all(color: Colors.white, width: 4),
                    ),
                    child: Center(
                      child: AnimatedContainer(
                        duration: const Duration(milliseconds: 180),
                        width: recording ? 27 : 58,
                        height: recording ? 27 : 58,
                        decoration: BoxDecoration(
                          color: recording ? Colors.red : Colors.white,
                          borderRadius: BorderRadius.circular(recording ? 7 : 40),
                        ),
                      ),
                    ),
                  ),
                ),
                IconButton(
                  tooltip: 'Switch camera',
                  onPressed: canSwitch && !busy && !recording ? onSwitch : null,
                  iconSize: 32,
                  icon: const Icon(Icons.cameraswitch_outlined),
                ),
              ],
            ),
          ],
        ),
      );
}

class _ModeButton extends StatelessWidget {
  const _ModeButton({required this.label, required this.selected, required this.onTap});
  final String label;
  final bool selected;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) => TextButton(
        onPressed: onTap,
        child: Text(label, style: TextStyle(
          color: selected ? const Color(0xFFD8B56D) : Colors.white70,
          fontWeight: selected ? FontWeight.bold : FontWeight.normal,
          letterSpacing: 1.5,
        )),
      );
}
