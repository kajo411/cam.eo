import 'package:flutter/services.dart';

class Camera2Capabilities {
  const Camera2Capabilities({
    required this.available,
    this.cameraId,
    this.manualSensor = false,
    this.raw = false,
    this.isoMin,
    this.isoMax,
    this.exposureMinNs,
    this.exposureMaxNs,
    this.minimumFocusDistance,
    this.focalLengthsMm = const <double>[],
    this.apertures = const <double>[],
    this.error,
  });

  final bool available;
  final String? cameraId;
  final bool manualSensor;
  final bool raw;
  final int? isoMin;
  final int? isoMax;
  final int? exposureMinNs;
  final int? exposureMaxNs;
  final double? minimumFocusDistance;
  final List<double> focalLengthsMm;
  final List<double> apertures;
  final String? error;

  factory Camera2Capabilities.fromMap(Map<Object?, Object?> map) {
    List<double> doubles(Object? value) =>
        value is List ? value.whereType<num>().map((item) => item.toDouble()).toList() : <double>[];
    return Camera2Capabilities(
      available: map['available'] == true,
      cameraId: map['cameraId'] as String?,
      manualSensor: map['manualSensor'] == true,
      raw: map['raw'] == true,
      isoMin: (map['isoMin'] as num?)?.toInt(),
      isoMax: (map['isoMax'] as num?)?.toInt(),
      exposureMinNs: (map['exposureMinNs'] as num?)?.toInt(),
      exposureMaxNs: (map['exposureMaxNs'] as num?)?.toInt(),
      minimumFocusDistance: (map['minimumFocusDistance'] as num?)?.toDouble(),
      focalLengthsMm: doubles(map['focalLengthsMm']),
      apertures: doubles(map['apertures']),
      error: map['error'] as String?,
    );
  }
}

class Camera2Bridge {
  static const MethodChannel _channel = MethodChannel('cam_eo/camera2');

  Future<Camera2Capabilities> capabilities({String? cameraId}) async {
    try {
      final result = await _channel.invokeMapMethod<Object?, Object?>(
        'getCameraCapabilities',
        <String, Object?>{'cameraId': cameraId},
      );
      return Camera2Capabilities.fromMap(result ?? const <Object?, Object?>{});
    } on PlatformException catch (error) {
      return Camera2Capabilities(available: false, error: error.message);
    } on MissingPluginException {
      return const Camera2Capabilities(available: false, error: 'Camera2 bridge unavailable');
    }
  }
}
