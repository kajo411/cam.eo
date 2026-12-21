import 'package:flutter/material.dart';

import '../../../../core/constants/app_constants.dart';
import '../../domain/camera_mode.dart';

class CameraModeCarousel extends StatelessWidget {
  const CameraModeCarousel({
    required this.selected,
    required this.onSelected,
    super.key,
  });

  final CameraMode selected;
  final ValueChanged<CameraMode> onSelected;

  @override
  Widget build(BuildContext context) => SizedBox(
        height: 48,
        child: ListView(
          scrollDirection: Axis.horizontal,
          padding: const EdgeInsets.symmetric(horizontal: 20),
          children: CameraMode.values.map((mode) {
            final active = selected == mode;
            return GestureDetector(
              onTap: () => onSelected(mode),
              behavior: HitTestBehavior.opaque,
              child: AnimatedContainer(
                duration: const Duration(milliseconds: 220),
                curve: Curves.easeOutCubic,
                padding: const EdgeInsets.symmetric(horizontal: 13),
                alignment: Alignment.center,
                child: AnimatedDefaultTextStyle(
                  duration: const Duration(milliseconds: 180),
                  style: TextStyle(
                    color: active ? AppConstants.accent : Colors.white60,
                    fontSize: active ? 12 : 11,
                    letterSpacing: active ? 1.5 : 1.0,
                    fontWeight: active ? FontWeight.w600 : FontWeight.w300,
                  ),
                  child: Text(mode.label),
                ),
              ),
            );
          }).toList(),
        ),
      );
}
