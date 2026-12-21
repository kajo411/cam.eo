import 'dart:async';
import 'dart:io';
import 'dart:ui' show Offset;

import 'package:camera/camera.dart';
import 'package:flutter/foundation.dart';
import 'package:flutter/widgets.dart' show AppLifecycleState;
import 'package:gal/gal.dart';
import 'package:path_provider/path_provider.dart';

import '../../../core/permissions/permission_service.dart';
import '../domain/camera_look.dart';
import '../domain/camera_mode.dart';
import 'camera2_bridge.dart';
import 'capture_image_processor.dart';

class CameraEngine extends ChangeNotifier {
  CameraEngine({PermissionService? permissions, Camera2Bridge? camera2})
      : _permissions = permissions ?? PermissionService(),
        _camera2 = camera2 ?? Camera2Bridge();

  final PermissionService _permissions;
  final Camera2Bridge _camera2;
  final CaptureImageProcessor _imageProcessor = CaptureImageProcessor();
  CameraController? controller;
  List<CameraDescription> cameras = <CameraDescription>[];
  Camera2Capabilities? capabilities;
  CameraMode mode = CameraMode.photo;
  CameraLook look = CameraLook.authentic;
  ResolutionPreset resolutionPreset = ResolutionPreset.max;
  FlashMode flash = FlashMode.off;
  bool initializing = false;
  bool permissionDenied = false;
  bool recording = false;
  bool recordingPaused = false;
  bool busy = false;
  bool gridEnabled = false;
  bool levelEnabled = false;
  bool histogramEnabled = false;
  bool watermarkEnabled = true;
  bool showFocusReticle = false;
  double zoom = 1;
  double minZoom = 1;
  double maxZoom = 1;
  double exposure = 0;
  double minExposure = 0;
  double maxExposure = 0;
  Offset? focusPoint;
  int timerSeconds = 0;
  int countdown = 0;
  int focalLength = 23;
  String? error;
  String? latestMediaPath;
  int _cameraIndex = 0;
  bool _disposed = false;

  bool get ready => controller?.value.isInitialized == true;

  Future<void> initialize() async {
    if (_disposed || initializing) return;
    initializing = true;
    error = null;
    notifyListeners();
    try {
      permissionDenied = !await _permissions.requestCamera();
      if (permissionDenied) {
        error = 'Camera permission is required to use cam.eo.';
        return;
      }
      cameras = await availableCameras();
      if (cameras.isEmpty) {
        error = 'This device does not report an available camera.';
        return;
      }
      if (_cameraIndex >= cameras.length) _cameraIndex = 0;
      await _openCamera();
    } on CameraException catch (exception) {
      error = exception.description ?? exception.code;
    } catch (exception) {
      error = exception.toString();
    } finally {
      initializing = false;
      notifyListeners();
    }
  }

  Future<void> _openCamera() async {
    final old = controller;
    controller = null;
    await old?.dispose();
    final description = cameras[_cameraIndex];
    final next = CameraController(
      description,
      resolutionPreset,
      enableAudio: true,
      imageFormatGroup: ImageFormatGroup.jpeg,
    );
    controller = next;
    next.addListener(_onCameraChanged);
    await next.initialize();
    minZoom = await next.getMinZoomLevel();
    maxZoom = await next.getMaxZoomLevel();
    minExposure = await next.getMinExposureOffset();
    maxExposure = await next.getMaxExposureOffset();
    zoom = 1.clamp(minZoom, maxZoom).toDouble();
    exposure = 0.clamp(minExposure, maxExposure).toDouble();
    await next.setFlashMode(flash);
    await next.setFocusMode(FocusMode.auto);
    await next.setExposureMode(ExposureMode.auto);
    capabilities = await _camera2.capabilities(cameraId: description.name);
    notifyListeners();
  }

  void _onCameraChanged() {
    if (!_disposed) notifyListeners();
  }

  Future<void> onLifecycleChanged(AppLifecycleState state) async {
    if (state == AppLifecycleState.inactive || state == AppLifecycleState.paused) {
      final current = controller;
      controller = null;
      await current?.dispose();
      notifyListeners();
    } else if (state == AppLifecycleState.resumed) {
      await initialize();
    }
  }

  Future<void> switchCamera() async {
    if (busy || recording || cameras.length < 2) return;
    busy = true;
    notifyListeners();
    try {
      final direction = cameras[_cameraIndex].lensDirection;
      final target = direction == CameraLensDirection.back
          ? CameraLensDirection.front
          : CameraLensDirection.back;
      final index = cameras.indexWhere((camera) => camera.lensDirection == target);
      if (index >= 0) {
        _cameraIndex = index;
        await _openCamera();
      }
    } catch (exception) {
      error = exception.toString();
    } finally {
      busy = false;
      notifyListeners();
    }
  }

  Future<void> setResolution(String value) async {
    final next = switch (value) {
      '4K' || 'Maximum' => ResolutionPreset.max,
      '1080p' || 'High' => ResolutionPreset.veryHigh,
      _ => ResolutionPreset.high,
    };
    if (next == resolutionPreset) return;
    resolutionPreset = next;
    if (cameras.isNotEmpty && !recording) {
      initializing = true;
      notifyListeners();
      try {
        await _openCamera();
      } catch (exception) {
        error = exception.toString();
      } finally {
        initializing = false;
        notifyListeners();
      }
    }
  }

  Future<void> setMode(CameraMode value) async {
    if (recording && value != CameraMode.video) return;
    mode = value;
    if (value == CameraMode.video && !await _permissions.requestMicrophone()) {
      mode = CameraMode.photo;
      error = 'Microphone permission is required for video recording.';
    }
    notifyListeners();
  }

  Future<void> setFlash(FlashMode value) async {
    final current = controller;
    if (current == null || !ready) return;
    try {
      await current.setFlashMode(value);
      flash = value;
    } on CameraException catch (exception) {
      error = exception.description ?? 'Flash mode is unavailable.';
    }
    notifyListeners();
  }

  Future<void> setZoom(double value) async {
    final current = controller;
    if (current == null || !ready) return;
    final target = value.clamp(minZoom, maxZoom).toDouble();
    try {
      await current.setZoomLevel(target);
      zoom = target;
    } on CameraException catch (exception) {
      error = exception.description ?? 'Zoom is unavailable.';
    }
    notifyListeners();
  }

  Future<void> setFocalLength(int millimeters) async {
    focalLength = millimeters;
    await setZoom(millimeters / 23.0);
  }

  Future<void> setExposure(double value) async {
    final current = controller;
    if (current == null || !ready) return;
    final target = value.clamp(minExposure, maxExposure).toDouble();
    try {
      await current.setExposureOffset(target);
      exposure = target;
    } on CameraException catch (exception) {
      error = exception.description ?? 'Exposure adjustment is unavailable.';
    }
    notifyListeners();
  }

  Future<void> focusAt(Offset normalizedPoint) async {
    final current = controller;
    if (current == null || !ready) return;
    final point = Offset(
      normalizedPoint.dx.clamp(0.0, 1.0),
      normalizedPoint.dy.clamp(0.0, 1.0),
    );
    try {
      await current.setFocusPoint(point);
      await current.setExposurePoint(point);
      focusPoint = point;
      showFocusReticle = true;
    } on CameraException catch (exception) {
      error = exception.description ?? 'Tap to focus is unavailable.';
    }
    notifyListeners();
  }

  Future<void> setTimer(int seconds) async {
    timerSeconds = seconds;
    notifyListeners();
  }

  Future<void> capture() async {
    final current = controller;
    if (current == null || !ready || busy || recording) return;
    if (timerSeconds > 0) {
      countdown = timerSeconds;
      notifyListeners();
      while (countdown > 0 && !_disposed) {
        await Future<void>.delayed(const Duration(seconds: 1));
        countdown--;
        notifyListeners();
      }
    }
    if (_disposed) return;
    busy = true;
    notifyListeners();
    try {
      if (mode == CameraMode.video) {
        await current.prepareForVideoRecording();
        await current.startVideoRecording();
        recording = true;
      } else {
        final shot = await current.takePicture();
        final saved = await _persistImage(File(shot.path));
        latestMediaPath = saved.path;
        if (mode == CameraMode.night) {
          error = 'Night photo saved. Multi-frame fusion is not yet available in this capture pipeline.';
        } else if (mode == CameraMode.portrait) {
          error = 'Portrait photo saved. Hardware depth blur is not available in this capture pipeline.';
        } else if (mode == CameraMode.document) {
          error = 'Document photo saved. Automatic perspective correction is not yet available.';
        }
      }
    } on CameraException catch (exception) {
      error = exception.description ?? exception.code;
    } catch (exception) {
      error = exception.toString();
    } finally {
      busy = false;
      notifyListeners();
    }
  }

  Future<void> stopRecording() async {
    final current = controller;
    if (current == null || !recording || busy) return;
    busy = true;
    notifyListeners();
    try {
      final video = await current.stopVideoRecording();
      final directory = await _mediaDirectory();
      final destination = File('${directory.path}/video_${DateTime.now().millisecondsSinceEpoch}.mp4');
      await File(video.path).copy(destination.path);
      await Gal.putVideo(destination.path);
      latestMediaPath = destination.path;
      recording = false;
      recordingPaused = false;
    } catch (exception) {
      error = exception.toString();
    } finally {
      busy = false;
      notifyListeners();
    }
  }

  Future<void> toggleRecordingPause() async {
    final current = controller;
    if (current == null || !recording || busy) return;
    try {
      if (recordingPaused) {
        await current.resumeVideoRecording();
      } else {
        await current.pauseVideoRecording();
      }
      recordingPaused = !recordingPaused;
    } on CameraException catch (exception) {
      error = exception.description ?? 'Pause/resume is unavailable.';
    }
    notifyListeners();
  }

  Future<File> _persistImage(File source) async {
    final directory = await _mediaDirectory();
    final processed = await _imageProcessor.process(
      source,
      look: look,
      watermark: watermarkEnabled,
      focalLengthMm: focalLength,
    );
    final destination = File('${directory.path}/photo_${DateTime.now().millisecondsSinceEpoch}.jpg');
    await processed.copy(destination.path);
    try {
      await Gal.putImage(destination.path);
    } catch (exception) {
      error = 'Saved inside cam.eo. Gallery export was unavailable: $exception';
    }
    return destination;
  }

  Future<Directory> _mediaDirectory() async {
    final root = await getApplicationDocumentsDirectory();
    final directory = Directory('${root.path}/cam_eo_media');
    if (!await directory.exists()) await directory.create(recursive: true);
    return directory;
  }

  Future<void> restoreCamera() => initialize();

  void clearError() {
    error = null;
    notifyListeners();
  }

  @override
  void dispose() {
    _disposed = true;
    controller?.removeListener(_onCameraChanged);
    unawaited(controller?.dispose());
    controller = null;
    super.dispose();
  }
}
