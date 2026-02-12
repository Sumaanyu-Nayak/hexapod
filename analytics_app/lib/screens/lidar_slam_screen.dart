import 'package:flutter/material.dart';
import 'dart:math' as math;

class LidarSlamScreen extends StatefulWidget {
  const LidarSlamScreen({super.key});

  @override
  State<LidarSlamScreen> createState() => _LidarSlamScreenState();
}

class _LidarSlamScreenState extends State<LidarSlamScreen>
    with SingleTickerProviderStateMixin {
  late AnimationController _rotationController;
  double distanceTraveled = 31.04;
  int keyframes = 25;
  String mapPoints = "8.0K";
  String slamStatus = "Tracking";
  
  @override
  void initState() {
    super.initState();
    _rotationController = AnimationController(
      duration: const Duration(seconds: 20),
      vsync: this,
    )..repeat();
  }

  @override
  void dispose() {
    _rotationController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return Container(
      color: const Color(0xFF0A0E1A),
      child: Stack(
        children: [
          // 3D Visualization
          Center(
            child: AnimatedBuilder(
              animation: _rotationController,
              builder: (context, child) {
                return CustomPaint(
                  painter: LidarSlamPainter(
                    rotation: _rotationController.value * 2 * math.pi,
                  ),
                  size: Size.infinite,
                );
              },
            ),
          ),
          
          // Top Left - Distance
          Positioned(
            left: 20,
            top: 20,
            child: _buildInfoCard(
              'DISTANCE TRAVELED',
              '${distanceTraveled.toStringAsFixed(2)} m',
            ),
          ),
          
          // Top Right - SLAM Status
          Positioned(
            right: 20,
            top: 20,
            child: _buildStatusCard(),
          ),
          
          // Bottom Left - Stats
          Positioned(
            left: 20,
            bottom: 20,
            child: _buildStatsCard(),
          ),
          
          // Bottom Right - Legend
          Positioned(
            right: 20,
            bottom: 20,
            child: _buildLegend(),
          ),
        ],
      ),
    );
  }

  Widget _buildInfoCard(String label, String value) {
    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: Colors.black.withOpacity(0.7),
        border: Border.all(color: Colors.cyan.withOpacity(0.3), width: 1),
        borderRadius: BorderRadius.circular(8),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            label,
            style: const TextStyle(
              color: Colors.grey,
              fontSize: 10,
              letterSpacing: 1,
            ),
          ),
          const SizedBox(height: 4),
          Text(
            value,
            style: const TextStyle(
              color: Colors.white,
              fontSize: 32,
              fontWeight: FontWeight.bold,
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildStatusCard() {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 16),
      decoration: BoxDecoration(
        color: Colors.black.withOpacity(0.7),
        border: Border.all(color: Colors.green.withOpacity(0.5), width: 1),
        borderRadius: BorderRadius.circular(8),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          const Text(
            'SLAM STATUS',
            style: TextStyle(
              color: Colors.grey,
              fontSize: 10,
              letterSpacing: 1,
            ),
          ),
          const SizedBox(height: 8),
          Row(
            children: [
              Container(
                width: 8,
                height: 8,
                decoration: const BoxDecoration(
                  color: Colors.green,
                  shape: BoxShape.circle,
                ),
              ),
              const SizedBox(width: 8),
              Text(
                slamStatus,
                style: const TextStyle(
                  color: Colors.green,
                  fontSize: 24,
                  fontWeight: FontWeight.bold,
                ),
              ),
            ],
          ),
        ],
      ),
    );
  }

  Widget _buildStatsCard() {
    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: Colors.black.withOpacity(0.7),
        border: Border.all(color: Colors.cyan.withOpacity(0.3), width: 1),
        borderRadius: BorderRadius.circular(8),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          _buildStatRow('Keyframes', keyframes.toString()),
          const SizedBox(height: 8),
          _buildStatRow('Map Points', mapPoints),
        ],
      ),
    );
  }

  Widget _buildStatRow(String label, String value) {
    return Row(
      children: [
        Text(
          label,
          style: const TextStyle(
            color: Colors.grey,
            fontSize: 12,
          ),
        ),
        const SizedBox(width: 40),
        Text(
          value,
          style: const TextStyle(
            color: Colors.white,
            fontSize: 14,
            fontWeight: FontWeight.bold,
          ),
        ),
      ],
    );
  }

  Widget _buildLegend() {
    return Container(
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(
        color: Colors.black.withOpacity(0.7),
        border: Border.all(color: Colors.cyan.withOpacity(0.3), width: 1),
        borderRadius: BorderRadius.circular(8),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        mainAxisSize: MainAxisSize.min,
        children: [
          _buildLegendItem(Colors.green, 'Trajectory'),
          const SizedBox(height: 6),
          _buildLegendItem(Colors.white.withOpacity(0.7), 'Keyframe'),
          const SizedBox(height: 6),
          _buildLegendItem(Colors.cyan, 'Current Pos'),
          const SizedBox(height: 6),
          _buildLegendItem(Colors.amber, 'Height'),
        ],
      ),
    );
  }

  Widget _buildLegendItem(Color color, String label) {
    return Row(
      children: [
        Container(
          width: 12,
          height: 2,
          color: color,
        ),
        const SizedBox(width: 8),
        Text(
          label,
          style: const TextStyle(
            color: Colors.white,
            fontSize: 11,
          ),
        ),
      ],
    );
  }
}

class LidarSlamPainter extends CustomPainter {
  final double rotation;

  LidarSlamPainter({required this.rotation});

  @override
  void paint(Canvas canvas, Size size) {
    final center = Offset(size.width / 2, size.height / 2);
    
    // Draw grid
    _drawGrid(canvas, size, center);
    
    // Draw point cloud
    _drawPointCloud(canvas, center);
    
    // Draw trajectory
    _drawTrajectory(canvas, center);
    
    // Draw current position
    _drawCurrentPosition(canvas, center);
  }

  void _drawGrid(Canvas canvas, Size size, Offset center) {
    final gridPaint = Paint()
      ..color = Colors.cyan.withOpacity(0.15)
      ..strokeWidth = 1;

    // 3D perspective grid
    final gridSize = 30;
    final spacing = 20.0;
    
    for (int i = -gridSize; i <= gridSize; i++) {
      // Horizontal lines
      final y1 = center.dy + i * spacing - 100;
      final y2 = center.dy + i * spacing + 100;
      
      canvas.drawLine(
        Offset(center.dx - gridSize * spacing, y1),
        Offset(center.dx + gridSize * spacing, y2),
        gridPaint,
      );
      
      // Vertical lines
      final x = center.dx + i * spacing;
      canvas.drawLine(
        Offset(x, center.dy - gridSize * spacing - 100),
        Offset(x, center.dy + gridSize * spacing + 100),
        gridPaint,
      );
    }
  }

  void _drawPointCloud(Canvas canvas, Offset center) {
    final random = math.Random(42);
    
    // Generate point cloud data
    for (int i = 0; i < 8000; i++) {
      final angle = random.nextDouble() * 2 * math.pi;
      final radius = random.nextDouble() * 200 + 50;
      final height = (random.nextDouble() - 0.5) * 100;
      
      final x = center.dx + math.cos(angle + rotation * 0.2) * radius;
      final y = center.dy + math.sin(angle + rotation * 0.2) * radius * 0.5 + height * 0.3;
      
      // Color based on height
      final colorValue = ((height + 50) / 100).clamp(0.0, 1.0);
      final color = Color.lerp(
        Colors.blue.withOpacity(0.6),
        Colors.yellow.withOpacity(0.6),
        colorValue,
      )!;
      
      final pointPaint = Paint()
        ..color = color
        ..strokeWidth = 1.5;
      
      canvas.drawCircle(Offset(x, y), 0.8, pointPaint);
    }
  }

  void _drawTrajectory(Canvas canvas, Offset center) {
    // Define trajectory path points
    final trajectoryPoints = [
      Offset(center.dx - 150, center.dy + 100),
      Offset(center.dx - 100, center.dy + 50),
      Offset(center.dx - 50, center.dy + 20),
      Offset(center.dx, center.dy),
      Offset(center.dx + 50, center.dy - 30),
      Offset(center.dx + 100, center.dy - 80),
      Offset(center.dx + 150, center.dy - 120),
    ];
    
    // Draw green trajectory line
    final trajectoryPaint = Paint()
      ..color = Colors.green
      ..strokeWidth = 3
      ..style = PaintingStyle.stroke;
    
    final path = Path();
    path.moveTo(trajectoryPoints[0].dx, trajectoryPoints[0].dy);
    
    for (int i = 1; i < trajectoryPoints.length; i++) {
      path.lineTo(trajectoryPoints[i].dx, trajectoryPoints[i].dy);
    }
    
    canvas.drawPath(path, trajectoryPaint);
    
    // Draw keyframe points
    final keyframePaint = Paint()
      ..color = Colors.white.withOpacity(0.7)
      ..style = PaintingStyle.fill;
    
    for (final point in trajectoryPoints) {
      canvas.drawCircle(point, 4, keyframePaint);
      canvas.drawCircle(
        point,
        6,
        Paint()
          ..color = Colors.white.withOpacity(0.3)
          ..style = PaintingStyle.stroke
          ..strokeWidth = 2,
      );
    }
  }

  void _drawCurrentPosition(Canvas canvas, Offset center) {
    final currentPos = Offset(center.dx + 150, center.dy - 120);
    
    // Draw current position marker
    final currentPosPaint = Paint()
      ..color = Colors.cyan
      ..style = PaintingStyle.fill;
    
    canvas.drawCircle(currentPos, 8, currentPosPaint);
    canvas.drawCircle(
      currentPos,
      12,
      Paint()
        ..color = Colors.cyan.withOpacity(0.5)
        ..style = PaintingStyle.stroke
        ..strokeWidth = 2,
    );
    
    // Draw direction arrow
    final arrowPaint = Paint()
      ..color = Colors.green
      ..strokeWidth = 3
      ..style = PaintingStyle.stroke;
    
    final arrowEnd = Offset(
      currentPos.dx + math.cos(-math.pi / 4) * 40,
      currentPos.dy + math.sin(-math.pi / 4) * 40,
    );
    
    canvas.drawLine(currentPos, arrowEnd, arrowPaint);
    
    // Arrow head
    final arrowHeadPath = Path();
    arrowHeadPath.moveTo(arrowEnd.dx, arrowEnd.dy);
    arrowHeadPath.lineTo(
      arrowEnd.dx - 10,
      arrowEnd.dy + 5,
    );
    arrowHeadPath.moveTo(arrowEnd.dx, arrowEnd.dy);
    arrowHeadPath.lineTo(
      arrowEnd.dx + 5,
      arrowEnd.dy + 10,
    );
    
    canvas.drawPath(arrowHeadPath, arrowPaint);
  }

  @override
  bool shouldRepaint(LidarSlamPainter oldDelegate) =>
      oldDelegate.rotation != rotation;
}
