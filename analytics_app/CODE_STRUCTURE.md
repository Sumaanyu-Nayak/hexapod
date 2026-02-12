# Analytics App - Code Structure

## 📁 Project Structure

```
lib/
├── main.dart                          # App entry point
├── screens/
│   └── home_screen.dart              # Main home screen with navigation
├── widgets/
│   ├── altimeter_widget.dart         # Altimeter display widget
│   ├── artificial_horizon_widget.dart # Artificial horizon display widget
│   └── compass_widget.dart           # Compass display widget
└── painters/
    ├── altimeter_painter.dart        # Custom painter for altimeter
    ├── horizon_painter.dart          # Custom painter for artificial horizon
    └── compass_painter.dart          # Custom painter for compass
```

## 🎯 Module Responsibilities

### `main.dart`
- Application entry point
- Configures landscape-only orientation
- Sets up app theme and routes

### `screens/home_screen.dart`
- Main navigation and state management
- Handles tab switching (Home, Camera, Map, Controls, Settings)
- Manages sensor data (altitude, pitch, roll, heading, GPS)
- Builds map view with robot location marker

### `widgets/`
- **altimeter_widget.dart**: Displays altitude and vertical speed
- **artificial_horizon_widget.dart**: Shows pitch and roll indicators
- **compass_widget.dart**: Displays heading and GPS coordinates

### `painters/`
- **altimeter_painter.dart**: Custom canvas drawing for altimeter scale
- **horizon_painter.dart**: Custom canvas drawing for sky/ground horizon
- **compass_painter.dart**: Custom canvas drawing for compass rose

## 🚀 Benefits of Modular Structure

1. **Separation of Concerns**: Each widget and painter has a single responsibility
2. **Reusability**: Widgets can be easily reused in other screens
3. **Maintainability**: Easy to locate and update specific components
4. **Testability**: Individual modules can be tested independently
5. **Scalability**: New features can be added without affecting existing code

## 🔧 Adding New Features

### Adding a new widget:
1. Create file in `widgets/` directory
2. Create corresponding painter in `painters/` if needed
3. Import and use in `screens/home_screen.dart`

### Adding a new screen:
1. Create file in `screens/` directory
2. Add route in `main.dart` if needed
3. Add navigation logic in appropriate screen
