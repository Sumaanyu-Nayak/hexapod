# Code Structure

## 📁 Directory Overview

```
hexapod-analytics-react/
├── src/
│   ├── components/          # Reusable UI components
│   │   ├── NavigationBar.jsx
│   │   └── NavigationBar.css
│   ├── screens/             # Full-screen views
│   │   ├── HomeScreen.jsx
│   │   ├── CameraScreen.jsx
│   │   ├── MapScreen.jsx
│   │   ├── LidarScreen.jsx
│   │   └── SettingsScreen.jsx
│   ├── widgets/             # Instrument widgets
│   │   ├── AltimeterWidget.jsx
│   │   ├── ArtificialHorizonWidget.jsx
│   │   ├── CompassWidget.jsx
│   │   └── AltimeterWidget.css (shared styles)
│   ├── App.jsx              # Main app container
│   └── App.css              # Global app styles
├── public/                  # Static assets
├── package.json
└── README.md
```

## 🎯 Component Responsibilities

### `App.jsx`
- Main application container
- Manages navigation state (selectedIndex)
- Renders active screen based on navigation
- Provides NavigationBar component

### `components/NavigationBar.jsx`
- Bottom navigation bar with 5 tabs
- Handles tab selection
- Highlights active tab
- Responsive design

### `screens/HomeScreen.jsx`
- Primary dashboard view
- Contains 3 instrument widgets side-by-side
- Manages sensor state (altitude, pitch, roll, heading, GPS)
- Simulates sensor updates (for demo purposes)

### `screens/CameraScreen.jsx`
- MJPEG video stream display
- LED brightness control slider
- HTTP requests to ESP32-CAM endpoints
- Error handling for disconnected camera

### `screens/MapScreen.jsx`
- OpenStreetMap integration using Leaflet
- Displays robot marker at GPS coordinates
- Interactive map controls (zoom, pan)

### `screens/LidarScreen.jsx` & `SettingsScreen.jsx`
- Placeholder screens
- Ready for future implementation

### `widgets/AltimeterWidget.jsx`
- Canvas-based altimeter visualization
- Displays altitude scale (160-260m range)
- Shows current altitude and vertical speed
- Re-renders on altitude changes

### `widgets/ArtificialHorizonWidget.jsx`
- Canvas-based horizon visualization
- Sky (blue) and ground (brown) sections
- Rotates based on roll angle
- Pitch markers and center crosshair
- Re-renders on pitch/roll changes

### `widgets/CompassWidget.jsx`
- Canvas-based compass rose
- 360° degree markers with cardinal directions
- Red north pointer (fixed at top of screen)
- Compass rotates based on heading
- Displays heading value and GPS coordinates

## 🔄 Data Flow

```
App (navigation state)
  └── HomeScreen (sensor state)
        ├── AltimeterWidget (props: altitude, verticalSpeed)
        ├── ArtificialHorizonWidget (props: pitch, roll)
        └── CompassWidget (props: heading, latitude, longitude)
```

## 🎨 Canvas Rendering Pattern

All instrument widgets follow this pattern:

1. **useRef** to get canvas element
2. **useEffect** with dependencies on sensor values
3. **Canvas API** calls to draw instruments
4. **Automatic re-render** when sensor data changes

Example:
```jsx
const canvasRef = useRef(null);

useEffect(() => {
  const canvas = canvasRef.current;
  const ctx = canvas.getContext('2d');
  
  // Clear and redraw
  ctx.clearRect(0, 0, width, height);
  // ... drawing code ...
  
}, [sensorValue]); // Re-run when sensor changes
```

## 📱 Responsive Design

- **Desktop**: 3 widgets side-by-side
- **Tablet**: Stacked widgets
- **Mobile**: Vertical scroll layout

Media queries in `HomeScreen.css` handle layout changes.

## 🔌 External Integrations

- **ESP32-CAM**: HTTP GET requests for stream and LED control
- **OpenStreetMap**: Tile layer from OSM servers
- **Leaflet**: Map rendering and interaction

## 🚀 Performance Optimizations

- Canvas re-rendering only on state changes
- Conditional rendering of screens
- CSS transforms for smooth animations
- Lazy loading of map tiles

## 🛠️ Adding New Features

### New Instrument Widget:
1. Create `WidgetName.jsx` in `widgets/`
2. Implement canvas drawing logic
3. Export and import in `HomeScreen.jsx`
4. Add to widgets container

### New Screen:
1. Create `ScreenName.jsx` in `screens/`
2. Add to screens array in `App.jsx`
3. Add navigation item in `NavigationBar.jsx`

## 📊 State Management

Currently using React `useState` hooks. For complex state:
- Consider Redux or Zustand for global state
- Context API for shared configuration
- WebSocket integration for real-time data
