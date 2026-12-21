import 'dart:math' as math;

import 'package:flutter/material.dart';

import '../../../../core/constants/app_constants.dart';

class GridPainter extends CustomPainter {
  const GridPainter();

  @override
  void paint(Canvas canvas, Size size) {
    final paint = Paint()
      ..color = Colors.white.withValues(alpha: 0.36)
      ..strokeWidth = 0.65;
    for (var i = 1; i < 3; i++) {
      final x = size.width * i / 3;
      final y = size.height * i / 3;
      canvas.drawLine(Offset(x, 0), Offset(x, size.height), paint);
      canvas.drawLine(Offset(0, y), Offset(size.width, y), paint);
    }
  }

  @override
  bool shouldRepaint(covariant GridPainter oldDelegate) => false;
}

class FocusReticle extends StatelessWidget {
  const FocusReticle({super.key});

  @override
  Widget build(BuildContext context) => AnimatedContainer(
        duration: const Duration(milliseconds: 180),
        width: 52,
        height: 52,
        decoration: BoxDecoration(
          border: Border.all(color: AppConstants.accent, width: 1.2),
          borderRadius: BorderRadius.circular(3),
        ),
        child: const Center(child: Icon(Icons.add, color: AppConstants.accent, size: 13)),
      );
}

class LevelIndicator extends StatelessWidget {
  const LevelIndicator({required this.angle, super.key});
  final double angle;

  @override
  Widget build(BuildContext context) => Center(
        child: Transform.rotate(
          angle: angle,
          child: Container(width: 120, height: 2, color: Colors.white70),
        ),
      );
}

class HistogramOverlay extends StatelessWidget {
  const HistogramOverlay({super.key});

  @override
  Widget build(BuildContext context) => Container(
        width: 106,
        height: 48,
        padding: const EdgeInsets.all(5),
        decoration: BoxDecoration(
          color: Colors.black.withValues(alpha: 0.6),
          borderRadius: BorderRadius.circular(5),
        ),
        child: Row(
          crossAxisAlignment: CrossAxisAlignment.end,
          children: List<Widget>.generate(20, (index) {
            final height = (math.sin(index * 0.52).abs() * 0.55 + 0.22) * 34;
            return Expanded(
              child: Container(
                height: height,
                margin: const EdgeInsets.symmetric(horizontal: 0.7),
                color: Colors.white70,
              ),
            );
          }),
        ),
      );
}

class ExposureRail extends StatelessWidget {
  const ExposureRail({
    required this.value,
    required this.minimum,
    required this.maximum,
    required this.onChanged,
    super.key,
  });

  final double value;
  final double minimum;
  final double maximum;
  final ValueChanged<double> onChanged;

  @override
  Widget build(BuildContext context) {
    if (maximum <= minimum) return const SizedBox.shrink();
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 4, vertical: 8),
      decoration: BoxDecoration(
        color: Colors.black.withValues(alpha: 0.48),
        borderRadius: BorderRadius.circular(20),
      ),
      child: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          const Icon(Icons.wb_sunny_outlined, size: 15, color: Colors.white70),
          SizedBox(
            height: 150,
            child: RotatedBox(
              quarterTurns: 3,
              child: SizedBox(
                width: 140,
                child: Slider(
                  min: minimum,
                  max: maximum,
                  value: value.clamp(minimum, maximum),
                  onChanged: onChanged,
                ),
              ),
            ),
          ),
          Text(
            '${value >= 0 ? '+' : ''}${value.toStringAsFixed(1)}',
            style: const TextStyle(fontSize: 9, color: Colors.white70),
          ),
        ],
      ),
    );
  }
}

class DocumentFrameOverlay extends StatelessWidget {
  const DocumentFrameOverlay({super.key});

  @override
  Widget build(BuildContext context) => Center(
        child: FractionallySizedBox(
          widthFactor: 0.82,
          heightFactor: 0.68,
          child: DecoratedBox(
            decoration: BoxDecoration(
              border: Border.all(color: Colors.white70, width: 1.4),
              borderRadius: BorderRadius.circular(12),
            ),
            child: const Align(
              alignment: Alignment.bottomCenter,
              child: Padding(
                padding: EdgeInsets.all(12),
                child: Text(
                  'ALIGN DOCUMENT WITHIN FRAME',
                  style: TextStyle(fontSize: 9, letterSpacing: 1.5, color: Colors.white70),
                ),
              ),
            ),
          ),
        ),
      );
}
