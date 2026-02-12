import 'dart:convert';
import 'package:crypto/crypto.dart';
import 'package:flutter/services.dart';
import 'package:local_auth/local_auth.dart';
import 'package:hexapod_remote/services/secure_storage_service.dart';

/// Authentication service handling biometric and PIN authentication
class AuthService {
  static final AuthService _instance = AuthService._internal();
  factory AuthService() => _instance;
  AuthService._internal();

  final LocalAuthentication _localAuth = LocalAuthentication();
  final SecureStorageService _storage = SecureStorageService();

  // Session timeout (5 minutes of inactivity)
  static const Duration sessionTimeout = Duration(minutes: 5);

  /// Hash a PIN using SHA-256
  String _hashPin(String pin) {
    final bytes = utf8.encode(pin);
    final digest = sha256.convert(bytes);
    return digest.toString();
  }

  /// Set up initial PIN (first-time setup)
  Future<bool> setupPin(String pin) async {
    if (pin.length != 4 || !_isValidPin(pin)) {
      return false;
    }

    final hashedPin = _hashPin(pin);
    await _storage.storePinHash(hashedPin);
    await _storage.storeLastAuthTime(DateTime.now());
    
    // Generate a simple session token
    final token = _generateToken();
    await _storage.storeAuthToken(token);
    
    return true;
  }

  /// Validate PIN format (exactly 4 digits)
  bool _isValidPin(String pin) {
    return RegExp(r'^\d{4}$').hasMatch(pin);
  }

  /// Verify PIN against stored hash
  Future<bool> verifyPin(String pin) async {
    if (!_isValidPin(pin)) {
      return false;
    }

    final storedHash = await _storage.getPinHash();
    if (storedHash == null) {
      return false;
    }

    final inputHash = _hashPin(pin);
    final isValid = inputHash == storedHash;

    if (isValid) {
      await _storage.storeLastAuthTime(DateTime.now());
      final token = _generateToken();
      await _storage.storeAuthToken(token);
    }

    return isValid;
  }

  /// Check if device supports biometric authentication
  Future<bool> isBiometricAvailable() async {
    try {
      final canCheck = await _localAuth.canCheckBiometrics;
      final isDeviceSupported = await _localAuth.isDeviceSupported();
      return canCheck && isDeviceSupported;
    } catch (e) {
      return false;
    }
  }

  /// Get available biometric types
  Future<List<BiometricType>> getAvailableBiometrics() async {
    try {
      return await _localAuth.getAvailableBiometrics();
    } catch (e) {
      return [];
    }
  }

  /// Authenticate using biometrics
  Future<bool> authenticateWithBiometrics() async {
    try {
      final isAvailable = await isBiometricAvailable();
      if (!isAvailable) {
        return false;
      }

      final isBiometricEnabled = await _storage.isBiometricEnabled();
      if (!isBiometricEnabled) {
        return false;
      }

      final authenticated = await _localAuth.authenticate(
        localizedReason: 'Authenticate to access Hexapod Controller',
        options: const AuthenticationOptions(
          stickyAuth: true,
          biometricOnly: true,
        ),
      );

      if (authenticated) {
        await _storage.storeLastAuthTime(DateTime.now());
        final token = _generateToken();
        await _storage.storeAuthToken(token);
      }

      return authenticated;
    } on PlatformException catch (e) {
      // Handle errors (e.g., user cancelled, too many attempts)
      print('Biometric authentication error: ${e.code} - ${e.message}');
      return false;
    }
  }

  /// Enable biometric authentication
  Future<bool> enableBiometric() async {
    final isAvailable = await isBiometricAvailable();
    if (!isAvailable) {
      return false;
    }

    // Test biometric authentication before enabling
    final success = await _localAuth.authenticate(
      localizedReason: 'Enable biometric authentication',
      options: const AuthenticationOptions(
        stickyAuth: true,
        biometricOnly: true,
      ),
    );

    if (success) {
      await _storage.setBiometricEnabled(true);
    }

    return success;
  }

  /// Disable biometric authentication
  Future<void> disableBiometric() async {
    await _storage.setBiometricEnabled(false);
  }

  /// Check if biometric is currently enabled
  Future<bool> isBiometricEnabledForUser() async {
    return await _storage.isBiometricEnabled();
  }

  /// Check if session is still valid (not timed out)
  Future<bool> isSessionValid() async {
    final lastAuth = await _storage.getLastAuthTime();
    if (lastAuth == null) {
      return false;
    }

    final now = DateTime.now();
    final difference = now.difference(lastAuth);
    return difference < sessionTimeout;
  }

  /// Check if user is authenticated
  Future<bool> isAuthenticated() async {
    final hasPin = await _storage.hasPinSet();
    if (!hasPin) {
      return false; // Not set up yet
    }

    final token = await _storage.getAuthToken();
    if (token == null) {
      return false;
    }

    return await isSessionValid();
  }

  /// Check if this is first launch (no PIN set)
  Future<bool> isFirstLaunch() async {
    return !(await _storage.hasPinSet());
  }

  /// Generate a simple session token
  String _generateToken() {
    final timestamp = DateTime.now().millisecondsSinceEpoch;
    final random = timestamp.toString() + DateTime.now().microsecond.toString();
    return _hashPin(random);
  }

  /// Lock the session (clear auth token)
  Future<void> lockSession() async {
    await _storage.clearSession();
  }

  /// Reset all authentication data (logout)
  Future<void> resetAuth() async {
    await _storage.clearAll();
  }

  /// Change PIN
  Future<bool> changePin(String oldPin, String newPin) async {
    final isValid = await verifyPin(oldPin);
    if (!isValid) {
      return false;
    }

    return await setupPin(newPin);
  }
}
