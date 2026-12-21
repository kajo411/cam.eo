import 'package:cam_eo/app.dart';
import 'package:cam_eo/features/camera/data/camera_engine.dart';
import 'package:cam_eo/features/camera/presentation/camera_providers.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';

class _ReadyCameraEngine extends CameraEngine {
  @override
  bool get ready => true;

  @override
  Future<void> initialize() async {}
}

void main() {
  testWidgets('cam.eo application starts with a dark camera surface', (tester) async {
    await tester.pumpWidget(
      ProviderScope(
        overrides: [
          cameraEngineProvider.overrideWith((ref) => _ReadyCameraEngine()),
        ],
        child: const CameoApp(),
      ),
    );
    expect(find.text('cam.eo'), findsWidgets);
    expect(find.text('PHOTO'), findsOneWidget);
    expect(find.text('VIDEO'), findsOneWidget);
  });
}
