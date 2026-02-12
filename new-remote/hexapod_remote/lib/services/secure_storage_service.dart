import 'package:flutter_secure_storage/flutter_secure_storage.dart';

/// Secure storage service for sensitive data
/// Uses platform-specific secure storage (Keychain on iOS, KeyStore on Android)
class SecureStorageService {
  static final SecureStorageService _instance = SecureStorageService._internal();
  factory SecureStorageService() => _instance;
  SecureStorageService._internal();

  final _storage = const FlutterSecureStorage(
    aOptions: AndroidOptions(
      encryptedSharedPreferences: true,
    ),
    iOptions: IOSOptions(
      accessibility: KeychainAccessibility.first_unlock,
    ),
  );

  // Storage keys
  static const String _keyPinHash = 'pin_hash';
  static const String _keyBiometricEnabled = 'biometric_enabled';
  static const String _keyAuthToken = 'auth_token';
  static const String _keyLastAuthTime = 'last_auth_time';

  /// Store hashed PIN securely
  Future<void> storePinHash(String hashedPin) async {
    await _storage.write(key: _keyPinHash, value: hashedPin);
  }

  /// Retrieve stored PIN hash
  Future<String?> getPinHash() async {
    return await _storage.read(key: _keyPinHash);
  }

  /// Check if PIN has been set
  Future<bool> hasPinSet() async {
    final hash = await getPinHash();
    return hash != null && hash.isNotEmpty;
  }

  /// Store biometric preference
  Future<void> setBiometricEnabled(bool enabled) async {
    await _storage.write(key: _keyBiometricEnabled, value: enabled.toString());
  }

  /// Get biometric preference
  Future<bool> isBiometricEnabled() async {
    final value = await _storage.read(key: _keyBiometricEnabled);
    return value == 'true';
  }

  /// Store authentication token
  Future<void> storeAuthToken(String token) async {
    await _storage.write(key: _keyAuthToken, value: token);
  }

  /// Get authentication token
  Future<String?> getAuthToken() async {
    return await _storage.read(key: _keyAuthToken);
  }

  /// Store last authentication timestamp
  Future<void> storeLastAuthTime(DateTime time) async {
    await _storage.write(key: _keyLastAuthTime, value: time.toIso8601String());
  }

  /// Get last authentication timestamp
  Future<DateTime?> getLastAuthTime() async {
    final value = await _storage.read(key: _keyLastAuthTime);
    if (value != null) {
      return DateTime.parse(value);
    }
    return null;
  }

  /// Clear all stored authentication data
  Future<void> clearAll() async {
    await _storage.deleteAll();
  }

  /// Clear only auth session (keep PIN)
  Future<void> clearSession() async {
    await _storage.delete(key: _keyAuthToken);
    await _storage.delete(key: _keyLastAuthTime);
  }
}
