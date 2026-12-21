import 'package:flutter/material.dart';

import '../../../../core/constants/app_constants.dart';
import '../../data/camera_engine.dart';

class ProControlsPanel extends StatelessWidget {
  const ProControlsPanel({required this.engine, super.key});

  final CameraEngine engine;

  @override
  Widget build(BuildContext context) {
    final caps = engine.capabilities;
    if (caps == null || !caps.available || !caps.manualSensor) {
      return const Padding(
        padding: EdgeInsets.symmetric(horizontal: 18, vertical: 10),
        child: Text(
          'This camera does not expose full manual sensor controls through Camera2.',
          textAlign: TextAlign.center,
          style: TextStyle(color: Colors.white54, fontSize: 10),
        ),
      );
    }
    final isoMin = caps.isoMin ?? 50;
    final isoMax = caps.isoMax ?? 3200;
    final exposureMin = caps.exposureMinNs ?? 100000;
    final exposureMax = caps.exposureMaxNs ?? 1000000000;
    final focusMax = caps.minimumFocusDistance ?? 0;
    return Container(
      width: double.infinity,
      margin: const EdgeInsets.fromLTRB(12, 4, 12, 8),
      padding: const EdgeInsets.fromLTRB(12, 8, 12, 10),
      decoration: BoxDecoration(
        color: AppConstants.panel,
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: Colors.white12),
      ),
      child: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          Row(
            children: [
              Expanded(
                child: _ProSlider(
                  label: 'ISO',
                  valueLabel: engine.proIso.toString(),
                  value: engine.proIso.toDouble().clamp(isoMin.toDouble(), isoMax.toDouble()),
                  minimum: isoMin.toDouble(),
                  maximum: isoMax.toDouble(),
                  onChanged: (value) => engine.setProManualSettings(iso: value.round()),
                ),
              ),
              const SizedBox(width: 12),
              Expanded(
                child: _ProSlider(
                  label: 'SHUTTER',
                  valueLabel: _shutterLabel(engine.proExposureTimeNs),
                  value: engine.proExposureTimeNs.toDouble().clamp(exposureMin.toDouble(), exposureMax.toDouble()),
                  minimum: exposureMin.toDouble(),
                  maximum: exposureMax.toDouble(),
                  onChanged: (value) => engine.setProManualSettings(exposureTimeNs: value.round()),
                ),
              ),
            ],
          ),
          Row(
            children: [
              Expanded(
                child: _ProSlider(
                  label: 'WB',
                  valueLabel: '${engine.proKelvin}K',
                  value: engine.proKelvin.toDouble(),
                  minimum: 2000,
                  maximum: 9000,
                  onChanged: (value) => engine.setProManualSettings(kelvin: value.round()),
                ),
              ),
              const SizedBox(width: 12),
              Expanded(
                child: _ProSlider(
                  label: 'FOCUS',
                  valueLabel: engine.proFocusDistance.toStringAsFixed(1),
                  value: engine.proFocusDistance.clamp(0.0, focusMax),
                  minimum: 0,
                  maximum: focusMax,
                  onChanged: focusMax > 0
                      ? (value) => engine.setProManualSettings(focusDistance: value)
                      : null,
                ),
              ),
            ],
          ),
          if (caps.raw)
            Align(
              alignment: Alignment.centerRight,
              child: TextButton.icon(
                onPressed: engine.busy ? null : engine.captureRaw,
                icon: const Icon(Icons.raw_on, size: 17),
                label: const Text('CAPTURE DNG'),
              ),
            ),
        ],
      ),
    );
  }

  String _shutterLabel(int nanoseconds) {
    if (nanoseconds >= 1000000000) {
      return '${(nanoseconds / 1000000000).toStringAsFixed(1)}s';
    }
    final denominator = (1000000000 / nanoseconds).round();
    return '1/$denominator';
  }
}

class _ProSlider extends StatelessWidget {
  const _ProSlider({
    required this.label,
    required this.valueLabel,
    required this.value,
    required this.minimum,
    required this.maximum,
    required this.onChanged,
  });

  final String label;
  final String valueLabel;
  final double value;
  final double minimum;
  final double maximum;
  final ValueChanged<double>? onChanged;

  @override
  Widget build(BuildContext context) => Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Text(label, style: const TextStyle(fontSize: 9, color: Colors.white54, letterSpacing: 1)),
              const Spacer(),
              Text(valueLabel, style: const TextStyle(fontSize: 10, color: AppConstants.accent)),
            ],
          ),
          Slider(
            value: maximum <= minimum ? minimum : value.clamp(minimum, maximum),
            min: minimum,
            max: maximum <= minimum ? minimum + 1 : maximum,
            onChanged: onChanged,
          ),
        ],
      );
}
