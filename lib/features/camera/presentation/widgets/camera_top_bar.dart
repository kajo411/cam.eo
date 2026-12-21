import 'package:camera/camera.dart';
import 'package:flutter/material.dart';

import '../../../../core/constants/app_constants.dart';

class CameraTopBar extends StatelessWidget {
  const CameraTopBar({
    required this.flash,
    required this.gridEnabled,
    required this.levelEnabled,
    required this.histogramEnabled,
    required this.timerSeconds,
    required this.onFlash,
    required this.onGrid,
    required this.onLevel,
    required this.onHistogram,
    required this.onTimer,
    required this.onSettings,
    super.key,
  });

  final FlashMode flash;
  final bool gridEnabled;
  final bool levelEnabled;
  final bool histogramEnabled;
  final int timerSeconds;
  final VoidCallback onFlash;
  final VoidCallback onGrid;
  final VoidCallback onLevel;
  final VoidCallback onHistogram;
  final VoidCallback onTimer;
  final VoidCallback onSettings;

  @override
  Widget build(BuildContext context) => Padding(
        padding: const EdgeInsets.fromLTRB(8, 3, 8, 3),
        child: Row(
          children: [
            const SizedBox(width: 8),
            const _Wordmark(),
            const Spacer(),
            _TopIcon(
              icon: flash == FlashMode.off ? Icons.flash_off : Icons.flash_auto,
              selected: flash != FlashMode.off,
              tooltip: 'Flash',
              onTap: onFlash,
            ),
            _TopIcon(
              icon: Icons.grid_3x3,
              selected: gridEnabled,
              tooltip: 'Grid',
              onTap: onGrid,
            ),
            _TopIcon(
              icon: Icons.straighten,
              selected: levelEnabled,
              tooltip: 'Level',
              onTap: onLevel,
            ),
            _TopIcon(
              icon: Icons.equalizer,
              selected: histogramEnabled,
              tooltip: 'Histogram',
              onTap: onHistogram,
            ),
            _TopIcon(
              icon: Icons.timer_outlined,
              selected: timerSeconds > 0,
              tooltip: 'Timer',
              onTap: onTimer,
            ),
            _TopIcon(
              icon: Icons.tune_rounded,
              selected: false,
              tooltip: 'Settings',
              onTap: onSettings,
            ),
          ],
        ),
      );
}

class _Wordmark extends StatelessWidget {
  const _Wordmark();

  @override
  Widget build(BuildContext context) => Row(
        children: [
          const Text(
            'cam.eo',
            style: TextStyle(
              fontSize: 17,
              fontWeight: FontWeight.w300,
              letterSpacing: 1.6,
              color: Colors.white,
            ),
          ),
          const SizedBox(width: 4),
          Container(
            width: 5,
            height: 5,
            decoration: const BoxDecoration(
              color: Color(0xFFC7352D),
              shape: BoxShape.circle,
            ),
          ),
        ],
      );
}

class _TopIcon extends StatelessWidget {
  const _TopIcon({
    required this.icon,
    required this.selected,
    required this.tooltip,
    required this.onTap,
  });

  final IconData icon;
  final bool selected;
  final String tooltip;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) => IconButton(
        visualDensity: VisualDensity.compact,
        tooltip: tooltip,
        onPressed: onTap,
        icon: Icon(
          icon,
          size: 19,
          color: selected ? AppConstants.accent : Colors.white,
        ),
      );
}
