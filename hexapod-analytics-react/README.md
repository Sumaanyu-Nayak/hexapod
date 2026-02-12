# Hexapod Analytics - React

A Hexapod Robot Analytics Dashboard built with **React** and **Vite**. This is a web version of the Flutter analytics app with identical functionality.

## 🎯 Features

- **Altimeter Widget**: Displays altitude and vertical speed with animated scale
- **Artificial Horizon**: Shows pitch and roll orientation with sky/ground visualization
- **Compass**: 360° compass rose with cardinal directions and GPS coordinates
- **MJPEG Camera Stream**: Live video feed from ESP32-CAM with LED brightness control
- **Map View**: Interactive OpenStreetMap showing robot location
- **LIDAR SLAM**: Placeholder for LIDAR visualization
- **Settings**: Configuration options (placeholder)

## 🚀 Tech Stack

- **React 18** - UI framework
- **Vite** - Build tool and dev server
- **Leaflet / React-Leaflet** - Interactive maps
- **Axios** - HTTP client for camera controls
- **Canvas API** - Custom instrument rendering

## 📦 Installation

```bash
cd hexapod-analytics-react
npm install
```

## 🏃 Running the App

```bash
npm run dev
```

Open [http://localhost:5173](http://localhost:5173) in your browser.

## 🏗️ Project Structure

```
src/
├── components/
│   ├── NavigationBar.jsx          # Bottom navigation bar
│   └── NavigationBar.css
├── screens/
│   ├── HomeScreen.jsx             # Instruments dashboard
│   ├── CameraScreen.jsx           # MJPEG stream + LED control
│   ├── MapScreen.jsx              # OpenStreetMap view
│   ├── LidarScreen.jsx            # LIDAR visualization (placeholder)
│   └── SettingsScreen.jsx         # Settings (placeholder)
├── widgets/
│   ├── AltimeterWidget.jsx        # Altimeter with canvas painter
│   ├── ArtificialHorizonWidget.jsx # Horizon with canvas painter
│   └── CompassWidget.jsx          # Compass with canvas painter
├── App.jsx                        # Main app component
└── App.css                        # Global styles
```

## 🎨 Design

- **Dark Theme**: Deep navy background (#0A0E1A)
- **Cyan Accents**: Aviation-inspired cyan (#0ff) highlights
- **Responsive**: Works on desktop and mobile devices
- **Landscape Optimized**: Best viewed in landscape mode

## 📡 ESP32-CAM Integration

Update the camera URL in `CameraScreen.jsx`:

```javascript
const cameraStreamUrl = 'http://YOUR_ESP32_IP/stream';
```

LED brightness control endpoint:
```javascript
http://YOUR_ESP32_IP/led?value=0-255
```

## 🗺️ Map Configuration

Robot location is set in `MapScreen.jsx`:

```javascript
const robotLocation = [18.6069264, 73.8725116]; // [latitude, longitude]
```

## 🔧 Customization

### Update Sensor Data

Modify state in `HomeScreen.jsx`:

```javascript
const [altitude, setAltitude] = useState(200);
const [pitch, setPitch] = useState(10);
const [roll, setRoll] = useState(5);
const [heading, setHeading] = useState(60);
```

### Connect Real Sensors

Replace the demo animation with WebSocket or HTTP polling to get real sensor data from your robot.

## 📝 Building for Production

```bash
npm run build
```

Output will be in the `dist/` directory.

## 🆚 Differences from Flutter Version

- Uses Canvas API instead of CustomPainter
- Leaflet instead of flutter_map
- Native `<img>` for MJPEG instead of custom stream parser
- Web-based (no native mobile features)

## 📄 License

MIT

## 🤖 About

This dashboard provides real-time telemetry visualization for a hexapod robot, including:
- Altitude and climb rate
- Pitch and roll angles
- Heading and GPS position
- Live camera feed with lighting control
- Map-based location tracking

Perfect for robotics projects, drones, or any autonomous vehicle requiring telemetry monitoring.
