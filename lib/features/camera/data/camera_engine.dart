import 'dart:async';
import 'dart:io';

import 'package:camera/camera.dart';
import 'package:flutter/foundation.dart';
import 'package:flutter/services.dart';
import 'package:flutter/widgets.dart' show AppLifecycleState;
import 'package:gal/gal.dart';
import 'package:geolocator/geolocator.dart';
import 'package:path_provider/path_provider.dart';

import '../../../core/permissions/permission_service.dart';
import '../domain/camera_look.dart';
import '../domain/camera_mode.dart';
import 'camera2_bridge.dart';
import 'night_fusion_processor.dart';
import 'document_processor.dart';
import 'portrait_processor.dart';
import 'capture_image_processor.dart';

class CameraEngine extends ChangeNotifier {
  CameraEngine({PermissionService? permissions, Camera2Bridge? camera2})
      : _permissions = permissions ?? PermissionService(),
        _camera2 = camera2 ?? Camera2Bridge();

  final PermissionService _permissions;
  final Camera2Bridge _camera2;
  final CaptureImageProcessor _imageProcessor = CaptureImageProcessor();
  final NightFusionProcessor _nightFusion = NightFusionProcessor();
  final PortraitProcessor _portraitProcessor = PortraitProcessor();
  final DocumentProcessor _documentProcessor = DocumentProcessor();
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
  bool geotagEnabled = false;
  bool mirrorFrontCamera = true;
  bool shutterSoundEnabled = true;
  bool histogramStreamActive = false;
  List<double> histogramValues = List<double>.filled(24, 0.0);
  double zoom = 1;
  double minZoom = 1;
  double maxZoom = 1;
  double exposure = 0;
  double minExposure = 0;
  double maxExposure = 0;
  double proFocusDistance = 0;
  double portraitAperture = 2.8;
  int proIso = 100;
  int proKelvin = 5200;
  int proExposureTimeNs = 10_000_000;
  Offset? focusPoint;
  int timerSeconds = 0;
  int countdown = 0;
  int focalLength = 23;
  int? proTextureId;
  String? error;
  String? latestMediaPath;
  File? _lastNightMetadataSource;
  int _cameraIndex = 0;
  bool _disposed = false;
  DateTime _lastHistogramUpdate = DateTime.fromMillisecondsSinceEpoch(0);

  bool get isFrontCamera => cameras.isNotEmpty && cameras[_cameraIndex].lensDirection == CameraLensDirection.front;

  bool get ready => mode == CameraMode.pro
      ? proTextureId != null
      : controller?.value.isInitialized == true;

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
      if (mode == CameraMode.pro) {
        await _startProPreview();
      } else {
        await _openCamera();
      }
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
      imageFormatGroup: ImageFormatGroup.yuv420,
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
    if (histogramEnabled) await _startHistogramStream();
    notifyListeners();
  }

  Future<void> _startProPreview() async {
    if (cameras.isEmpty) return;
    final old = controller;
    controller = null;
    await old?.dispose();
    final cameraId = cameras[_cameraIndex].name;
    capabilities = await _camera2.capabilities(cameraId: cameraId);
    proTextureId = await _camera2.startProPreview(
      cameraId: cameraId,
      width: 1920,
      height: 1080,
    );
    if (proTextureId == null) {
      throw StateError('Native Camera2 Pro preview did not return a texture.');
    }
    await _applyProSettings();
    notifyListeners();
  }

  Future<void> _stopProPreview() async {
    if (proTextureId == null) return;
    proTextureId = null;
    await _camera2.stopProPreview();
  }

  Future<void> _applyProSettings() async {
    await _camera2.setManualSettings(
      iso: proIso,
      exposureTimeNs: proExposureTimeNs,
      kelvin: proKelvin,
      focusDistance: proFocusDistance,
    );
  }

  void _onCameraChanged() {
    if (!_disposed) notifyListeners();
  }

  Future<void> onLifecycleChanged(AppLifecycleState state) async {
    if (state == AppLifecycleState.inactive || state == AppLifecycleState.paused) {
      if (recording && !busy) await stopRecording();
      if (mode == CameraMode.pro) {
        await _stopProPreview();
      } else {
        final current = controller;
        controller = null;
        if (current?.value.isStreamingImages == true) await current?.stopImageStream();
        histogramStreamActive = false;
        await current?.dispose();
      }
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
        if (mode == CameraMode.pro) await _stopProPreview();
        _cameraIndex = index;
        if (mode == CameraMode.pro) {
          await _startProPreview();
        } else {
          await _openCamera();
        }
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
    if (cameras.isNotEmpty && !recording && mode != CameraMode.pro) {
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
    if (value == mode) return;
    if (value == CameraMode.video && !await _permissions.requestMicrophone()) {
      error = 'Microphone permission is required for video recording.';
      notifyListeners();
      return;
    }
    busy = true;
    notifyListeners();
    try {
      if (mode == CameraMode.pro && value != CameraMode.pro) {
        await _stopProPreview();
      }
      mode = value;
      if (value == CameraMode.pro) {
        await _startProPreview();
      } else if (controller == null || !ready) {
        await _openCamera();
      }
    } catch (exception) {
      error = exception.toString();
    } finally {
      busy = false;
      notifyListeners();
    }
  }

  Future<void> setProManualSettings({
    int? iso,
    int? exposureTimeNs,
    int? kelvin,
    double? focusDistance,
  }) async {
    final caps = capabilities;
    if (iso != null && caps?.isoMin != null && caps?.isoMax != null) {
      proIso = iso.clamp(caps!.isoMin!, caps.isoMax!);
    }
    if (exposureTimeNs != null &&
        caps?.exposureMinNs != null &&
        caps?.exposureMaxNs != null) {
      proExposureTimeNs = exposureTimeNs.clamp(caps!.exposureMinNs!, caps.exposureMaxNs!);
    }
    if (kelvin != null) proKelvin = kelvin.clamp(2000, 9000);
    if (focusDistance != null) {
      final maximum = caps?.minimumFocusDistance ?? 0;
      proFocusDistance = focusDistance.clamp(0.0, maximum);
    }
    if (mode == CameraMode.pro) {
      try {
        await _applyProSettings();
      } catch (exception) {
        error = exception.toString();
      }
    }
    notifyListeners();
  }


  Future<void> setHistogramEnabled(bool value) async {
    histogramEnabled = value;
    if (value && mode != CameraMode.pro && ready) {
      await _startHistogramStream();
    } else {
      await _stopHistogramStream();
    }
    notifyListeners();
  }

  Future<void> _startHistogramStream() async {
    final current = controller;
    if (current == null || !ready || current.value.isStreamingImages) return;
    try {
      await current.startImageStream(_updateHistogram);
      histogramStreamActive = true;
    } on CameraException catch (exception) {
      histogramStreamActive = false;
      error = exception.description ?? 'Live histogram is unavailable.';
    }
  }

  Future<void> _stopHistogramStream() async {
    final current = controller;
    if (current?.value.isStreamingImages == true) {
      try {
        await current!.stopImageStream();
      } on CameraException {
        error = 'Could not stop the live histogram stream cleanly.';
      }
    }
    histogramStreamActive = false;
  }

  void _updateHistogram(CameraImage frame) {
    if (frame.planes.isEmpty) return;
    final now = DateTime.now();
    if (now.difference(_lastHistogramUpdate).inMilliseconds < 250) return;
    _lastHistogramUpdate = now;
    final luma = frame.planes.first.bytes;
    if (luma.isEmpty) return;
    final bins = List<int>.filled(24, 0);
    for (var index = 0; index < luma.length; index += 4) {
      bins[luma[index] * bins.length ~/ 256]++;
    }
    final maximum = bins.reduce((a, b) => a > b ? a : b);
    if (maximum == 0) return;
    histogramValues = bins.map((count) => count / maximum).toList();
    notifyListeners();
  }

  Future<void> setFlash(FlashMode value) async {
    final current = controller;
    if (current == null || !ready || mode == CameraMode.pro) return;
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
    if (current == null || !ready || mode == CameraMode.pro) return;
    final target = value.clamp(minZoom, maxZoom).toDouble();
    try {
      await current.setZoomLevel(target);
      zoom = target;
      const focalPresets = <int>[14, 23, 35, 50, 75, 90];
      final equivalentFocal = target * 23;
      focalLength = focalPresets.reduce((a, b) =>
          (a - equivalentFocal).abs() <= (b - equivalentFocal).abs() ? a : b);
    } on CameraException catch (exception) {
      error = exception.description ?? 'Zoom is unavailable.';
    }
    notifyListeners();
  }

  Future<void> setFocalLength(int millimeters) async {
    final requested = millimeters / 23.0;
    final supported = requested.clamp(minZoom, maxZoom).toDouble();
    focalLength = (supported * 23).round();
    await setZoom(supported);
  }

  Future<void> setExposure(double value) async {
    final current = controller;
    if (current == null || !ready || mode == CameraMode.pro) return;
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
    if (current == null || !ready || mode == CameraMode.pro) return;
    final point = Offset(
      normalizedPoint.dx.clamp(0.0, 1.0),
      normalizedPoint.dy.clamp(0.0, 1.0),
    );
    try {
      await current.setFocusPoint(point);
      await current.setExposurePoint(point);
      focusPoint = point;
    } on CameraException catch (exception) {
      error = exception.description ?? 'Tap to focus is unavailable.';
    }
    notifyListeners();
  }

  void setPortraitAperture(double value) {
    portraitAperture = value.clamp(1.4, 16.0).toDouble();
    notifyListeners();
  }

  Future<void> setTimer(int seconds) async {
    timerSeconds = seconds;
    notifyListeners();
  }

  Future<void> capture() async {
    if (!ready || busy || recording) return;
    busy = true;
    notifyListeners();
    if (timerSeconds > 0 && mode != CameraMode.pro) {
      countdown = timerSeconds;
      notifyListeners();
      while (countdown > 0 && !_disposed) {
        await Future<void>.delayed(const Duration(seconds: 1));
        countdown--;
        notifyListeners();
      }
    }
    if (_disposed) {
      busy = false;
      return;
    }
    await _stopHistogramStream();
    try {
      if (shutterSoundEnabled) await SystemSound.play(SystemSoundType.click);
      await HapticFeedback.lightImpact();
    } catch (_) {}
    notifyListeners();
    try {
      if (mode == CameraMode.video) {
        final current = controller;
        if (current == null) throw StateError('Video camera is not initialized.');
        await current.prepareForVideoRecording();
        await current.startVideoRecording();
        recording = true;
      } else if (mode == CameraMode.pro) {
        final path = await _camera2.captureJpeg();
        if (path == null) throw StateError('Camera2 did not return a JPEG file.');
        final saved = await _persistImage(File(path));
        latestMediaPath = saved.path;
      } else {
        final current = controller;
        if (current == null) throw StateError('Camera is not initialized.');
        File source;
        File? metadataSource;
        if (mode == CameraMode.night) {
          source = await _captureNight(current);
          metadataSource = _lastNightMetadataSource;
        } else {
          final shot = await current.takePicture();
          source = File(shot.path);
          metadataSource = source;
          if (mode == CameraMode.portrait) {
            source = await _portraitProcessor.process(source, aperture: portraitAperture);
          }
          if (mode == CameraMode.document) {
            source = await _documentProcessor.process(source);
            error = 'Document image enhanced. Automatic perspective correction is not available in this build.';
          }
        }
        final saved = await _persistImage(source, metadataSource: metadataSource);
        latestMediaPath = saved.path;
      }
    } on CameraException catch (exception) {
      error = exception.description ?? exception.code;
    } catch (exception) {
      error = exception.toString();
    } finally {
      busy = false;
      if (histogramEnabled && mode != CameraMode.pro && !recording) {
        await _startHistogramStream();
      }
      notifyListeners();
    }
  }

  Future<File> _captureNight(CameraController current) async {
    final originalExposure = exposure;
    final frames = <File>[];
    try {
      for (final compensation in <double>[-1.0, 0.0, 1.0]) {
        final target = (originalExposure + compensation).clamp(minExposure, maxExposure);
        try {
          await current.setExposureOffset(target);
        } on CameraException {
          await current.setExposureOffset(originalExposure);
        }
        await Future<void>.delayed(const Duration(milliseconds: 110));
        final shot = await current.takePicture();
        frames.add(File(shot.path));
      }
      _lastNightMetadataSource = frames[frames.length ~/ 2];
      return await _nightFusion.merge(frames);
    } finally {
      try {
        await current.setExposureOffset(originalExposure);
      } on CameraException {
        error = 'Could not restore the previous exposure compensation.';
      }
    }
  }

  Future<void> captureRaw() async {
    if (mode != CameraMode.pro || !ready || busy) return;
    if (capabilities?.raw != true) {
      error = 'This camera does not advertise RAW_SENSOR output.';
      notifyListeners();
      return;
    }
    busy = true;
    notifyListeners();
    try {
      final path = await _camera2.captureRaw();
      if (path == null) throw StateError('Camera2 did not return a DNG file.');
      final directory = await _mediaDirectory();
      final destination = File('${directory.path}/raw_${DateTime.now().millisecondsSinceEpoch}.dng');
      await File(path).copy(destination.path);
      latestMediaPath = destination.path;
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
      if (histogramEnabled) await _startHistogramStream();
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

  Future<File> _persistImage(File source, {File? metadataSource}) async {
    final directory = await _mediaDirectory();
    final processed = await _imageProcessor.process(
      source,
      look: look,
      watermark: watermarkEnabled,
      focalLengthMm: focalLength,
      mirrorHorizontal: isFrontCamera && mirrorFrontCamera,
      metadataSource: metadataSource,
    );
    final destination = File('${directory.path}/photo_${DateTime.now().millisecondsSinceEpoch}.jpg');
    await processed.copy(destination.path);
    Position? position;
    if (geotagEnabled && await _permissions.requestLocation()) {
      try {
        position = await Geolocator.getCurrentPosition(
          locationSettings: const LocationSettings(
            accuracy: LocationAccuracy.medium,
            timeLimit: Duration(seconds: 5),
          ),
        );
      } catch (_) {}
    }
    try {
      await _camera2.copyExifMetadata(
        sourcePath: (metadataSource ?? source).path,
        destinationPath: destination.path,
        latitude: position?.latitude,
        longitude: position?.longitude,
      );
    } catch (exception) {
      error = 'Photo saved, but EXIF metadata could not be copied: $exception';
    }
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
    if (proTextureId != null) unawaited(_camera2.stopProPreview());
    controller = null;
    super.dispose();
  }
}
