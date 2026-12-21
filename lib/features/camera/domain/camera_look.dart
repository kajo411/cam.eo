import 'package:flutter/material.dart';

enum CameraLook {
  authentic('AUTHENTIC'),
  vibrant('VIBRANT');

  const CameraLook(this.label);
  final String label;

  List<double> get colorMatrix {
    switch (this) {
      case CameraLook.authentic:
        return const <double>[
          1.04, 0, 0, 0, 1,
          0, 1.02, 0, 0, 0,
          0, 0, 0.98, 0, 2,
          0, 0, 0, 1, 0,
        ];
      case CameraLook.vibrant:
        return const <double>[
          1.18, -0.04, -0.04, 0, 2,
          -0.03, 1.12, -0.03, 0, 1,
          -0.04, -0.04, 1.18, 0, 2,
          0, 0, 0, 1, 0,
        ];
    }
  }

  ColorFilter get filter => ColorFilter.matrix(colorMatrix);
}
