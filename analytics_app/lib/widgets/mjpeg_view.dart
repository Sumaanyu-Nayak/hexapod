import 'dart:async';
import 'dart:typed_data';
import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';
import 'package:http/http.dart' as http;

class MjpegView extends StatefulWidget {
  final String stream;
  final Duration timeout;
  final BoxFit fit;

  const MjpegView({
    Key? key,
    required this.stream,
    this.timeout = const Duration(seconds: 5),
    this.fit = BoxFit.contain,
  }) : super(key: key);

  @override
  State<MjpegView> createState() => _MjpegViewState();
}

class _MjpegViewState extends State<MjpegView> {
  Uint8List? _currentFrame;
  bool _isLoading = true;
  bool _hasError = false;
  String _errorMessage = '';
  StreamSubscription<Uint8List>? _subscription;
  Timer? _refreshTimer;
  int _frameCount = 0;

  @override
  void initState() {
    super.initState();
    if (kIsWeb) {
      _startWebStream();
    } else {
      _startStream();
    }
  }

  @override
  void dispose() {
    _subscription?.cancel();
    _refreshTimer?.cancel();
    super.dispose();
  }

  // Web-compatible implementation: fetch individual frames
  void _startWebStream() async {
    setState(() {
      _isLoading = true;
      _hasError = false;
    });

    // For web, we'll fetch frames periodically since MJPEG streaming has CORS issues
    _refreshTimer = Timer.periodic(const Duration(milliseconds: 100), (timer) async {
      try {
        final response = await http.get(
          Uri.parse(widget.stream),
        ).timeout(const Duration(seconds: 2));

        if (response.statusCode == 200 && mounted) {
          setState(() {
            _currentFrame = response.bodyBytes;
            _isLoading = false;
            _hasError = false;
            _frameCount++;
          });
        }
      } catch (e) {
        if (mounted && _frameCount == 0) {
          setState(() {
            _hasError = true;
            _errorMessage = 'CORS Error: Run on Android/iOS for full support';
            _isLoading = false;
          });
        }
      }
    });
  }

  // Native mobile implementation: parse MJPEG stream
  void _startStream() async {
    setState(() {
      _isLoading = true;
      _hasError = false;
    });

    try {
      final request = http.Request('GET', Uri.parse(widget.stream));
      final response = await request.send().timeout(widget.timeout);

      if (response.statusCode == 200) {
        _subscription = _parseMjpegStream(response.stream).listen(
          (frame) {
            if (mounted) {
              setState(() {
                _currentFrame = frame;
                _isLoading = false;
                _hasError = false;
              });
            }
          },
          onError: (error) {
            if (mounted) {
              setState(() {
                _hasError = true;
                _errorMessage = error.toString();
                _isLoading = false;
              });
            }
          },
          cancelOnError: false,
        );
      } else {
        setState(() {
          _hasError = true;
          _errorMessage = 'HTTP ${response.statusCode}';
          _isLoading = false;
        });
      }
    } catch (e) {
      if (mounted) {
        setState(() {
          _hasError = true;
          _errorMessage = e.toString();
          _isLoading = false;
        });
      }
    }
  }

  Stream<Uint8List> _parseMjpegStream(Stream<List<int>> byteStream) async* {
    List<int> buffer = [];
    final startMarker = [0xFF, 0xD8]; // JPEG Start of Image marker
    final endMarker = [0xFF, 0xD9]; // JPEG End of Image marker

    await for (var chunk in byteStream) {
      buffer.addAll(chunk);

      // Look for JPEG frames
      while (true) {
        int startIndex = -1;
        int endIndex = -1;

        // Find start marker
        for (int i = 0; i < buffer.length - 1; i++) {
          if (buffer[i] == startMarker[0] && buffer[i + 1] == startMarker[1]) {
            startIndex = i;
            break;
          }
        }

        if (startIndex == -1) {
          // No start marker found, clear old data
          if (buffer.length > 100000) {
            buffer.clear();
          }
          break;
        }

        // Find end marker after start
        for (int i = startIndex + 2; i < buffer.length - 1; i++) {
          if (buffer[i] == endMarker[0] && buffer[i + 1] == endMarker[1]) {
            endIndex = i + 2;
            break;
          }
        }

        if (endIndex == -1) {
          // End marker not found yet, wait for more data
          break;
        }

        // Extract frame
        final frame = Uint8List.fromList(buffer.sublist(startIndex, endIndex));
        yield frame;

        // Remove processed data from buffer
        buffer = buffer.sublist(endIndex);
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    if (_hasError) {
      return Container(
        color: Colors.black,
        child: Center(
          child: Column(
            mainAxisAlignment: MainAxisAlignment.center,
            children: [
              Icon(
                Icons.videocam_off,
                color: Colors.cyan.withOpacity(0.5),
                size: 64,
              ),
              const SizedBox(height: 16),
              Text(
                'Camera Stream Error',
                style: TextStyle(
                  color: Colors.cyan.withOpacity(0.7),
                  fontSize: 18,
                ),
              ),
              const SizedBox(height: 8),
              Padding(
                padding: const EdgeInsets.symmetric(horizontal: 32),
                child: Text(
                  widget.stream,
                  style: TextStyle(
                    color: Colors.grey.withOpacity(0.5),
                    fontSize: 12,
                  ),
                  textAlign: TextAlign.center,
                ),
              ),
              if (_errorMessage.isNotEmpty) ...[
                const SizedBox(height: 8),
                Padding(
                  padding: const EdgeInsets.symmetric(horizontal: 32),
                  child: Text(
                    _errorMessage,
                    style: TextStyle(
                      color: Colors.red.withOpacity(0.5),
                      fontSize: 10,
                    ),
                    textAlign: TextAlign.center,
                  ),
                ),
              ],
              if (kIsWeb) ...[
                const SizedBox(height: 8),
                Padding(
                  padding: const EdgeInsets.symmetric(horizontal: 32),
                  child: Text(
                    'Note: ESP32 camera requires CORS headers for web. Use Chrome with --disable-web-security or run on Android/iOS.',
                    style: TextStyle(
                      color: Colors.orange.withOpacity(0.7),
                      fontSize: 11,
                    ),
                    textAlign: TextAlign.center,
                  ),
                ),
              ],
              const SizedBox(height: 16),
              ElevatedButton.icon(
                onPressed: () {
                  if (kIsWeb) {
                    _startWebStream();
                  } else {
                    _startStream();
                  }
                },
                icon: const Icon(Icons.refresh),
                label: const Text('Retry'),
                style: ElevatedButton.styleFrom(
                  backgroundColor: Colors.cyan.withOpacity(0.2),
                  foregroundColor: Colors.cyan,
                ),
              ),
            ],
          ),
        ),
      );
    }

    if (_isLoading) {
      return Container(
        color: Colors.black,
        child: Center(
          child: Column(
            mainAxisAlignment: MainAxisAlignment.center,
            children: [
              const CircularProgressIndicator(
                color: Colors.cyan,
              ),
              const SizedBox(height: 16),
              Text(
                kIsWeb 
                    ? 'Connecting to camera (Web mode)...'
                    : 'Connecting to camera...',
                style: TextStyle(
                  color: Colors.cyan.withOpacity(0.7),
                  fontSize: 16,
                ),
              ),
            ],
          ),
        ),
      );
    }

    if (_currentFrame == null) {
      return Container(
        color: Colors.black,
        child: const Center(
          child: CircularProgressIndicator(color: Colors.cyan),
        ),
      );
    }

    return Container(
      color: Colors.black,
      child: Image.memory(
        _currentFrame!,
        fit: widget.fit,
        gaplessPlayback: true,
        errorBuilder: (context, error, stackTrace) {
          return Center(
            child: Icon(
              Icons.broken_image,
              color: Colors.cyan.withOpacity(0.3),
              size: 64,
            ),
          );
        },
      ),
    );
  }
}
