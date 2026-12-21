import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../data/camera_engine.dart';

final cameraEngineProvider = ChangeNotifierProvider<CameraEngine>((ref) {
  final engine = CameraEngine();
  ref.onDispose(engine.dispose);
  return engine;
});
