# Shatapadi LiDAR Mapping Application

Real-time 2D/3D LiDAR mapping visualization with LCM integration for hexapod robotics.

## Features

- **Real-time visualization**: 2D top-down view and 3D point cloud rendering
- **LCM Integration**: Subscribe to LiDAR data streams via LCM
- **Simulated Mode**: Built-in data generator for development/testing
- **Map Building**: Accumulate scans into occupancy grid and point cloud
- **Replay**: Store and replay recent frames with step-forward/backward
- **Export**: Save point clouds to PLY format with metadata
- **Interactive Controls**: Pan, zoom, rotate with mouse; keyboard shortcuts

## Installation

### Prerequisites

- Python 3.8+
- OpenGL support (usually pre-installed on most systems)
- (Optional) LCM library for real robot data

### Setup

1. **Clone/Navigate to project directory**:
   ```bash
   cd shatapadi-mapping
   ```

2. **Create virtual environment** (recommended):
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

4. **Install LCM** (optional, for real robot):
   
   **Via conda**:
   ```bash
   conda install -c conda-forge lcm
   ```
   
   **Or build from source**:
   ```bash
   git clone https://github.com/lcm-proj/lcm
   cd lcm
   mkdir build && cd build
   cmake ..
   make
   sudo make install
   pip install ../lcm-python
   ```

## Quick Start

### Run with Simulated Data (No Robot Required)

```bash
python src/main.py --simulate
```

This starts the GUI with a synthetic LiDAR stream showing rotating scans.

### Run with Real LCM Data

```bash
python src/main.py --channel LIDAR_SCAN
```

Replace `LIDAR_SCAN` with your actual LCM channel name.

### Run Simulator Only (for testing)

```bash
python src/simulated_lcm.py --channel TEST_LIDAR --rate 10
```

Then in another terminal:
```bash
python src/main.py --channel TEST_LIDAR
```

## Usage

### Keyboard Shortcuts

- **Space**: Toggle Live/Pause
- **R**: Toggle Replay Mode
- **C**: Clear Map
- **Q**: Quit Application
- **1**: Switch to 2D View
- **2**: Switch to 3D View

### Mouse Controls

**2D View**:
- Left Click + Drag: Pan
- Scroll: Zoom

**3D View**:
- Left Click + Drag: Rotate view
- Right Click + Drag: Pan
- Scroll: Zoom in/out

### GUI Controls

- **Live/Pause Button**: Start/stop map updates
- **Clear Map**: Reset accumulated points
- **Replay Controls**: Step through stored frames
- **Transform Panel**: Adjust incoming scan alignment (x, y, theta)
- **Export Button**: Save current map as PLY file
- **Status Bar**: Shows frame count, point count, FPS

## Configuration

### Command-line Arguments

```bash
python src/main.py [OPTIONS]

Options:
  --simulate          Run with simulated LCM data
  --channel NAME      LCM channel name (default: LIDAR_SCAN)
  --rate HZ           Update rate in Hz (default: 30)
  --buffer-size N     Number of frames to buffer for replay (default: 100)
  --map-size M        Map grid size in meters (default: 50.0)
  --resolution R      Grid resolution in meters (default: 0.1)
```

### Map Settings

Edit in `src/main.py` or pass as arguments:

- **MAP_SIZE**: World map extent in meters (e.g., 50.0 = 50m x 50m)
- **RESOLUTION**: Grid cell size in meters (0.1 = 10cm cells)
- **BUFFER_SIZE**: How many recent frames to keep for replay
- **UPDATE_RATE**: GUI refresh rate (20-30 Hz recommended)

## Adapting to Your LCM Messages

The application expects LCM messages with this structure:

```python
# Example LCM message structure
class lidar_scan_t:
    int64_t timestamp;      # microseconds
    int32_t num_points;
    float ranges[];         # distance in meters
    float angles[];         # angle in radians
```

**To adapt to your message format**:

1. Open `src/lcm_listener.py`
2. Update the import to match your LCM type:
   ```python
   # Replace this line:
   from your_lcm_package import lidar_scan_t
   ```
3. Modify `decode_message()` to extract your fields:
   ```python
   def decode_message(self, msg):
       # Adapt to your message structure
       points = np.column_stack((
           msg.ranges * np.cos(msg.angles),
           msg.ranges * np.sin(msg.angles)
       ))
       return {
           'timestamp': msg.timestamp,
           'points': points
       }
   ```

## File Structure

```
shatapadi-mapping/
├── README.md
├── requirements.txt
├── src/
│   ├── main.py              # Application entry point
│   ├── gui_main.py          # PySide6 GUI components
│   ├── lcm_listener.py      # LCM subscription & decoding
│   ├── map_builder.py       # Map accumulation & occupancy grid
│   ├── renderer_2d.py       # 2D visualization (pyqtgraph)
│   ├── renderer_3d.py       # 3D point cloud viewer (OpenGL)
│   ├── simulated_lcm.py     # Synthetic data generator
│   └── utils.py             # Helper functions
└── tests/
    ├── test_map_builder.py
    ├── test_lcm_simulator.py
    └── test_utils.py
```

## Development & Testing

### Run Tests

```bash
pytest tests/
```

### Run with Verbose Output

```bash
python src/main.py --simulate --verbose
```

### Generate Test Data

```bash
# Terminal 1: Start simulator
python src/simulated_lcm.py --channel TEST --rate 10

# Terminal 2: Run app
python src/main.py --channel TEST
```

## Troubleshooting

### "No module named 'lcm'"

Install LCM library or run in simulated mode with `--simulate` flag.

### Poor Performance / Slow Rendering

- Reduce update rate: `--rate 20`
- Reduce map size: `--map-size 20`
- Increase resolution: `--resolution 0.2`
- Close other GPU-intensive applications

### "OpenGL not available"

Install OpenGL drivers for your system:
- **Linux**: `sudo apt-get install python3-opengl`
- **macOS**: Usually pre-installed
- **Windows**: Update graphics drivers

### No Data Appearing

- Check LCM channel name matches
- Verify LCM messages are being published (use `lcm-spy`)
- Check firewall settings (LCM uses UDP multicast)

## Export Format

Exported PLY files contain:
- XYZ coordinates for each point
- Timestamp metadata in header
- ASCII format (easily readable/editable)

Example header:
```
ply
format ascii 1.0
comment Generated by Shatapadi Mapping
comment Timestamp: 2026-01-08T12:34:56
element vertex 12345
property float x
property float y
property float z
end_header
```

## Performance Tips

- Use NumPy arrays for all point operations
- Limit buffer size if RAM is constrained
- Export regularly and clear map for long sessions
- Use 2D view for better performance with large datasets

## License

MIT License - See LICENSE file for details

## Contributing

Contributions welcome! Please:
1. Fork the repository
2. Create a feature branch
3. Add tests for new functionality
4. Submit a pull request

## Support

For issues specific to:
- **LCM integration**: Check LCM documentation at https://lcm-proj.github.io/
- **Hexapod robot**: Refer to your robot's LCM message definitions
- **This application**: Open an issue in the project repository
