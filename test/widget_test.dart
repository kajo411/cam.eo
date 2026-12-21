import 'package:cam_eo/app.dart';
import 'package:cam_eo/features/camera/data/camera_engine.dart';
import 'package:cam_eo/features/camera/presentation/camera_providers.dart';
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';

class _TestCameraEngine extends CameraEngine {
  @override
  Future<void> initialize() async {}
}

void main() {
  testWidgets('cam.eo application builds its dark camera shell', (tester) async {
    await tester.pumpWidget(
      ProviderScope(
        overrides: [
          cameraEngineProvider.overrideWith((ref) => _TestCameraEngine()),
        ],
        child: const CameoApp(),
      ),
    );
    expect(find.byType(MaterialApp), findsOneWidget);
    expect(find.text('cam.eo'), findsWidgets);
  });
}
