import 'package:flutter/material.dart';
import 'dart:math' as math;
import 'dart:ui' as ui;

class HorizonPainter extends CustomPainter {
  final double pitch;
  final double roll;

  HorizonPainter({required this.pitch, required this.roll});

  @override
  void paint(Canvas canvas, Size size) {
    final center = Offset(size.width / 2, size.height / 2);
    final radius = math.min(size.width, size.height) / 2;

    // Draw background
    final skyPaint = Paint()..color = const Color(0xFF3399FF);
    final groundPaint = Paint()..color = const Color(0xFFB85C38);

    canvas.save();
    canvas.translate(center.dx, center.dy);
    canvas.rotate(roll * math.pi / 180);

    final pitchOffset = pitch * radius / 30;

    final path = ui.Path()
      ..addRect(Rect.fromLTWH(-radius, -radius - pitchOffset, radius * 2, radius));
    canvas.drawPath(path, skyPaint);

    final groundPath = ui.Path()
      ..addRect(Rect.fromLTWH(-radius, -pitchOffset, radius * 2, radius * 2));
    canvas.drawPath(groundPath, groundPaint);

    // Draw horizon line
    final linePaint = Paint()
      ..color = Colors.cyan
      ..strokeWidth = 3;
    canvas.drawLine(
      Offset(-radius, -pitchOffset),
      Offset(radius, -pitchOffset),
      linePaint,
    );

    // Draw pitch markers
    final textPainter = TextPainter(textDirection: TextDirection.ltr);
    for (int i = -20; i <= 20; i += 10) {
      if (i == 0) continue;
      final y = -pitchOffset - (i * radius / 30);
      
      canvas.drawLine(
        Offset(-radius * 0.3, y),
        Offset(-radius * 0.1, y),
        Paint()..color = Colors.cyan..strokeWidth = 2,
      );
      canvas.drawLine(
        Offset(radius * 0.1, y),
        Offset(radius * 0.3, y),
        Paint()..color = Colors.cyan..strokeWidth = 2,
      );

      textPainter.text = TextSpan(
        text: i.abs().toString(),
        style: const TextStyle(color: Colors.cyan, fontSize: 10),
      );
      textPainter.layout();
      textPainter.paint(canvas, Offset(-radius * 0.45, y - 5));
      textPainter.paint(canvas, Offset(radius * 0.35, y - 5));
    }

    canvas.restore();

    // Draw center crosshair
    final crossPaint = Paint()
      ..color = Colors.cyan
      ..strokeWidth = 3;
    canvas.drawLine(
      Offset(center.dx - 30, center.dy),
      Offset(center.dx - 10, center.dy),
      crossPaint,
    );
    canvas.drawLine(
      Offset(center.dx + 10, center.dy),
      Offset(center.dx + 30, center.dy),
      crossPaint,
    );
    canvas.drawCircle(center, 3, Paint()..color = Colors.cyan);
  }

  @override
  bool shouldRepaint(HorizonPainter oldDelegate) =>
      oldDelegate.pitch != pitch || oldDelegate.roll != roll;
}
