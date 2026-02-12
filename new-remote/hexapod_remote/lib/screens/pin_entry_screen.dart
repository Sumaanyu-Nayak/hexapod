import 'package:flutter/material.dart';
import 'package:hexapod_remote/services/auth_service.dart';

/// PIN Entry Screen for authentication
class PinEntryScreen extends StatefulWidget {
  final bool isSetup; // true for first-time setup, false for verification

  const PinEntryScreen({super.key, this.isSetup = false});

  @override
  State<PinEntryScreen> createState() => _PinEntryScreenState();
}

class _PinEntryScreenState extends State<PinEntryScreen> {
  final AuthService _authService = AuthService();
  String _pin = '';
  String _confirmPin = '';
  bool _isConfirming = false;
  String _errorMessage = '';
  bool _canUseBiometric = false;

  @override
  void initState() {
    super.initState();
    _checkBiometric();
  }

  Future<void> _checkBiometric() async {
    final available = await _authService.isBiometricAvailable();
    final enabled = await _authService.isBiometricEnabledForUser();
    setState(() {
      _canUseBiometric = available && enabled && !widget.isSetup;
    });
  }

  void _onNumberPressed(String number) {
    setState(() {
      if (_isConfirming) {
        if (_confirmPin.length < 4) {
          _confirmPin += number;
          _errorMessage = '';
          if (_confirmPin.length == 4) {
            _verifyConfirmPin();
          }
        }
      } else {
        if (_pin.length < 4) {
          _pin += number;
          _errorMessage = '';
          if (_pin.length == 4) {
            if (widget.isSetup) {
              // Setup mode: ask for confirmation
              _isConfirming = true;
            } else {
              // Verification mode: check immediately
              _verifyPin();
            }
          }
        }
      }
    });
  }

  void _onDeletePressed() {
    setState(() {
      if (_isConfirming && _confirmPin.isNotEmpty) {
        _confirmPin = _confirmPin.substring(0, _confirmPin.length - 1);
      } else if (_pin.isNotEmpty) {
        _pin = _pin.substring(0, _pin.length - 1);
      }
      _errorMessage = '';
    });
  }

  Future<void> _verifyPin() async {
    final success = await _authService.verifyPin(_pin);
    if (success) {
      if (mounted) {
        Navigator.of(context).pop(true);
      }
    } else {
      setState(() {
        _errorMessage = 'Incorrect PIN';
        _pin = '';
      });
    }
  }

  Future<void> _verifyConfirmPin() async {
    if (_pin == _confirmPin) {
      final success = await _authService.setupPin(_pin);
      if (success) {
        // Ask about biometric after successful PIN setup
        if (mounted) {
          await _askEnableBiometric();
        }
      } else {
        setState(() {
          _errorMessage = 'Failed to set PIN';
          _pin = '';
          _confirmPin = '';
          _isConfirming = false;
        });
      }
    } else {
      setState(() {
        _errorMessage = 'PINs do not match';
        _pin = '';
        _confirmPin = '';
        _isConfirming = false;
      });
    }
  }

  Future<void> _askEnableBiometric() async {
    final available = await _authService.isBiometricAvailable();
    if (!available) {
      if (mounted) {
        Navigator.of(context).pop(true);
      }
      return;
    }

    if (!mounted) return;

    final enable = await showDialog<bool>(
      context: context,
      barrierDismissible: false,
      builder: (context) => AlertDialog(
        backgroundColor: const Color(0xFF1a2332),
        title: const Text(
          'Enable Biometric Login?',
          style: TextStyle(color: Colors.white),
        ),
        content: const Text(
          'Use fingerprint or face recognition for faster login?',
          style: TextStyle(color: Colors.white70),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(context).pop(false),
            child: const Text('Skip', style: TextStyle(color: Colors.white60)),
          ),
          TextButton(
            onPressed: () => Navigator.of(context).pop(true),
            child: const Text('Enable', style: TextStyle(color: Color(0xFF00d4d4))),
          ),
        ],
      ),
    );

    if (enable == true && mounted) {
      // Show loading indicator
      showDialog(
        context: context,
        barrierDismissible: false,
        builder: (context) => const Center(
          child: CircularProgressIndicator(color: Color(0xFF00d4d4)),
        ),
      );

      final success = await _authService.enableBiometric();
      
      if (mounted) {
        Navigator.of(context).pop(); // Close loading indicator
        
        if (success) {
          ScaffoldMessenger.of(context).showSnackBar(
            const SnackBar(
              content: Text('Biometric authentication enabled'),
              backgroundColor: Color(0xFF00d48c),
            ),
          );
        } else {
          ScaffoldMessenger.of(context).showSnackBar(
            const SnackBar(
              content: Text('Failed to enable biometric. You can try again in settings.'),
              backgroundColor: Colors.orange,
            ),
          );
        }
      }
    }

    if (mounted) {
      // Small delay to show the snackbar
      await Future.delayed(const Duration(milliseconds: 500));
      Navigator.of(context).pop(true);
    }
  }

  Future<void> _authenticateWithBiometric() async {
    final success = await _authService.authenticateWithBiometrics();
    if (success && mounted) {
      Navigator.of(context).pop(true);
    }
  }

  @override
  Widget build(BuildContext context) {
    final currentPin = _isConfirming ? _confirmPin : _pin;

    return Scaffold(
      backgroundColor: const Color(0xFF1a2332),
      body: SafeArea(
        child: Center(
          child: SingleChildScrollView(
            padding: const EdgeInsets.all(24),
            child: Column(
              mainAxisAlignment: MainAxisAlignment.center,
              children: [
                // Lock Icon
                Container(
                  padding: const EdgeInsets.all(20),
                  decoration: BoxDecoration(
                    color: const Color(0xFF0d4a4a),
                    shape: BoxShape.circle,
                  ),
                  child: const Icon(
                    Icons.lock_outline,
                    size: 48,
                    color: Color(0xFF00d4d4),
                  ),
                ),
                const SizedBox(height: 32),

                // Title
                Text(
                  widget.isSetup
                      ? (_isConfirming ? 'Confirm PIN' : 'Create PIN')
                      : 'Enter PIN',
                  style: const TextStyle(
                    color: Colors.white,
                    fontSize: 24,
                    fontWeight: FontWeight.bold,
                  ),
                ),
                const SizedBox(height: 8),

                // Subtitle
                Text(
                  widget.isSetup
                      ? 'Set a 4-digit PIN to secure your app'
                      : 'Enter your 4-digit PIN',
                  style: const TextStyle(
                    color: Colors.white60,
                    fontSize: 14,
                  ),
                ),
                const SizedBox(height: 40),

                // PIN Dots
                Row(
                  mainAxisAlignment: MainAxisAlignment.center,
                  children: List.generate(4, (index) {
                    return Container(
                      margin: const EdgeInsets.symmetric(horizontal: 12),
                      width: 16,
                      height: 16,
                      decoration: BoxDecoration(
                        shape: BoxShape.circle,
                        color: index < currentPin.length
                            ? const Color(0xFF00d4d4)
                            : Colors.transparent,
                        border: Border.all(
                          color: const Color(0xFF00d4d4),
                          width: 2,
                        ),
                      ),
                    );
                  }),
                ),
                const SizedBox(height: 16),

                // Error Message
                SizedBox(
                  height: 24,
                  child: _errorMessage.isNotEmpty
                      ? Text(
                          _errorMessage,
                          style: const TextStyle(
                            color: Colors.redAccent,
                            fontSize: 14,
                          ),
                        )
                      : null,
                ),
                const SizedBox(height: 24),

                // Number Pad
                _buildNumberPad(),
                const SizedBox(height: 24),

                // Biometric Button (only in verification mode)
                if (_canUseBiometric)
                  TextButton.icon(
                    onPressed: _authenticateWithBiometric,
                    icon: const Icon(Icons.fingerprint, color: Color(0xFF00d4d4)),
                    label: const Text(
                      'Use Biometric',
                      style: TextStyle(color: Color(0xFF00d4d4)),
                    ),
                  ),
              ],
            ),
          ),
        ),
      ),
    );
  }

  Widget _buildNumberPad() {
    return SizedBox(
      width: 300,
      child: Column(
        children: [
          _buildNumberRow(['1', '2', '3']),
          const SizedBox(height: 16),
          _buildNumberRow(['4', '5', '6']),
          const SizedBox(height: 16),
          _buildNumberRow(['7', '8', '9']),
          const SizedBox(height: 16),
          _buildNumberRow(['', '0', 'del']),
        ],
      ),
    );
  }

  Widget _buildNumberRow(List<String> numbers) {
    return Row(
      mainAxisAlignment: MainAxisAlignment.spaceEvenly,
      children: numbers.map((number) {
        if (number.isEmpty) {
          return const SizedBox(width: 70, height: 70);
        }

        if (number == 'del') {
          return _buildNumberButton(
            onPressed: _onDeletePressed,
            child: const Icon(Icons.backspace_outlined, color: Colors.white70),
          );
        }

        return _buildNumberButton(
          onPressed: () => _onNumberPressed(number),
          child: Text(
            number,
            style: const TextStyle(
              color: Colors.white,
              fontSize: 24,
              fontWeight: FontWeight.w500,
            ),
          ),
        );
      }).toList(),
    );
  }

  Widget _buildNumberButton({
    required VoidCallback onPressed,
    required Widget child,
  }) {
    return InkWell(
      onTap: onPressed,
      borderRadius: BorderRadius.circular(35),
      child: Container(
        width: 70,
        height: 70,
        decoration: BoxDecoration(
          shape: BoxShape.circle,
          color: const Color(0xFF2a3a4a),
          border: Border.all(color: const Color(0xFF3a4a5a)),
        ),
        child: Center(child: child),
      ),
    );
  }
}
