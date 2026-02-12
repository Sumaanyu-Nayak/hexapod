import 'package:flutter/material.dart';
import 'dart:math' as math;
import 'dart:ui' as ui;

class CompassPainter extends CustomPainter {
  final double heading;

  CompassPainter({required this.heading});

  @override
  void paint(Canvas canvas, Size size) {
    final center = Offset(size.width / 2, size.height / 2);
    final radius = math.min(size.width, size.height) / 2 * 0.8;

    // Draw outer circle
    canvas.drawCircle(
      center,
      radius,
      Paint()
        ..color = Colors.black
        ..style = PaintingStyle.fill,
    );
    
    canvas.drawCircle(
      center,
      radius,
      Paint()
        ..color = Colors.cyan.withOpacity(0.5)
        ..strokeWidth = 2
        ..style = PaintingStyle.stroke,
    );

    canvas.save();
    canvas.translate(center.dx, center.dy);
    canvas.rotate(-heading * math.pi / 180);

    final textPainter = TextPainter(textDirection: TextDirection.ltr);

    // Draw degree markers
    for (int i = 0; i < 360; i += 30) {
      canvas.save();
      canvas.rotate(i * math.pi / 180);

      final isCardinal = i % 90 == 0;
      final markerLength = isCardinal ? 15.0 : 10.0;

      canvas.drawLine(
        Offset(0, -radius),
        Offset(0, -radius + markerLength),
        Paint()
          ..color = Colors.cyan
          ..strokeWidth = isCardinal ? 2 : 1,
      );

      if (isCardinal) {
        final label = ['N', 'E', 'S', 'W'][i ~/ 90];
        textPainter.text = TextSpan(
          text: label,
          style: const TextStyle(
            color: Colors.cyan,
            fontSize: 16,
            fontWeight: FontWeight.bold,
          ),
        );
        textPainter.layout();
        canvas.save();
        canvas.rotate(-i * math.pi / 180);
        textPainter.paint(
          canvas,
          Offset(-textPainter.width / 2, -radius + markerLength + 5),
        );
        canvas.restore();
      } else {
        textPainter.text = TextSpan(
          text: i.toString(),
          style: const TextStyle(color: Colors.cyan, fontSize: 10),
        );
        textPainter.layout();
        canvas.save();
        canvas.rotate(-i * math.pi / 180);
        textPainter.paint(
          canvas,
          Offset(-textPainter.width / 2, -radius + markerLength + 2),
        );
        canvas.restore();
      }

      canvas.restore();
    }

    canvas.restore();

    // Draw north pointer
    final pointerPaint = Paint()
      ..color = Colors.red
      ..style = PaintingStyle.fill;
    
    final pointerPath = ui.Path()
      ..moveTo(center.dx, center.dy - radius * 0.3)
      ..lineTo(center.dx - 8, center.dy - radius * 0.1)
      ..lineTo(center.dx, center.dy - radius * 0.15)
      ..lineTo(center.dx + 8, center.dy - radius * 0.1)
      ..close();
    
    canvas.drawPath(pointerPath, pointerPaint);
    
    // Draw center dot
    canvas.drawCircle(center, 4, Paint()..color = Colors.cyan);
  }

  @override
  bool shouldRepaint(CompassPainter oldDelegate) =>
      oldDelegate.heading != heading;
}
