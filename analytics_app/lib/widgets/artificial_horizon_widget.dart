import 'package:flutter/material.dart';

import '../painters/horizon_painter.dart';

class ArtificialHorizonWidget extends StatelessWidget {
  final double pitch;
  final double roll;

  const ArtificialHorizonWidget({
    super.key,
    required this.pitch,
    required this.roll,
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
            'ARTIFICIAL HORIZON',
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
              painter: HorizonPainter(pitch: pitch, roll: roll),
            ),
          ),
          const SizedBox(height: 10),
          Text(
            'PITCH: ${pitch.toInt()}°  ROLL: ${roll.toInt()}°',
            style: const TextStyle(color: Colors.cyan, fontSize: 14),
            textAlign: TextAlign.center,
          ),
        ],
      ),
    );
  }
}
