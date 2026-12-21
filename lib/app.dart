import 'package:flutter/material.dart';

import 'core/theme/app_theme.dart';
import 'features/camera/presentation/camera_page.dart';

class CameoApp extends StatelessWidget {
  const CameoApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'cam.eo',
      debugShowCheckedModeBanner: false,
      theme: AppTheme.dark,
      home: const CameraPage(),
    );
  }
}
