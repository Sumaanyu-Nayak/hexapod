# Shatapadi LiDAR Publisher

**Raspberry Pi LiDAR data publisher that streams scans over LCM network for remote visualization.**

This application reads data from RPLiDAR (or compatible) sensors, processes the scans, and publishes them over LCM (Lightweight Communications and Marshalling) for consumption by remote applications like the Shatapadi Mapping GUI.

---

## Features

- **Hardware Support**: Auto-detects RPLiDAR A1/A2/A3 via vendor SDK, fallback to generic serial
- **Simulated Mode**: Built-in simulator for testing without hardware
- **Robust Processing**: Polar-to-Cartesian conversion, range filtering, calibration offsets
- **Network Publishing**: Publishes over LCM with optional zlib compression
- **Thread-Safe Architecture**: Background reader and publisher threads with bounded queues
- **Automatic Reconnection**: Exponential backoff reconnection on device disconnect
- **Systemd Integration**: Runs as a system service with auto-restart
- **Configurable**: TOML configuration files + command-line overrides
- **Diagnostics**: Comprehensive logging with scan rate, frame statistics

---

## Hardware Wiring

### RPLiDAR A2/A3 Connections

| RPLiDAR Pin | Raspberry Pi Pin | Notes                          |
|-------------|------------------|--------------------------------|
| 5V (Red)    | Pin 2 (5V)      | Power (800mA max)              |
| GND (Black) | Pin 6 (GND)     | Ground                         |
| TX (Green)  | Pin 10 (RXD)    | Connect to UART RX             |
| RX (Blue)   | Pin 8 (TXD)     | Connect to UART TX             |
| Motor PWM   | (Optional)      | For motor speed control        |

### Important Notes

1. **Power**: RPLiDAR requires 5V with up to 800mA. Ensure your power supply can handle this.
2. **Serial Port**: The USB adapter creates `/dev/ttyUSB0` (or use GPIO UART)
3. **Permissions**: Add your user to the `dialout` group to access serial ports

---

## Installation

### 1. System Dependencies

```bash
# Update system
sudo apt update && sudo apt upgrade -y

# Install Python 3 and pip
sudo apt install python3 python3-pip python3-venv -y

# Install system libraries
sudo apt install build-essential python3-dev -y
```

### 2. Serial Port Access

```bash
# Add user to dialout group
sudo usermod -a -G dialout $USER

# Enable UART (if using GPIO pins instead of USB)
sudo raspi-config
# Navigate to: Interface Options → Serial Port
# Disable login shell over serial: No
# Enable serial port hardware: Yes

# Reboot to apply
sudo reboot
```

### 3. Install Python Dependencies

```bash
# Clone/copy the project to Raspberry Pi
cd /home/pi
git clone <your-repo-url> shatapadi-publisher
cd shatapadi-publisher

# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Install RPLiDAR SDK (for RPLiDAR devices)
pip install rplidar-roboticia

# Install LCM (optional, see below for installation)
```

### 4. Install LCM (Lightweight Communications and Marshalling)

LCM is not available via pip for ARM. Build from source:

```bash
# Install dependencies
sudo apt install libglib2.0-dev openjdk-11-jdk cmake -y

# Clone and build LCM
cd /tmp
git clone https://github.com/lcm-proj/lcm.git
cd lcm
mkdir build && cd build
cmake ..
make
sudo make install
sudo ldconfig

# Build Python bindings
cd ../lcm-python
python3 setup.py install

# Verify installation
python3 -c "import lcm; print('LCM installed successfully')"
```

### 5. Generate LCM Bindings (Optional)

If you modify the LCM schema:

```bash
cd /home/pi/shatapadi-publisher
lcm-gen -p lidar_frame.lcm
# This generates lidar/lidar_frame_t.py
```

---

## Configuration

### Configuration File

Copy the default config and customize:

```bash
cp config/default_config.toml config/config.toml
nano config/config.toml
```

Key settings:

```toml
[device]
port = "/dev/ttyUSB0"        # Serial port
baudrate = 115200             # 115200 for A2/A3, 256000 for A1
device_id = "rplidar_a2_01"   # Unique identifier

[scanning]
scan_rate_hz = 10.0           # Target scan rate
min_distance_m = 0.15         # Minimum valid distance
max_distance_m = 12.0         # Maximum valid distance

[publishing]
lcm_channel = "LIDAR_FRAME"   # LCM channel name
publish_rate_hz = 10.0        # Max publish rate
compress = true               # Enable compression

[queue]
max_size = 10                 # Buffer size
overflow_policy = "drop_oldest"  # or "drop_latest"
```

---

## Usage

### Quick Start - Simulated Mode

Test the application without hardware:

```bash
cd /home/pi/shatapadi-publisher
source venv/bin/activate

# Run in simulated mode
python3 src/main.py --simulate
```

You should see:

```
============================================================
Shatapadi LiDAR Publisher
============================================================
Mode: SIMULATION
LCM Channel: LIDAR_FRAME
Publish Rate: 10.0 Hz
Compression: DISABLED
Queue Size: 10
============================================================

INFO - Simulated LiDAR initialized: 10.0 Hz, 360 points/scan
INFO - ScanProcessor initialized: range=[0.15, 12.00]m...
INFO - LCM initialized: channel=LIDAR_FRAME...
INFO - Application started successfully
Press Ctrl+C to stop
```

### Hardware Mode

With RPLiDAR connected:

```bash
# Check device is detected
ls -l /dev/ttyUSB*

# Run with hardware
python3 src/main.py --device /dev/ttyUSB0
```

### Command-Line Options

```bash
python3 src/main.py [OPTIONS]

Options:
  --simulate              Use simulated LiDAR data
  --config PATH           Configuration file (TOML)
  --device PORT           Serial device (/dev/ttyUSB0)
  --baud RATE             Baud rate (115200, 256000)
  --publish-rate HZ       Max publish rate
  --compress              Enable compression
  --channel NAME          LCM channel name
  --queue-size N          Queue buffer size
  --log-level LEVEL       DEBUG, INFO, WARNING, ERROR
  --log-file PATH         Log file path
```

### Examples

```bash
# Custom device and baud rate
python3 src/main.py --device /dev/ttyUSB1 --baud 256000

# High-rate publishing with compression
python3 src/main.py --publish-rate 15 --compress

# Debug logging
python3 src/main.py --log-level DEBUG --log-file debug.log
```

---

## Testing the Pipeline

### 1. Start Publisher (Simulated)

In one terminal:

```bash
cd /home/pi/shatapadi-publisher
python3 src/main.py --simulate
```

### 2. Run Test Subscriber

In another terminal:

```bash
cd /home/pi/shatapadi-publisher
python3 test_subscriber.py
```

You should see:

```
Subscribed to LIDAR_FRAME
Waiting for messages...

First frame received:
  Scan ID: 0
  Points: 360
  Timestamp: 1673123456789012

Frames: 10, FPS: 10.0, Avg points/frame: 360, Missed: 0
```

### 3. Run Unit Tests

```bash
cd /home/pi/shatapadi-publisher
pytest tests/ -v
```

---

## Network Setup for Internet Publishing

LCM uses UDP multicast by default, which doesn't work over the internet. Use one of these solutions:

### Option 1: WireGuard VPN (Recommended)

WireGuard creates a secure virtual LAN, allowing LCM to work unchanged.

**On Raspberry Pi:**

```bash
sudo apt install wireguard

# Generate keys
wg genkey | tee privatekey | wg pubkey > publickey

# Create config
sudo nano /etc/wireguard/wg0.conf
```

```ini
[Interface]
PrivateKey = <raspberry-pi-private-key>
Address = 10.0.0.2/24
ListenPort = 51820

[Peer]
PublicKey = <laptop-public-key>
AllowedIPs = 10.0.0.1/32
Endpoint = <laptop-public-ip>:51820
PersistentKeepalive = 25
```

```bash
# Start WireGuard
sudo wg-quick up wg0
sudo systemctl enable wg-quick@wg0
```

**On Laptop:** Similar setup with roles reversed.

**Run Publisher:**

```bash
# LCM will use the WireGuard interface automatically
python3 src/main.py
```

### Option 2: Tailscale (Easiest)

Tailscale provides zero-config VPN:

```bash
# Install on Raspberry Pi
curl -fsSL https://tailscale.com/install.sh | sh
sudo tailscale up

# Install on laptop
# Follow instructions at https://tailscale.com/download

# Both devices get 100.x.x.x addresses
# LCM works transparently!
```

### Option 3: LCM UDP Unicast

For direct internet publishing (less secure):

```toml
# In config.toml
[network]
lcm_url = "udpm://239.255.76.67:7667?ttl=0"
```

Then use SSH tunneling or configure firewall to forward UDP port 7667.

**See `src/net_tunnel_instructions.md` for detailed network setup.**

---

## Systemd Service Setup

### 1. Install Service

```bash
# Copy service file
sudo cp systemd/raspi-rplidar-publisher.service /etc/systemd/system/

# Edit paths in service file if needed
sudo nano /etc/systemd/system/raspi-rplidar-publisher.service

# Reload systemd
sudo systemctl daemon-reload

# Enable service
sudo systemctl enable raspi-rplidar-publisher.service

# Start service
sudo systemctl start raspi-rplidar-publisher.service
```

### 2. Manage Service

```bash
# Check status
sudo systemctl status raspi-rplidar-publisher.service

# View logs
sudo journalctl -u raspi-rplidar-publisher.service -f

# Restart
sudo systemctl restart raspi-rplidar-publisher.service

# Stop
sudo systemctl stop raspi-rplidar-publisher.service
```

---

## Troubleshooting

### No Data from LiDAR

```bash
# Check device connection
ls -l /dev/ttyUSB*

# Check permissions
groups  # Should include 'dialout'

# Test serial communication
sudo apt install minicom
minicom -D /dev/ttyUSB0 -b 115200
```

### LCM Not Publishing

```bash
# Check LCM installation
python3 -c "import lcm; print(lcm.__file__)"

# Test local publishing
python3 src/main.py --simulate

# In another terminal
python3 test_subscriber.py

# Check firewall
sudo ufw status
```

### High Frame Drops

```bash
# Increase queue size
python3 src/main.py --queue-size 20

# Reduce publish rate
python3 src/main.py --publish-rate 5

# Enable compression
python3 src/main.py --compress
```

### Motor Not Spinning

RPLiDAR motor issues:

```bash
# Check power supply (needs 5V 800mA)
# Try increasing motor PWM in code (if connected)
# Ensure USB cable is data-capable, not power-only
```

---

## Project Structure

```
publisher/
├── src/
│   ├── main.py              # Main application entry point
│   ├── lidar_driver.py      # Hardware driver with auto-detection
│   ├── simulated_lidar.py   # Simulated data generator
│   ├── scan_processor.py    # Polar→Cartesian processing
│   ├── lcm_publisher.py     # LCM publishing with compression
│   ├── queue_manager.py     # Thread-safe queue management
│   └── utils.py             # Utilities (config, logging, time)
├── tests/
│   ├── test_scan_processor.py       # Processing tests
│   ├── test_lcm_publisher_encoding.py
│   └── test_simulated_lidar.py
├── config/
│   └── default_config.toml  # Default configuration
├── systemd/
│   └── raspi-rplidar-publisher.service  # Systemd service
├── lidar_frame.lcm          # LCM type definition
├── test_subscriber.py       # Test subscriber script
├── requirements.txt         # Python dependencies
└── README.md               # This file
```

---

## Development

### Running Tests

```bash
# All tests
pytest tests/ -v

# Specific test file
pytest tests/test_scan_processor.py -v

# With coverage
pytest tests/ --cov=src --cov-report=html
```

### Code Formatting

```bash
# Format code
black src/ tests/

# Lint
pylint src/
```

---

## License

MIT License - See LICENSE file for details.

---

## Support

For issues and questions:
- GitHub Issues: https://github.com/your-repo/issues
- Documentation: https://your-docs-site.com

---

## Credits

- LCM: https://github.com/lcm-proj/lcm
- RPLiDAR SDK: https://github.com/SkoltechRobotics/rplidar

