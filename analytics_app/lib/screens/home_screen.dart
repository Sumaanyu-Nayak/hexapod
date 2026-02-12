import 'package:flutter/material.dart';
import 'package:flutter_map/flutter_map.dart';
import 'package:latlong2/latlong.dart';
import 'package:http/http.dart' as http;

import '../widgets/altimeter_widget.dart';
import '../widgets/artificial_horizon_widget.dart';
import '../widgets/compass_widget.dart';
import '../widgets/mjpeg_view.dart';
import 'lidar_slam_screen.dart';

class HomeScreen extends StatefulWidget {
  const HomeScreen({super.key});

  @override
  State<HomeScreen> createState() => _HomeScreenState();
}

class _HomeScreenState extends State<HomeScreen> {
  int _selectedIndex = 0;
  double altitude = 200;
  double verticalSpeed = 0;
  double pitch = 10;
  double roll = 5;
  double heading = 60;
  String latitude = "53° 22' 20\" N";
  String longitude = "2° 14' 49\" W";
  
  // Robot location (Manchester, UK as example)
  LatLng robotLocation = LatLng(18.6069264, 73.8725116);
  
  // ESP32 Camera settings
  String cameraStreamUrl = 'http://192.168.0.115/stream';
  double ledBrightness = 0.0;
  bool isLoadingLed = false;

  Future<void> setLedBrightness(double value) async {
    setState(() {
      isLoadingLed = true;
    });
    
    try {
      final url = Uri.parse('http://192.168.0.115/led?value=${value.round()}');
      await http.get(url).timeout(const Duration(seconds: 3));
    } catch (e) {
      // Handle error silently or show snackbar
      print('Error setting LED brightness: $e');
    } finally {
      setState(() {
        isLoadingLed = false;
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: _getBody(),
      bottomNavigationBar: _buildBottomNav(),
    );
  }

  Widget _getBody() {
    switch (_selectedIndex) {
      case 0:
        return _buildHomeContent();
      case 1:
        return _buildCameraView();
      case 2:
        return _buildMapView();
      case 3:
        return const LidarSlamScreen();
      default:
        return _buildPlaceholder();
    }
  }

  Widget _buildHomeContent() {
    return Padding(
      padding: const EdgeInsets.all(20.0),
      child: Column(
        children: [
          Expanded(
            child: Row(
              children: [
                Expanded(
                  child: AltimeterWidget(
                    altitude: altitude,
                    verticalSpeed: verticalSpeed,
                  ),
                ),
                const SizedBox(width: 20),
                Expanded(
                  child: ArtificialHorizonWidget(
                    pitch: pitch,
                    roll: roll,
                  ),
                ),
                const SizedBox(width: 20),
                Expanded(
                  child: CompassWidget(
                    heading: heading,
                    latitude: latitude,
                    longitude: longitude,
                  ),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildPlaceholder() {
    return Center(
      child: Text(
        ['CAMERA', 'MAP', 'CONTROLS', 'SETTINGS'][_selectedIndex - 1],
        style: const TextStyle(fontSize: 24, color: Colors.cyan),
      ),
    );
  }

  Widget _buildCameraView() {
    return Container(
      color: const Color(0xFF0A0E1A),
      child: Column(
        children: [
          // MJPEG Stream
          Expanded(
            child: Container(
              margin: const EdgeInsets.all(16),
              decoration: BoxDecoration(
                border: Border.all(color: Colors.cyan.withOpacity(0.3), width: 2),
                borderRadius: BorderRadius.circular(12),
              ),
              child: ClipRRect(
                borderRadius: BorderRadius.circular(10),
                child: MjpegView(
                  stream: cameraStreamUrl,
                  timeout: const Duration(seconds: 5),
                  fit: BoxFit.contain,
                ),
              ),
            ),
          ),
          
          // LED Brightness Control
          Container(
            padding: const EdgeInsets.fromLTRB(24, 0, 24, 24),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  children: [
                    const Icon(
                      Icons.light_mode,
                      color: Colors.cyan,
                      size: 20,
                    ),
                    const SizedBox(width: 8),
                    const Text(
                      'LED Brightness',
                      style: TextStyle(
                        color: Colors.cyan,
                        fontSize: 16,
                        fontWeight: FontWeight.bold,
                      ),
                    ),
                    const Spacer(),
                    Container(
                      padding: const EdgeInsets.symmetric(
                        horizontal: 12,
                        vertical: 6,
                      ),
                      decoration: BoxDecoration(
                        color: Colors.cyan.withOpacity(0.1),
                        borderRadius: BorderRadius.circular(8),
                        border: Border.all(
                          color: Colors.cyan.withOpacity(0.3),
                        ),
                      ),
                      child: Text(
                        ledBrightness.round().toString(),
                        style: const TextStyle(
                          color: Colors.cyan,
                          fontSize: 18,
                          fontWeight: FontWeight.bold,
                        ),
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 12),
                Row(
                  children: [
                    Icon(
                      Icons.brightness_low,
                      color: Colors.cyan.withOpacity(0.5),
                      size: 20,
                    ),
                    Expanded(
                      child: SliderTheme(
                        data: SliderThemeData(
                          activeTrackColor: Colors.cyan,
                          inactiveTrackColor: Colors.cyan.withOpacity(0.2),
                          thumbColor: Colors.cyan,
                          overlayColor: Colors.cyan.withOpacity(0.2),
                          trackHeight: 4,
                          thumbShape: const RoundSliderThumbShape(
                            enabledThumbRadius: 8,
                          ),
                        ),
                        child: Slider(
                          value: ledBrightness,
                          min: 0,
                          max: 255,
                          divisions: 255,
                          onChanged: isLoadingLed
                              ? null
                              : (value) {
                                  setState(() {
                                    ledBrightness = value;
                                  });
                                },
                          onChangeEnd: (value) {
                            setLedBrightness(value);
                          },
                        ),
                      ),
                    ),
                    Icon(
                      Icons.brightness_high,
                      color: Colors.cyan,
                      size: 20,
                    ),
                  ],
                ),
                const SizedBox(height: 8),
              ],
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildMapView() {
    return FlutterMap(
      options: MapOptions(
        initialCenter: robotLocation,
        initialZoom: 18,
      ),
      children: [
        TileLayer(
          urlTemplate: 'https://tile.openstreetmap.org/{z}/{x}/{y}.png',
          userAgentPackageName: 'com.example.analytics_app',
        ),
        MarkerLayer(
          markers: [
            Marker(
              point: robotLocation,
              width: 40,
              height: 40,
              child: const Icon(
                Icons.location_on,
                color: Colors.cyan,
                size: 40,
              ),
            ),
          ],
        ),
      ],
    );
  }

  Widget _buildBottomNav() {
    return Container(
      decoration: BoxDecoration(
        color: const Color(0xFF0A0E1A),
        border: Border(
          top: BorderSide(color: Colors.cyan.withOpacity(0.3), width: 1),
        ),
      ),
      child: Row(
        mainAxisAlignment: MainAxisAlignment.spaceEvenly,
        children: [
          _buildNavItem(Icons.home, 'HOME', 0),
          _buildNavItem(Icons.videocam, 'CAMERA', 1),
          _buildNavItem(Icons.map, 'MAP', 2),
          _buildNavItem(Icons.radar, 'LIDAR SLAM', 3),
          _buildNavItem(Icons.settings, 'SETTINGS', 4),
        ],
      ),
    );
  }

  Widget _buildNavItem(IconData icon, String label, int index) {
    final isSelected = _selectedIndex == index;
    return InkWell(
      onTap: () => setState(() => _selectedIndex = index),
      child: Container(
        padding: const EdgeInsets.symmetric(vertical: 16, horizontal: 20),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            Icon(
              icon,
              color: isSelected ? Colors.cyan : Colors.grey,
              size: 28,
            ),
            const SizedBox(height: 4),
            Text(
              label,
              style: TextStyle(
                color: isSelected ? Colors.cyan : Colors.grey,
                fontSize: 12,
                fontWeight: FontWeight.w600,
              ),
            ),
          ],
        ),
      ),
    );
  }
}
