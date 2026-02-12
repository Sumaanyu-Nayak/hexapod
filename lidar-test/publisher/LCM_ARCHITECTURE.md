# LCM Integration Architecture

## Overview

The LiDAR publisher now correctly uses the LCM framework as defined in `lidar_frame.lcm`.

## Data Flow

```
┌─────────────────────────────────────────────────────────────────┐
│                     LiDAR Publisher Pipeline                    │
└─────────────────────────────────────────────────────────────────┘

1. HARDWARE LAYER
   ├─ LidarDriver (serial communication)
   └─ SimulatedLidar (testing)
              │
              ↓
   Produces: LidarScan (polar coordinates)

2. PROCESSING LAYER
   └─ ScanProcessor
      ├─ Polar → Cartesian conversion
      ├─ Distance filtering
      ├─ Calibration & rotation
      └─ Downsampling
              │
              ↓
   Produces: ProcessedScan
      └─ points: Nx3 numpy array [x, y, intensity]
      └─ metadata: timestamp, scan_id, scan_rate

3. SERIALIZATION LAYER (UPDATED ✓)
   └─ LCMPublisher._encode_frame()
      ├─ ProcessedScan → lidar_frame_t (LCM type)
      │  └─ points Nx3 array → point2d_t[] objects
      ├─ frame.encode() → bytes (LCM serialization)
      └─ Optional: zlib compression
              │
              ↓
   Produces: LCM Message Bytes
      └─ Proper LCM format with fingerprint validation

4. NETWORK LAYER
   └─ LCM Publish
      └─ Channel: "LIDAR_FRAME"
      └─ Format: Binary LCM serialization
              │
              ↓
   Transmitted: Multicast/Network

5. SUBSCRIBER LAYER (Any system)
   └─ LCMSubscriber
      ├─ Receive bytes on "LIDAR_FRAME" channel
      ├─ decode_frame() → lidar_frame_t (LCM deserialization)
      └─ Convert back to ProcessedScan
              │
              ↓
   Available: lidar_frame_t with all metadata
```

## File Responsibilities

### Schema Definition
- **lidar_frame.lcm** - LCM message schema (source of truth)
  - Defines `lidar_frame_t` structure
  - Defines `point2d_t` structure
  - Defines all fields and their types

### Generated Code (Auto-generated from .lcm)
- **lidar/lidar_frame_t.py** - Main frame type
  - `__init__()` - Initialize fields
  - `encode()` - Serialize to bytes
  - `decode()` - Deserialize from bytes
  - `_get_packed_fingerprint()` - LCM hash validation

- **lidar/point2d_t.py** - Point type
  - `__init__()` - Initialize (x, y, intensity)
  - `encode()` - Serialize point
  - `decode()` - Deserialize point
  - `_get_packed_fingerprint()` - LCM hash validation

### Publisher Code (Updated)
- **src/lcm_publisher.py** - Main integration point
  - `LCMPublisher.publish()` - Entry point
  - `_encode_frame()` - Creates lidar_frame_t, populates from ProcessedScan
  - `decode_frame()` - Deserializes lidar_frame_t back to ProcessedScan

### Data Classes
- **src/scan_processor.py** - ProcessedScan
  - Internal representation (numpy arrays)
  - Used between processing and publisher

## Class Hierarchy

```
                    lidar_frame_t (LCM Type)
                           │
                    ┌──────┴──────┐
                    │             │
              timestamp_us    point2d_t[] (1-N)
              scan_id             │
              num_points      ┌───┴───┐
              device_id       │       │
              scan_rate_hz    x       y
              robot_x         intensity
              robot_y    
              robot_theta
              compressed
              compressed_data
              compressed_size


            ProcessedScan (Internal)
                   │
         ┌─────────┴──────────┐
         │                    │
    timestamp_us         points[Nx3]
    scan_id              ├─ x
    num_points           ├─ y
    scan_rate_hz         └─ intensity
```

## Conversion Functions

### ProcessedScan → lidar_frame_t
```python
frame = lidar_frame_t()
frame.timestamp_us = scan.timestamp_us
frame.scan_id = scan.scan_id
frame.num_points = scan.num_points
frame.device_id = device_id
frame.scan_rate_hz = scan.scan_rate_hz

# Points conversion
frame.points = []
for i in range(scan.num_points):
    pt = point2d_t()
    pt.x = float(scan.points[i, 0])
    pt.y = float(scan.points[i, 1])
    pt.intensity = float(scan.points[i, 2])
    frame.points.append(pt)
```

### lidar_frame_t → ProcessedScan
```python
frame = lidar_frame_t.decode(message_bytes)
points = np.zeros((frame.num_points, 3), dtype=np.float32)
for i, pt in enumerate(frame.points):
    points[i, 0] = pt.x
    points[i, 1] = pt.y
    points[i, 2] = pt.intensity

scan = ProcessedScan(
    timestamp_us=frame.timestamp_us,
    scan_id=frame.scan_id,
    points=points,
    num_points=frame.num_points,
    scan_rate_hz=frame.scan_rate_hz
)
```

## LCM Message Format

### Wire Format (Binary)
```
[Fingerprint (8 bytes)]
[timestamp_us (8 bytes, int64)]
[scan_id (4 bytes, int32)]
[num_points (4 bytes, int32)]
[device_id_length (4 bytes, uint32)]
[device_id (string)]
[scan_rate_hz (4 bytes, float)]
[compressed (1 byte, boolean)]
[point_0...point_N] (num_points × 12 bytes each)
  └─ Each point: x (float), y (float), intensity (float)
[compressed_size (4 bytes, int32)]
[compressed_data (if compressed=true)]
[robot_x (4 bytes, float)]
[robot_y (4 bytes, float)]
[robot_theta (4 bytes, float)]
```

### Fingerprint Validation
- LCM includes a fingerprint to detect schema mismatches
- Both sender and receiver must have matching types
- Automatically verified during decode

## Integration Points

### Publisher Usage (main.py)
```python
publisher = LCMPublisher(
    channel="LIDAR_FRAME",
    device_id="rplidar_a2_01",
    compress=True,
    max_rate_hz=10.0
)
publisher.publish(processed_scan, scan_rate_hz=15.0)
```

### Subscriber Usage (external code)
```python
# C++, Python, Java, etc. with LCM
frame = lidar_frame_t()
frame.decode(message_bytes)
# Access: frame.points[i].x, frame.points[i].y, frame.points[i].intensity
```

## Benefits of This Architecture

1. **Schema-First Design** - Single source of truth in .lcm file
2. **Language Agnostic** - Can write subscribers in any language with LCM support
3. **Type Safe** - Generated code with compile-time checking
4. **Efficient** - Binary serialization with compression support
5. **Versioning** - Fingerprints detect incompatible versions
6. **Standardized** - Follows LCM best practices and conventions

## Testing & Verification

✓ **test_lcm_integration.py** - Verifies encode/decode round-trip
✓ **lcm_usage_examples.py** - Demonstrates proper usage patterns
✓ **All conversions tested** - Point data integrity verified
