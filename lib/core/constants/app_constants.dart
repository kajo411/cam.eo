import 'package:flutter/material.dart';

abstract final class AppConstants {
  static const appName = 'cam.eo';
  static const accent = Color(0xFFD8B56D);
  static const background = Color(0xFF050505);
  static const panel = Color(0xFF151515);
  static const muted = Color(0xFF9A9A9A);
  static const defaultAspectRatio = '4:3';
  static const zoomStops = <double>[0.6, 1, 2, 3.5, 5];
  static const focalLengths = <int>[14, 23, 35, 50, 75, 90];
  static const modes = <String>[
    'NIGHT',
    'PORTRAIT',
    'PHOTO',
    'VIDEO',
    'PRO',
    'DOCUMENT',
  ];
}
