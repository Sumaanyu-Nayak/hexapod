import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import 'package:hexapod_remote/models/remote_state.dart';

/// D-Pad widget with four directional buttons (Up, Down, Left, Right)
/// Detects press states and updates the remote control state
class DPadWidget extends StatefulWidget {
  final double size;
  final bool showLabels;

  const DPadWidget({
    super.key,
    this.size = 120.0,
    this.showLabels = false,
  });

  @override
  State<DPadWidget> createState() => _DPadWidgetState();
}

class _DPadWidgetState extends State<DPadWidget> {
  final Map<String, bool> _pressedStates = {
    'up': false,
    'down': false,
    'left': false,
    'right': false,
  };

  void _onDPadButtonDown(String direction, BuildContext context) {
    setState(() {
      _pressedStates[direction] = true;
    });

    final remoteState = context.read<RemoteControlState>();
    switch (direction) {
      case 'up':
        remoteState.dpadUp = true;
        break;
      case 'down':
        remoteState.dpadDown = true;
        break;
      case 'left':
        remoteState.dpadLeft = true;
        break;
      case 'right':
        remoteState.dpadRight = true;
        break;
    }
  }

  void _onDPadButtonUp(String direction, BuildContext context) {
    setState(() {
      _pressedStates[direction] = false;
    });

    final remoteState = context.read<RemoteControlState>();
    switch (direction) {
      case 'up':
        remoteState.dpadUp = false;
        break;
      case 'down':
        remoteState.dpadDown = false;
        break;
      case 'left':
        remoteState.dpadLeft = false;
        break;
      case 'right':
        remoteState.dpadRight = false;
        break;
    }
  }

  Widget _buildDPadButton({
    required String direction,
    required Icon icon,
    required Alignment alignment,
  }) {
    final isPressed = _pressedStates[direction] ?? false;
    final buttonSize = widget.size / 3.5;

    return Positioned(
      left: alignment.x == -1 ? 0 : (alignment.x == 0 ? widget.size / 3.5 : widget.size / 1.75),
      top: alignment.y == -1 ? 0 : (alignment.y == 0 ? widget.size / 3.5 : widget.size / 1.75),
      child: GestureDetector(
        onTapDown: (_) => _onDPadButtonDown(direction, context),
        onTapUp: (_) => _onDPadButtonUp(direction, context),
        onTapCancel: () => _onDPadButtonUp(direction, context),
        child: Container(
          width: buttonSize,
          height: buttonSize,
          decoration: BoxDecoration(
            color: isPressed ? Colors.grey[400] : Colors.grey[700],
            borderRadius: BorderRadius.circular(8),
            boxShadow: isPressed
                ? [BoxShadow(color: Colors.black.withValues(alpha: 0.5), blurRadius: 4)]
                : [BoxShadow(color: Colors.black.withValues(alpha: 0.3), blurRadius: 2)],
          ),
          child: Column(
            mainAxisAlignment: MainAxisAlignment.center,
            children: [
              icon,
              if (widget.showLabels)
                Text(
                  direction.toUpperCase(),
                  style: const TextStyle(fontSize: 8, color: Colors.black),
                ),
            ],
          ),
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    return SizedBox(
      width: widget.size,
      height: widget.size,
      child: Stack(
        children: [
          // Center background
          Positioned(
            left: widget.size / 3.5,
            top: widget.size / 3.5,
            child: Container(
              width: widget.size / 3.5,
              height: widget.size / 3.5,
              decoration: BoxDecoration(
                color: Colors.grey[800],
                borderRadius: BorderRadius.circular(6),
              ),
            ),
          ),
          // Up button
          _buildDPadButton(
            direction: 'up',
            icon: const Icon(Icons.arrow_upward, color: Colors.black),
            alignment: Alignment.topCenter,
          ),
          // Down button
          _buildDPadButton(
            direction: 'down',
            icon: const Icon(Icons.arrow_downward, color: Colors.black),
            alignment: Alignment.bottomCenter,
          ),
          // Left button
          _buildDPadButton(
            direction: 'left',
            icon: const Icon(Icons.arrow_back, color: Colors.black),
            alignment: Alignment.centerLeft,
          ),
          // Right button
          _buildDPadButton(
            direction: 'right',
            icon: const Icon(Icons.arrow_forward, color: Colors.black),
            alignment: Alignment.centerRight,
          ),
        ],
      ),
    );
  }
}
