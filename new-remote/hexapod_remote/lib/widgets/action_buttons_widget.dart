import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import 'package:hexapod_remote/models/remote_state.dart';

/// Action buttons widget with four colored buttons (Y, X, A, B)
/// Positioned on the right side of the controller
class ActionButtonsWidget extends StatefulWidget {
  final double size;

  const ActionButtonsWidget({super.key, this.size = 150});

  @override
  State<ActionButtonsWidget> createState() => _ActionButtonsWidgetState();
}

class _ActionButtonsWidgetState extends State<ActionButtonsWidget> {
  final Map<String, bool> _pressedStates = {
    'Y': false, // Yellow
    'X': false, // Blue
    'A': false, // Green
    'B': false, // Red
  };

  void _onButtonDown(String button, BuildContext context) {
    setState(() {
      _pressedStates[button] = true;
    });

    final remoteState = context.read<RemoteControlState>();
    switch (button) {
      case 'Y':
        remoteState.buttonY = true;
        break;
      case 'X':
        remoteState.buttonX = true;
        break;
      case 'A':
        remoteState.buttonA = true;
        break;
      case 'B':
        remoteState.buttonB = true;
        break;
    }
  }

  void _onButtonUp(String button, BuildContext context) {
    setState(() {
      _pressedStates[button] = false;
    });

    final remoteState = context.read<RemoteControlState>();
    switch (button) {
      case 'Y':
        remoteState.buttonY = false;
        break;
      case 'X':
        remoteState.buttonX = false;
        break;
      case 'A':
        remoteState.buttonA = false;
        break;
      case 'B':
        remoteState.buttonB = false;
        break;
    }
  }

  Color _getButtonColor(String button) {
    switch (button) {
      case 'Y':
        return const Color(0xFFFFD700); // Brighter Yellow
      case 'X':
        return const Color(0xFF1E90FF); // Brighter Blue
      case 'A':
        return const Color(0xFF00DD44); // Brighter Green
      case 'B':
        return const Color(0xFFFF3333); // Brighter Red
      default:
        return Colors.grey;
    }
  }

  Widget _buildActionButton({
    required String label,
    required Offset position,
  }) {
    final isPressed = _pressedStates[label] ?? false;
    final buttonRadius = widget.size / 4.5;

    return Positioned(
      left: position.dx,
      top: position.dy,
      child: GestureDetector(
        onTapDown: (_) => _onButtonDown(label, context),
        onTapUp: (_) => _onButtonUp(label, context),
        onTapCancel: () => _onButtonUp(label, context),
        child: Container(
          width: buttonRadius * 2,
          height: buttonRadius * 2,
          decoration: BoxDecoration(
            color: isPressed
                ? _getButtonColor(label).withValues(alpha: 0.7)
                : _getButtonColor(label),
            shape: BoxShape.circle,
            boxShadow: [
              // Colored glow effect
              BoxShadow(
                color: _getButtonColor(label).withValues(alpha: 0.6),
                blurRadius: isPressed ? 8 : 15,
                offset: Offset(0, isPressed ? 1 : 3),
              ),
              // Black shadow
              BoxShadow(
                color: Colors.black.withValues(alpha: isPressed ? 0.7 : 0.5),
                blurRadius: isPressed ? 4 : 8,
                offset: Offset(0, isPressed ? 2 : 5),
              ),
            ],
          ),
          child: Center(
            child: Text(
              label,
              style: TextStyle(
                color: Colors.black,
                fontWeight: FontWeight.bold,
                fontSize: buttonRadius * 0.8,
              ),
            ),
          ),
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    // Diamond layout: Y at top, X at left, A at right, B at bottom
    final centerX = widget.size / 2;
    final centerY = widget.size / 2;
    final spacing = widget.size / 2.5;

    return SizedBox(
      width: widget.size,
      height: widget.size,
      child: Stack(
        children: [
          // Y (Yellow) - Top
          _buildActionButton(
            label: 'Y',
            position: Offset(centerX - widget.size / 9, centerY - spacing),
          ),
          // X (Blue) - Left
          _buildActionButton(
            label: 'X',
            position: Offset(centerX - spacing, centerY - widget.size / 9),
          ),
          // A (Green) - Right
          _buildActionButton(
            label: 'A',
            position: Offset(centerX + spacing - widget.size / 4.5, centerY - widget.size / 9),
          ),
          // B (Red) - Bottom
          _buildActionButton(
            label: 'B',
            position: Offset(centerX - widget.size / 9, centerY + spacing - widget.size / 4.5),
          ),
        ],
      ),
    );
  }
}
