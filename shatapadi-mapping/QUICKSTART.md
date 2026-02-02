# Shatapadi Mapping - Quick Start Guide

## Installation

1. **Navigate to project directory**:
   ```bash
   cd shatapadi-mapping
   ```

2. **Run the demo script** (recommended for first time):
   ```bash
   chmod +x run_demo.sh
   ./run_demo.sh
   ```

   This will:
   - Create a virtual environment
   - Install all dependencies
   - Start the application with simulated data

3. **Or install manually**:
   ```bash
   python3 -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   pip install -r requirements.txt
   ```

## Running the Application

### Option 1: Simulated Mode (No Robot Required)

```bash
python src/main.py --simulate
```

This generates synthetic LiDAR data showing a rotating scan pattern with a moving obstacle.

### Option 2: With Real LCM Data

```bash
python src/main.py --channel LIDAR_SCAN
```

Replace `LIDAR_SCAN` with your actual LCM channel name.

### Option 3: Run LCM Simulator in Separate Process

Terminal 1 (Simulator):
```bash
python src/simulated_lcm.py --channel TEST_LIDAR --rate 10
```

Terminal 2 (Application):
```bash
python src/main.py --channel TEST_LIDAR
```

## Using the GUI

### Main Controls

- **Live/Pause Button**: Toggle data acquisition
- **Enable Replay**: Switch to replay mode to review captured frames
- **Clear Map**: Reset all accumulated data
- **Export PLY**: Save point cloud to file
- **Reset View**: Return camera to default position

### Transform Settings

Adjust incoming scan alignment:
- **X (m)**: Horizontal translation
- **Y (m)**: Vertical translation
- **θ (deg)**: Rotation angle

### Keyboard Shortcuts

- `Space` - Toggle Live/Pause
- `R` - Toggle Replay Mode
- `C` - Clear Map
- `Q` - Quit
- `1` - Switch to 2D View
- `2` - Switch to 3D View

### Mouse Controls

**2D View**:
- Drag: Pan
- Scroll: Zoom

**3D View**:
- Left Click + Drag: Rotate
- Right Click + Drag: Pan
- Scroll: Zoom

## Running Tests

```bash
# Run all tests
pytest tests/ -v

# Run specific test file
pytest tests/test_map_builder.py -v

# Run with coverage
pytest tests/ --cov=src
```

## Adapting to Your Robot

1. **Find your LCM message type**:
   - Check your robot's LCM message definitions
   - Note the message class name (e.g., `lidar_scan_t`)

2. **Edit `src/lcm_listener.py`**:
   - Line ~15: Import your message type
   - Line ~150: Update `_default_decoder()` to decode your message

   Example:
   ```python
   from your_lcm_package import lidar_scan_t
   
   def _default_decoder(self, data: bytes) -> Optional[LidarFrame]:
       msg = lidar_scan_t.decode(data)
       points = self._polar_to_cartesian(msg.ranges, msg.angles)
       return LidarFrame(
           timestamp=msg.timestamp,
           points=points,
           ranges=msg.ranges,
           angles=msg.angles
       )
   ```

3. **Test with your robot**:
   ```bash
   python src/main.py --channel YOUR_CHANNEL_NAME
   ```

## Exporting Data

1. Click **Export PLY** button
2. Choose file location
3. File is saved in PLY ASCII format
4. Can be opened in:
   - CloudCompare
   - MeshLab
   - Blender
   - ParaView

## Troubleshooting

### "No module named 'lcm'"

Run in simulated mode:
```bash
python src/main.py --simulate
```

Or install LCM:
```bash
conda install -c conda-forge lcm
```

### Poor Performance

Reduce update rate:
```bash
python src/main.py --simulate --rate 20
```

Reduce map size:
```bash
python src/main.py --simulate --map-size 20
```

### No Data Appearing

- Check LCM channel name matches
- Verify messages are being published: `lcm-spy`
- Check firewall settings
- Try simulated mode to verify GUI works

## Advanced Usage

### Custom Map Settings

```bash
python src/main.py \
  --simulate \
  --map-size 30.0 \
  --resolution 0.05 \
  --buffer-size 200 \
  --rate 30
```

### Environment Variables

Set default channel:
```bash
export LIDAR_CHANNEL=HEXAPOD_LIDAR
python src/main.py --channel $LIDAR_CHANNEL
```

## Development

### Project Structure

```
shatapadi-mapping/
├── src/
│   ├── main.py           # Entry point
│   ├── gui_main.py       # GUI components
│   ├── lcm_listener.py   # LCM subscription
│   ├── map_builder.py    # Map accumulation
│   ├── renderer_2d.py    # 2D visualization
│   ├── renderer_3d.py    # 3D visualization
│   ├── simulated_lcm.py  # Data simulator
│   └── utils.py          # Utilities
└── tests/
    ├── test_map_builder.py
    ├── test_lcm_simulator.py
    └── test_utils.py
```

### Adding Features

1. Fork the project
2. Create feature branch
3. Add tests for new functionality
4. Submit pull request

## Support

For issues:
1. Check this guide
2. Review README.md
3. Check test files for usage examples
4. Review source code documentation

## Next Steps

- Integrate with your hexapod's LCM stream
- Tune transform parameters for scan alignment
- Experiment with map settings
- Export maps for offline analysis
- Extend with custom visualization features
