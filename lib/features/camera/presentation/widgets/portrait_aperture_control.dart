import 'package:flutter/material.dart';

import '../../../../core/constants/app_constants.dart';
import '../../data/camera_engine.dart';

class PortraitApertureControl extends StatelessWidget {
  const PortraitApertureControl({required this.engine, super.key});

  final CameraEngine engine;

  @override
  Widget build(BuildContext context) => Padding(
        padding: const EdgeInsets.fromLTRB(26, 4, 26, 8),
        child: Row(
          children: [
            const Icon(Icons.camera, size: 16, color: Colors.white54),
            const SizedBox(width: 10),
            Expanded(
              child: Slider(
                min: 1.4,
                max: 16,
                value: engine.portraitAperture,
                onChanged: engine.setPortraitAperture,
              ),
            ),
            SizedBox(
              width: 48,
              child: Text(
                'f/${engine.portraitAperture.toStringAsFixed(1)}',
                textAlign: TextAlign.end,
                style: const TextStyle(color: AppConstants.accent, fontSize: 11),
              ),
            ),
          ],
        ),
      );
}
