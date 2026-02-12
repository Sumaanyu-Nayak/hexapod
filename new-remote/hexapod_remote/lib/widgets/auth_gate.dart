import 'package:flutter/material.dart';
import 'package:hexapod_remote/services/auth_service.dart';
import 'package:hexapod_remote/screens/pin_entry_screen.dart';

/// Authentication gate that wraps the app
/// Handles authentication flow and session management
class AuthGate extends StatefulWidget {
  final Widget child;

  const AuthGate({super.key, required this.child});

  @override
  State<AuthGate> createState() => _AuthGateState();
}

class _AuthGateState extends State<AuthGate> with WidgetsBindingObserver {
  final AuthService _authService = AuthService();
  bool _isAuthenticated = false;
  bool _isLoading = true;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
    _checkAuthentication();
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    super.dispose();
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    // Re-lock app when it goes to background and comes back
    if (state == AppLifecycleState.paused) {
      _handleAppPaused();
    } else if (state == AppLifecycleState.resumed) {
      _handleAppResumed();
    }
  }

  Future<void> _handleAppPaused() async {
    // Lock session when app goes to background
    await _authService.lockSession();
  }

  Future<void> _handleAppResumed() async {
    // Check if session is still valid
    final isValid = await _authService.isSessionValid();
    if (!isValid && _isAuthenticated) {
      setState(() {
        _isAuthenticated = false;
      });
      _showAuthenticationScreen();
    }
  }

  Future<void> _checkAuthentication() async {
    final isFirstLaunch = await _authService.isFirstLaunch();
    
    if (isFirstLaunch) {
      // First launch - show setup screen
      _showSetupScreen();
    } else {
      // Check if session is still valid
      final isAuth = await _authService.isAuthenticated();
      
      if (isAuth) {
        setState(() {
          _isAuthenticated = true;
          _isLoading = false;
        });
      } else {
        setState(() {
          _isLoading = false;
        });
        // Try biometric first, then show PIN screen
        await _tryBiometricAuth();
      }
    }
  }

  Future<void> _tryBiometricAuth() async {
    final biometricAvailable = await _authService.isBiometricAvailable();
    final biometricEnabled = await _authService.isBiometricEnabledForUser();

    if (biometricAvailable && biometricEnabled) {
      final success = await _authService.authenticateWithBiometrics();
      if (success) {
        setState(() {
          _isAuthenticated = true;
        });
        return;
      }
    }

    // Biometric failed or not available, show PIN screen
    _showAuthenticationScreen();
  }

  Future<void> _showSetupScreen() async {
    if (!mounted) return;

    final result = await Navigator.of(context).push<bool>(
      MaterialPageRoute(
        builder: (context) => const PinEntryScreen(isSetup: true),
        fullscreenDialog: true,
      ),
    );

    if (result == true) {
      setState(() {
        _isAuthenticated = true;
        _isLoading = false;
      });
    } else {
      // User cancelled setup - try again
      _showSetupScreen();
    }
  }

  Future<void> _showAuthenticationScreen() async {
    if (!mounted) return;

    final result = await Navigator.of(context).push<bool>(
      MaterialPageRoute(
        builder: (context) => const PinEntryScreen(isSetup: false),
        fullscreenDialog: true,
      ),
    );

    if (result == true) {
      setState(() {
        _isAuthenticated = true;
      });
    } else {
      // User cancelled authentication - try again
      _showAuthenticationScreen();
    }
  }

  @override
  Widget build(BuildContext context) {
    if (_isLoading) {
      return const Scaffold(
        backgroundColor: Color(0xFF1a2332),
        body: Center(
          child: CircularProgressIndicator(
            color: Color(0xFF00d4d4),
          ),
        ),
      );
    }

    if (!_isAuthenticated) {
      return const Scaffold(
        backgroundColor: Color(0xFF1a2332),
        body: Center(
          child: CircularProgressIndicator(
            color: Color(0xFF00d4d4),
          ),
        ),
      );
    }

    return widget.child;
  }
}
