import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:hexapod_remote/services/websocket_service.dart';
import 'package:hexapod_remote/widgets/auth_gate.dart';
import 'dart:math' as math;

void main() {
  WidgetsFlutterBinding.ensureInitialized();
  SystemChrome.setPreferredOrientations([
    DeviceOrientation.landscapeLeft,
    DeviceOrientation.landscapeRight,
  ]).then((_) {
    runApp(const RemoteApp());
  });
}

class RemoteApp extends StatelessWidget {
  const RemoteApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      debugShowCheckedModeBanner: false,
      title: 'Controller',
      theme: ThemeData(
        brightness: Brightness.dark,
        scaffoldBackgroundColor: const Color(0xFF1a2332),
        useMaterial3: true,
      ),
      home: const AuthGate(
        child: RemoteScreen(),
      ),
    );
  }
}

class RemoteScreen extends StatefulWidget {
  const RemoteScreen({super.key});

  @override
  State<RemoteScreen> createState() => _RemoteScreenState();
}

class _RemoteScreenState extends State<RemoteScreen> {
  final WebSocketService _wsService = WebSocketService();
  bool _isConnected = false;
  String _deviceName = 'Shatapadi V1';
  bool _isArmed = false;
  final List<String> _consoleMessages = [];
  
  // Joystick positions (-1.0 to 1.0)
  double _steeringX = 0.0;
  double _steeringY = 0.0;
  double _throttleX = 0.0;
  double _throttleY = 0.0;
  
  // Power percentage (0-100)
  int _powerPercent = 0;

  @override
  void initState() {
    super.initState();
    _wsService.connectionStream.listen((connected) {
      setState(() {
        _isConnected = connected;
      });
      _addConsoleMessage(connected ? 'Connected to WebSocket' : 'Disconnected from WebSocket');
    });
    
    _wsService.messageStream.listen((message) {
      _addConsoleMessage('Received: $message');
    });
  }
  
  void _addConsoleMessage(String message) {
    final timestamp = DateTime.now().toString().substring(11, 19);
    setState(() {
      _consoleMessages.add('[$timestamp] $message');
      if (_consoleMessages.length > 100) {
        _consoleMessages.removeAt(0);
      }
    });
  }

  @override
  void dispose() {
    _wsService.dispose();
    super.dispose();
  }

  void _sendStateUpdate() {
    final data = {
      'timestamp': DateTime.now().millisecondsSinceEpoch,
      'steering': {'x': _steeringX, 'y': _steeringY},
      'throttle': {'x': _throttleX, 'y': _throttleY},
      'power': _powerPercent,
      'armed': _isArmed,
    };
    _wsService.sendData(data);
  }

  void _toggleArmed() {
    if (_isConnected) {
      setState(() {
        _isArmed = !_isArmed;
      });
      _sendStateUpdate();
    }
  }

  void _updateSteering(double x, double y) {
    setState(() {
      _steeringX = x;
      _steeringY = y;
      _calculatePower();
    });
    _sendStateUpdate();
  }

  void _updateThrottle(double x, double y) {
    setState(() {
      _throttleX = x;
      _throttleY = y;
      _calculatePower();
    });
    _sendStateUpdate();
  }

  void _calculatePower() {
    // Calculate power based on throttle Y axis
    final throttleMagnitude = math.sqrt(_throttleX * _throttleX + _throttleY * _throttleY);
    setState(() {
      _powerPercent = (throttleMagnitude * 100).round().clamp(0, 100);
    });
  }

  String _getSteeringLabel() {
    if (_steeringX.abs() < 0.1) return '\u2014 0%';
    if (_steeringX > 0) return 'R ${(_steeringX * 100).round()}%';
    return 'L ${(_steeringX.abs() * 100).round()}%';
  }

  String _getThrottleLabel() {
    if (_throttleY.abs() < 0.1) return '\u2014 0%';
    if (_throttleY > 0) return 'REV ${(_throttleY * 100).round()}%';
    return 'FWD ${(_throttleY.abs() * 100).round()}%';
  }

  Future<void> _toggleConnection() async {
    if (_isConnected) {
      _wsService.disconnect();
    } else {
      try {
        await _wsService.connect('ws://192.168.0.155:8765');
      } catch (e) {
        if (!mounted) return;
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text('Connection failed: $e')),
        );
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: SafeArea(
        child: Column(
          children: [
            // Top Bar
            Padding(
              padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 12),
              child: Row(
                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                children: [
                  // Left: RC Controller badge
                  Row(
                    children: [
                      Container(
                        padding: const EdgeInsets.all(8),
                        decoration: BoxDecoration(
                          color: const Color(0xFF0d4a4a),
                          borderRadius: BorderRadius.circular(8),
                        ),
                        child: const Text(
                          'RC',
                          style: TextStyle(
                            color: Color(0xFF00d4d4),
                            fontWeight: FontWeight.bold,
                            fontSize: 16,
                          ),
                        ),
                      ),
                      const SizedBox(width: 12),
                      const Text(
                        'Controller',
                        style: TextStyle(
                          color: Colors.white,
                          fontSize: 18,
                          fontWeight: FontWeight.w500,
                        ),
                      ),
                    ],
                  ),
                  // Center: Device status and Arm button
                  Row(
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      // Device status
                      Container(
                        padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 8),
                        decoration: BoxDecoration(
                          color: _isConnected ? const Color(0xFF0d4a3a) : const Color(0xFF4a0d0d),
                          borderRadius: BorderRadius.circular(20),
                          border: Border.all(
                            color: _isConnected ? const Color(0xFF00d48c) : const Color(0xFFd40000),
                            width: 1.5,
                          ),
                        ),
                        child: Row(
                          mainAxisSize: MainAxisSize.min,
                          children: [
                            Icon(
                              _isConnected ? Icons.bluetooth_connected : Icons.bluetooth_disabled,
                              color: _isConnected ? const Color(0xFF00d48c) : const Color(0xFFd40000),
                              size: 18,
                            ),
                            const SizedBox(width: 8),
                            Text(
                              _isConnected ? _deviceName : 'Disconnected',
                              style: TextStyle(
                                color: _isConnected ? const Color(0xFF00d48c) : const Color(0xFFd40000),
                                fontSize: 14,
                                fontWeight: FontWeight.w600,
                              ),
                            ),
                          ],
                        ),
                      ),
                      const SizedBox(width: 12),
                      // Arm status button
                      GestureDetector(
                        onTap: _toggleArmed,
                        child: Container(
                          padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 8),
                          decoration: BoxDecoration(
                            color: _isArmed ? const Color(0xFF4a3a0d) : const Color(0xFF2a2a2a),
                            borderRadius: BorderRadius.circular(20),
                            border: Border.all(
                              color: _isArmed ? const Color(0xFFffa500) : const Color(0xFF555555),
                              width: 1.5,
                            ),
                          ),
                          child: Row(
                            mainAxisSize: MainAxisSize.min,
                            children: [
                              Icon(
                                _isArmed ? Icons.electric_bolt : Icons.block,
                                color: _isArmed ? const Color(0xFFffa500) : const Color(0xFF888888),
                                size: 18,
                              ),
                              const SizedBox(width: 8),
                              Text(
                                _isArmed ? 'ARMED' : 'DISARMED',
                                style: TextStyle(
                                  color: _isArmed ? const Color(0xFFffa500) : const Color(0xFF888888),
                                  fontSize: 14,
                                  fontWeight: FontWeight.w600,
                                ),
                              ),
                            ],
                          ),
                        ),
                      ),
                    ],
                  ),
                  // Right: Settings icon
                  IconButton(
                    onPressed: () {
                      Navigator.push(
                        context,
                        MaterialPageRoute(
                          builder: (context) => ConsolePage(messages: _consoleMessages),
                        ),
                      );
                    },
                    icon: const Icon(Icons.settings, color: Colors.white70),
                  ),
                ],
              ),
            ),
            // Main content area
            Expanded(
              child: LayoutBuilder(
                builder: (context, constraints) {
                  final height = constraints.maxHeight;
                  final joystickSize = (height * 0.5).clamp(150.0, 250.0);
                  
                  return Row(
                    mainAxisAlignment: MainAxisAlignment.spaceEvenly,
                    children: [
                      // Left: Steering Joystick
                      Column(
                        mainAxisAlignment: MainAxisAlignment.center,
                        children: [
                          Text(
                            'STEERING',
                            style: TextStyle(
                              color: Colors.white.withOpacity(0.5),
                              fontSize: 14,
                              letterSpacing: 2,
                              fontWeight: FontWeight.w500,
                            ),
                          ),
                          const SizedBox(height: 20),
                          Joystick(
                            size: joystickSize,
                            onChanged: _updateSteering,
                          ),
                          const SizedBox(height: 20),
                          Text(
                            _getSteeringLabel(),
                            style: const TextStyle(
                              color: Colors.white,
                              fontSize: 20,
                              fontWeight: FontWeight.bold,
                            ),
                          ),
                        ],
                      ),
                      // Center: Power Gauge and Connect Button
                      Flexible(
                        child: Column(
                          mainAxisAlignment: MainAxisAlignment.center,
                          mainAxisSize: MainAxisSize.min,
                          children: [
                            // Power gauge
                            PowerGauge(percentage: _powerPercent),
                            const SizedBox(height: 12),
                            // Connect/Disconnect button
                            GestureDetector(
                              onTap: _toggleConnection,
                              child: Container(
                                width: 110,
                                height: 75,
                                decoration: BoxDecoration(
                                  color: const Color(0xFF1a2f3f),
                                  borderRadius: BorderRadius.circular(12),
                                  border: Border.all(
                                    color: const Color(0xFF00d4d4),
                                    width: 2,
                                  ),
                                ),
                                child: Column(
                                  mainAxisAlignment: MainAxisAlignment.center,
                                  children: [
                                    Icon(
                                      Icons.power_settings_new,
                                      color: const Color(0xFF00d4d4),
                                      size: 32,
                                    ),
                                    const SizedBox(height: 4),
                                    Text(
                                      _isConnected ? 'DISCONNECT' : 'CONNECT',
                                      style: TextStyle(
                                        color: Colors.white.withOpacity(0.7),
                                        fontSize: 9,
                                        letterSpacing: 0.5,
                                      ),
                                    ),
                                  ],
                                ),
                              ),
                            ),
                          ],
                        ),
                      ),
                      // Right: Throttle Joystick
                      Column(
                        mainAxisAlignment: MainAxisAlignment.center,
                        children: [
                          Text(
                            'THROTTLE',
                            style: TextStyle(
                              color: Colors.white.withOpacity(0.5),
                              fontSize: 14,
                              letterSpacing: 2,
                              fontWeight: FontWeight.w500,
                            ),
                          ),
                          const SizedBox(height: 20),
                          Joystick(
                            size: joystickSize,
                            onChanged: _updateThrottle,
                          ),
                          const SizedBox(height: 20),
                          Text(
                            _getThrottleLabel(),
                            style: const TextStyle(
                              color: Colors.white,
                              fontSize: 20,
                              fontWeight: FontWeight.bold,
                            ),
                          ),
                        ],
                      ),
                    ],
                  );
                },
              ),
            ),
          ],
        ),
      ),
    );
  }
}

// Joystick Widget
class Joystick extends StatefulWidget {
  final double size;
  final Function(double x, double y) onChanged;

  const Joystick({super.key, required this.size, required this.onChanged});

  @override
  State<Joystick> createState() => _JoystickState();
}

class _JoystickState extends State<Joystick> {
  double _x = 0.0;
  double _y = 0.0;

  void _updatePosition(Offset localPosition) {
    final center = widget.size / 2;
    final dx = localPosition.dx - center;
    final dy = localPosition.dy - center;
    final distance = math.sqrt(dx * dx + dy * dy);
    final maxDistance = center * 0.7;

    if (distance > maxDistance) {
      final angle = math.atan2(dy, dx);
      setState(() {
        _x = (math.cos(angle) * maxDistance / center).clamp(-1.0, 1.0);
        _y = (math.sin(angle) * maxDistance / center).clamp(-1.0, 1.0);
      });
    } else {
      setState(() {
        _x = (dx / center).clamp(-1.0, 1.0);
        _y = (dy / center).clamp(-1.0, 1.0);
      });
    }
    widget.onChanged(_x, _y);
  }

  void _resetPosition() {
    setState(() {
      _x = 0.0;
      _y = 0.0;
    });
    widget.onChanged(0.0, 0.0);
  }

  @override
  Widget build(BuildContext context) {
    final center = widget.size / 2;
    final thumbX = center + (_x * center * 0.7);
    final thumbY = center + (_y * center * 0.7);

    return GestureDetector(
      onPanUpdate: (details) => _updatePosition(details.localPosition),
      onPanEnd: (_) => _resetPosition(),
      child: Container(
        width: widget.size,
        height: widget.size,
        decoration: BoxDecoration(
          shape: BoxShape.circle,
          gradient: const RadialGradient(
            colors: [
              Color(0xFF2a3a4a),
              Color(0xFF1a2a3a),
            ],
          ),
          border: Border.all(color: const Color(0xFF3a4a5a), width: 2),
        ),
        child: Stack(
          children: [
            // Thumb
            Positioned(
              left: thumbX - 35,
              top: thumbY - 35,
              child: Container(
                width: 70,
                height: 70,
                decoration: BoxDecoration(
                  shape: BoxShape.circle,
                  gradient: const RadialGradient(
                    colors: [
                      Color(0xFF00e6e6),
                      Color(0xFF00b8b8),
                    ],
                  ),
                  boxShadow: [
                    BoxShadow(
                      color: Color(0xFF00d4d4).withOpacity(0.5),
                      blurRadius: 20,
                      spreadRadius: 5,
                    ),
                  ],
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }
}

// Power Gauge Widget
class PowerGauge extends StatelessWidget {
  final int percentage;

  const PowerGauge({super.key, required this.percentage});

  @override
  Widget build(BuildContext context) {
    return Column(
      mainAxisSize: MainAxisSize.min,
      children: [
        SizedBox(
          width: 140,
          height: 140,
          child: Stack(
            alignment: Alignment.center,
            children: [
              // Background circle
              CustomPaint(
                size: const Size(140, 140),
                painter: PowerGaugePainter(percentage: percentage),
              ),
              // Percentage text
              Column(
                mainAxisAlignment: MainAxisAlignment.center,
                children: [
                  Text(
                    '$percentage',
                    style: const TextStyle(
                      color: Colors.white,
                      fontSize: 48,
                      fontWeight: FontWeight.bold,
                    ),
                  ),
                  const Text(
                    '%',
                    style: TextStyle(
                      color: Colors.white70,
                      fontSize: 14,
                    ),
                  ),
                ],
              ),
            ],
          ),
        ),
        const SizedBox(height: 6),
        Text(
          'POWER',
          style: TextStyle(
            color: Colors.white.withOpacity(0.5),
            fontSize: 12,
            letterSpacing: 2,
            fontWeight: FontWeight.w500,
          ),
        ),
      ],
    );
  }
}

class PowerGaugePainter extends CustomPainter {
  final int percentage;

  PowerGaugePainter({required this.percentage});

  @override
  void paint(Canvas canvas, Size size) {
    final center = Offset(size.width / 2, size.height / 2);
    final radius = size.width / 2 - 10;

    // Background arc
    final bgPaint = Paint()
      ..color = const Color(0xFF2a3a4a)
      ..style = PaintingStyle.stroke
      ..strokeWidth = 12
      ..strokeCap = StrokeCap.round;

    canvas.drawCircle(center, radius, bgPaint);

    // Progress arc
    final progressPaint = Paint()
      ..shader = const SweepGradient(
        colors: [
          Color(0xFF00d4d4),
          Color(0xFF00b8b8),
        ],
      ).createShader(Rect.fromCircle(center: center, radius: radius))
      ..style = PaintingStyle.stroke
      ..strokeWidth = 12
      ..strokeCap = StrokeCap.round;

    final sweepAngle = (percentage / 100) * 2 * math.pi;
    canvas.drawArc(
      Rect.fromCircle(center: center, radius: radius),
      -math.pi / 2,
      sweepAngle,
      false,
      progressPaint,
    );
  }

  @override
  bool shouldRepaint(PowerGaugePainter oldDelegate) {
    return oldDelegate.percentage != percentage;
  }
}

// Console Page
class ConsolePage extends StatelessWidget {
  final List<String> messages;

  const ConsolePage({super.key, required this.messages});

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: const Color(0xFF1a2332),
      appBar: AppBar(
        backgroundColor: const Color(0xFF0d1a26),
        leading: IconButton(
          icon: const Icon(Icons.arrow_back, color: Colors.white),
          onPressed: () => Navigator.pop(context),
        ),
        title: const Text(
          'Console',
          style: TextStyle(
            color: Colors.white,
            fontSize: 18,
            fontWeight: FontWeight.w600,
          ),
        ),
        actions: [
          IconButton(
            icon: const Icon(Icons.delete_outline, color: Colors.white70),
            onPressed: () {
              // This won't clear the main list but shows intent
              ScaffoldMessenger.of(context).showSnackBar(
                const SnackBar(content: Text('Clear console from main screen')),
              );
            },
          ),
        ],
      ),
      body: SafeArea(
        child: Container(
          margin: const EdgeInsets.all(16),
          decoration: BoxDecoration(
            color: const Color(0xFF0d1a26),
            borderRadius: BorderRadius.circular(12),
            border: Border.all(color: const Color(0xFF00d4d4), width: 1),
          ),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Container(
                padding: const EdgeInsets.all(12),
                decoration: const BoxDecoration(
                  color: Color(0xFF1a2f3f),
                  borderRadius: BorderRadius.only(
                    topLeft: Radius.circular(12),
                    topRight: Radius.circular(12),
                  ),
                ),
                child: Row(
                  children: [
                    Container(
                      width: 12,
                      height: 12,
                      decoration: const BoxDecoration(
                        color: Color(0xFF00d48c),
                        shape: BoxShape.circle,
                      ),
                    ),
                    const SizedBox(width: 8),
                    const Text(
                      'WebSocket Messages',
                      style: TextStyle(
                        color: Colors.white70,
                        fontSize: 14,
                        fontWeight: FontWeight.w600,
                      ),
                    ),
                    const Spacer(),
                    Text(
                      '${messages.length} messages',
                      style: const TextStyle(
                        color: Colors.white38,
                        fontSize: 12,
                      ),
                    ),
                  ],
                ),
              ),
              Expanded(
                child: messages.isEmpty
                    ? const Center(
                        child: Text(
                          'No messages yet...',
                          style: TextStyle(
                            color: Colors.white38,
                            fontSize: 14,
                          ),
                        ),
                      )
                    : ListView.builder(
                        padding: const EdgeInsets.all(12),
                        reverse: true,
                        itemCount: messages.length,
                        itemBuilder: (context, index) {
                          final message = messages[messages.length - 1 - index];
                          return Container(
                            margin: const EdgeInsets.only(bottom: 4),
                            padding: const EdgeInsets.symmetric(
                              horizontal: 8,
                              vertical: 6,
                            ),
                            decoration: BoxDecoration(
                              color: const Color(0xFF1a2a3a),
                              borderRadius: BorderRadius.circular(4),
                            ),
                            child: Text(
                              message,
                              style: const TextStyle(
                                color: Color(0xFF00d4d4),
                                fontSize: 12,
                                fontFamily: 'Courier',
                              ),
                            ),
                          );
                        },
                      ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}

