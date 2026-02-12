import 'package:flutter/material.dart';

import '../painters/altimeter_painter.dart';

class AltimeterWidget extends StatelessWidget {
  final double altitude;
  final double verticalSpeed;

  const AltimeterWidget({
    super.key,
    required this.altitude,
    required this.verticalSpeed,
  });

  @override
  Widget build(BuildContext context) {
    return Container(
      decoration: BoxDecoration(
        border: Border.all(color: Colors.cyan.withOpacity(0.5), width: 2),
        borderRadius: BorderRadius.circular(12),
      ),
      padding: const EdgeInsets.all(20),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          const Text(
            'ALTIMETER',
            style: TextStyle(
              color: Colors.cyan,
              fontSize: 18,
              fontWeight: FontWeight.bold,
              letterSpacing: 2,
            ),
            textAlign: TextAlign.center,
          ),
          const SizedBox(height: 20),
          Expanded(
            child: CustomPaint(
              painter: AltimeterPainter(altitude: altitude),
            ),
          ),
          const SizedBox(height: 10),
          const Text(
            'UNIT: M',
            style: TextStyle(color: Colors.cyan, fontSize: 14),
            textAlign: TextAlign.center,
          ),
          const SizedBox(height: 5),
          Text(
            '${verticalSpeed >= 0 ? '+' : ''}${verticalSpeed.toStringAsFixed(0).padLeft(4, '0')}m/min',
            style: const TextStyle(color: Colors.cyan, fontSize: 14),
            textAlign: TextAlign.center,
          ),
        ],
      ),
    );
  }
}
