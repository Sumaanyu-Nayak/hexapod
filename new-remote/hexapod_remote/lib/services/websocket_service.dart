import 'dart:async';
import 'dart:convert';
import 'package:web_socket_channel/web_socket_channel.dart';

class WebSocketService {
  WebSocketChannel? _channel;
  String? _serverUrl;
  bool _isConnected = false;
  Timer? _reconnectTimer;
  final _connectionController = StreamController<bool>.broadcast();
  final _messageController = StreamController<String>.broadcast();
  
  Stream<bool> get connectionStream => _connectionController.stream;
  Stream<String> get messageStream => _messageController.stream;
  bool get isConnected => _isConnected;
  String? get serverUrl => _serverUrl;

  // Connect to WebSocket server
  Future<void> connect(String url) async {
    try {
      _serverUrl = url;
      final uri = Uri.parse(url);
      
      _channel = WebSocketChannel.connect(uri);
      _isConnected = true;
      _connectionController.add(true);
      
      // Listen for incoming messages
      _channel!.stream.listen(
        (message) {
          _messageController.add(message.toString());
        },
        onError: (error) {
          _handleDisconnect();
        },
        onDone: () {
          _handleDisconnect();
        },
      );
    } catch (e) {
      _isConnected = false;
      _connectionController.add(false);
      rethrow;
    }
  }

  // Send JSON data over WebSocket
  void sendData(Map<String, dynamic> data) {
    if (_isConnected && _channel != null) {
      try {
        final jsonString = jsonEncode(data);
        _channel!.sink.add(jsonString);
      } catch (e) {
        // Handle send error silently
      }
    }
  }

  // Handle disconnection
  void _handleDisconnect() {
    _isConnected = false;
    _connectionController.add(false);
    
    // Attempt reconnection after 3 seconds
    _reconnectTimer?.cancel();
    _reconnectTimer = Timer(const Duration(seconds: 3), () {
      if (_serverUrl != null && !_isConnected) {
        connect(_serverUrl!).catchError((e) {
          // Reconnection failed, will retry again
        });
      }
    });
  }

  // Disconnect from WebSocket
  void disconnect() {
    _reconnectTimer?.cancel();
    _reconnectTimer = null;
    _channel?.sink.close();
    _channel = null;
    _isConnected = false;
    _serverUrl = null;
    _connectionController.add(false);
  }

  void dispose() {
    disconnect();
    _connectionController.close();
    _messageController.close();
  }
}
