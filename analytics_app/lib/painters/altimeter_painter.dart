import 'package:flutter/material.dart';

class AltimeterPainter extends CustomPainter {
  final double altitude;

  AltimeterPainter({required this.altitude});

  @override
  void paint(Canvas canvas, Size size) {
    final paint = Paint()
      ..color = Colors.cyan
      ..strokeWidth = 2
      ..style = PaintingStyle.stroke;

    final textPainter = TextPainter(
      textDirection: TextDirection.ltr,
    );

    // Draw scale markers
    for (int i = 160; i <= 260; i += 10) {
      final y = size.height * (1 - (i - 160) / 100);
      
      canvas.drawLine(
        Offset(size.width * 0.1, y),
        Offset(size.width * 0.3, y),
        paint,
      );

      textPainter.text = TextSpan(
        text: i.toString(),
        style: const TextStyle(color: Colors.cyan, fontSize: 12),
      );
      textPainter.layout();
      textPainter.paint(canvas, Offset(size.width * 0.35, y - 6));
    }

    // Draw altitude indicator
    final altY = size.height * (1 - (altitude - 160) / 100);
    final rect = RRect.fromRectAndRadius(
      Rect.fromLTWH(size.width * 0.05, altY - 15, size.width * 0.9, 30),
      const Radius.circular(4),
    );
    
    canvas.drawRRect(rect, Paint()..color = Colors.cyan.withOpacity(0.3));
    canvas.drawRRect(rect, paint);

    textPainter.text = TextSpan(
      text: altitude.toInt().toString(),
      style: const TextStyle(
        color: Colors.cyan,
        fontSize: 18,
        fontWeight: FontWeight.bold,
      ),
    );
    textPainter.layout();
    textPainter.paint(
      canvas,
      Offset(size.width * 0.15, altY - 9),
    );
  }

  @override
  bool shouldRepaint(AltimeterPainter oldDelegate) =>
      oldDelegate.altitude != altitude;
}
