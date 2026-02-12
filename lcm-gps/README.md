# GPS LCM Publisher for BN-880

LCM publisher for BN-880 GPS module that reads NMEA sentences via serial port.

## Features

- Publishes GPS fix data (position, altitude, speed, track)
- Publishes satellite information (GPS and GLONASS)
- Supports NMEA sentences: GNGGA, GNRMC, GNVTG, GPGSV, GLGSV
- Checksum validation
- Cross-network LCM support (TTL=2)

## Setup

### 1. Generate LCM Python Types

```bash
cd /home/shatapadi/main-code/lcm-gps

# Generate Python classes from LCM schemas
lcm-gen -p *.lcm

# This creates:
# gps/
#   __init__.py
#   gps_fix_t.py
#   satellite_info_t.py
#   satellite_t.py
```

### 2. Install Dependencies

```bash
pip3 install pyserial python-lcm
```

### 3. Find Your GPS Port

```bash
# List serial devices
ls /dev/tty* | grep -E "USB|AMA"

# Common ports:
# - /dev/ttyUSB0  (USB GPS on Linux)
# - /dev/ttyAMA0  (Raspberry Pi GPIO serial)
# - /dev/ttyS0    (Generic serial port)
```

### 4. Set Serial Permissions (if needed)

```bash
# Add user to dialout group
sudo usermod -a -G dialout $USER

# Or give direct permission
sudo chmod 666 /dev/ttyUSB0
```

## Usage

### Run Publisher

```bash
# Default (9600 baud on /dev/ttyUSB0)
python3 gps_publisher.py

# Custom port and baud rate
python3 gps_publisher.py --port /dev/ttyAMA0 --baud 9600

# Custom LCM URL
python3 gps_publisher.py --port /dev/ttyUSB0 --lcm-url "udpm://239.255.76.67:7667?ttl=2"
```

### Run Subscriber (Monitor)

In another terminal:

```bash
python3 gps_subscriber.py
```

### Expected Output

**Publisher:**
```
LCM initialized: udpm://239.255.76.67:7667?ttl=2
Connected to GPS on /dev/ttyUSB0 at 9600 baud
Publishing GPS data...
Press Ctrl+C to stop

GPS Fix: 22.626040°N, 114.026602°E, alt=112.9m, sats=12, speed=2.5km/h
Satellites: GPS=13, GLONASS=8, total=21

--- Stats: 120 sentences, 12 published, 12.0 Hz ---
```

**Subscriber:**
```
======================================================================
GPS FIX - GGA
======================================================================
Position:  22.626040°N, 114.026602°E
Altitude:  112.9 m
Speed:     2.5 km/h (1.3 knots)
Track:     21.1°
Satellites: 12
Fix Quality: 1
HDOP:      0.78
```

## LCM Channels

| Channel          | Message Type        | Description                    |
|------------------|---------------------|--------------------------------|
| `GPS_FIX`        | `gps_fix_t`         | GPS position, speed, track     |
| `GPS_SATELLITES` | `satellite_info_t`  | Satellite visibility and SNR   |

## NMEA Sentence Support

| Sentence | Description                        | Data Extracted              |
|----------|------------------------------------|-----------------------------|
| GNGGA    | Global Positioning System Fix Data | Lat/Lon, Alt, Fix, Sats, HDOP |
| GNRMC    | Recommended Minimum Data           | Lat/Lon, Speed, Track, Date |
| GNVTG    | Track and Ground Speed             | Speed (knots/km/h), Track   |
| GPGSV    | GPS Satellites in View             | GPS satellite details       |
| GLGSV    | GLONASS Satellites in View         | GLONASS satellite details   |

## Troubleshooting

### No Data from Serial Port

```bash
# Test serial port manually
cat /dev/ttyUSB0

# Should see NMEA sentences like:
# $GNGGA,073114.00,2237.56240,N,11401.59614,E,1,12...
```

### Permission Denied

```bash
# Check current permissions
ls -l /dev/ttyUSB0

# Give permission
sudo chmod 666 /dev/ttyUSB0

# Or add to dialout group (permanent)
sudo usermod -a -G dialout $USER
# Then logout and login again
```

### Wrong Baud Rate

BN-880 typically uses **9600 baud**. If no data, try:
- 4800
- 9600 (most common)
- 38400
- 115200

### MacBook Not Receiving

Same as lidar setup:
1. Make sure both machines on same network
2. Check firewall settings
3. Publisher uses `ttl=2` by default (should work across subnet)

### Invalid Checksum Errors

If you see many checksum errors:
- Check serial connection quality
- Try different baud rate
- Check for electromagnetic interference

## Integration with Robot

### With LiDAR Publisher

Both GPS and LiDAR can publish simultaneously:

**Terminal 1 - LiDAR:**
```bash
cd /home/shatapadi/main-code/lidar-test/publisher
LCM_DEFAULT_URL='udpm://239.255.76.67:7667?ttl=2' python3 src/main.py --simulate
```

**Terminal 2 - GPS:**
```bash
cd /home/shatapadi/main-code/lcm-gps
python3 gps_publisher.py --port /dev/ttyUSB0
```

**Terminal 3 - Monitor Both:**
```bash
# Option 1: Use lcm-spy (graphical)
lcm-spy

# Option 2: Custom subscriber for both
# (you can create a combined subscriber)
```

## GPS Data Fields

### gps_fix_t

| Field                  | Type    | Description                              |
|------------------------|---------|------------------------------------------|
| `timestamp_us`         | int64   | System timestamp (microseconds)          |
| `gps_time_us`          | int64   | GPS time since midnight UTC              |
| `fix_quality`          | int8    | 0=invalid, 1=GPS, 2=DGPS, 4=RTK          |
| `fix_mode`             | int8    | A=autonomous, D=differential, E=estimated|
| `satellites_used`      | int8    | Number of satellites in fix              |
| `latitude_deg`         | double  | Latitude (+ = North)                     |
| `longitude_deg`        | double  | Longitude (+ = East)                     |
| `altitude_m`           | double  | Altitude above MSL                       |
| `geoid_separation_m`   | double  | Geoid height                             |
| `hdop`                 | float   | Horizontal dilution of precision         |
| `speed_knots`          | float   | Speed over ground (knots)                |
| `speed_kmh`            | float   | Speed over ground (km/h)                 |
| `track_deg`            | float   | Course over ground (degrees)             |
| `date`                 | int32   | Date (DDMMYY format)                     |

### satellite_info_t

| Field                          | Type         | Description                     |
|--------------------------------|--------------|---------------------------------|
| `timestamp_us`                 | int64        | System timestamp                |
| `gps_satellites_in_view`       | int8         | Number of GPS satellites        |
| `glonass_satellites_in_view`   | int8         | Number of GLONASS satellites    |
| `num_satellites`               | int8         | Total satellites in array       |
| `satellites[32]`               | satellite_t  | Array of satellite data         |

### satellite_t

| Field      | Type  | Description                          |
|------------|-------|--------------------------------------|
| `prn`      | int8  | Satellite ID number                  |
| `elevation`| int8  | Elevation angle (0-90°)              |
| `azimuth`  | int16 | Azimuth angle (0-359°)               |
| `snr`      | int8  | Signal-to-noise ratio (dB, 0-99)     |

## References

- [BN-880 GPS Module](https://www.u-blox.com/en/product/neo-m8-series)
- [NMEA 0183 Protocol](https://en.wikipedia.org/wiki/NMEA_0183)
- [LCM Documentation](https://lcm-proj.github.io/)
