import 'package:flutter/material.dart';

import '../../../../core/constants/app_constants.dart';

class ZoomSelector extends StatelessWidget {
  const ZoomSelector({
    required this.zoom,
    required this.minZoom,
    required this.maxZoom,
    required this.focalLength,
    required this.onZoom,
    required this.onFocalLength,
    super.key,
  });

  final double zoom;
  final double minZoom;
  final double maxZoom;
  final int focalLength;
  final ValueChanged<double> onZoom;
  final ValueChanged<int> onFocalLength;

  @override
  Widget build(BuildContext context) {
    final stops = AppConstants.zoomStops;
    return Column(
      children: [
        Row(
          mainAxisAlignment: MainAxisAlignment.center,
          children: stops.map((stop) {
            final enabled = stop >= minZoom && stop <= maxZoom;
            final selected = (zoom - stop).abs() < 0.13;
            return Padding(
              padding: const EdgeInsets.symmetric(horizontal: 7),
              child: GestureDetector(
                onTap: enabled ? () => onZoom(stop) : null,
                child: AnimatedContainer(
                  duration: const Duration(milliseconds: 160),
                  padding: const EdgeInsets.all(8),
                  decoration: BoxDecoration(
                    color: selected ? AppConstants.accent : Colors.black45,
                    shape: BoxShape.circle,
                  ),
                  child: Text(
                    '${stop}×',
                    style: TextStyle(
                      color: selected ? Colors.black : enabled ? Colors.white : Colors.white24,
                      fontSize: 11,
                      fontWeight: FontWeight.w500,
                    ),
                  ),
                ),
              ),
            );
          }).toList(),
        ),
        const SizedBox(height: 5),
        if (maxZoom > minZoom)
          SizedBox(
            width: 240,
            height: 30,
            child: Slider(
              value: zoom.clamp(minZoom, maxZoom),
              min: minZoom,
              max: maxZoom,
              onChanged: onZoom,
            ),
          ),
        SizedBox(
          height: 28,
          child: ListView(
            shrinkWrap: true,
            scrollDirection: Axis.horizontal,
            padding: const EdgeInsets.symmetric(horizontal: 30),
            children: AppConstants.focalLengths.map((length) {
              final selected = length == focalLength;
              final supported = length / 23.0 >= minZoom && length / 23.0 <= maxZoom;
              return GestureDetector(
                onTap: supported ? () => onFocalLength(length) : null,
                child: Padding(
                  padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
                  child: Text(
                    '${length}mm',
                    style: TextStyle(
                      color: selected
                          ? AppConstants.accent
                          : supported ? Colors.white38 : Colors.white12,
                      fontSize: 10,
                    ),
                  ),
                ),
              );
            }).toList(),
          ),
        ),
      ],
    );
  }
}
