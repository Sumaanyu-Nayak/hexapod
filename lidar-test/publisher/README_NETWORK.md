# Receiving LCM Messages Across Network

## Problem
MacBook on the same network cannot receive LiDAR data from the publisher.

## Root Cause
LCM uses UDP multicast by default with TTL=0, which only works on the same machine. For cross-network communication, you need to increase the TTL (Time To Live).

## Solution

### 1. Update Publisher Configuration

Edit `config/config.toml`:

```toml
[network]
lcm_url = "udpm://239.255.76.67:7667?ttl=255"
```

**TTL Values:**
- `ttl=0` - Same machine only (default)
- `ttl=1` - Same subnet
- `ttl=255` - Cross-network (maximum)

### 2. On Publisher (Linux/Raspberry Pi)

```bash
cd /home/shatapadi/main-code/lidar-test/publisher
source ../lider-venv/bin/activate
python3 src/main.py --config config/config.toml
```

### 3. On Subscriber (MacBook)

Create a subscriber script or use the monitor:

```python
#!/usr/bin/env python3
import lcm
from lidar.lidar_frame_t import lidar_frame_t

def handler(channel, data):
    frame = lidar_frame_t.decode(data)
    print(f"Received scan {frame.scan_id}: {frame.num_points} points")

# Use the SAME URL with ttl=255
lc = lcm.LCM("udpm://239.255.76.67:7667?ttl=255")
lc.subscribe("LIDAR_FRAME", handler)

print("Listening for LIDAR_FRAME messages...")
while True:
    lc.handle()
```

### 4. Firewall Configuration

**On Linux/Raspberry Pi:**
```bash
# Allow LCM multicast
sudo ufw allow 7667/udp
```

**On MacBook:**
```bash
# Check if firewall is blocking
sudo /usr/libexec/ApplicationFirewall/socketfilterfw --getglobalstate

# If enabled, allow Python
sudo /usr/libexec/ApplicationFirewall/socketfilterfw --add /usr/local/bin/python3
```

## Troubleshooting

### Test 1: Check Network Connectivity
```bash
# On MacBook, ping the publisher
ping <publisher-ip-address>
```

### Test 2: Check if Messages Are Being Sent
On publisher:
```bash
# Monitor outgoing LCM traffic
sudo tcpdump -i any -n udp port 7667
```

### Test 3: Check if MacBook Can Receive
On MacBook:
```bash
# Monitor incoming LCM traffic
sudo tcpdump -i any -n udp port 7667
```

### Test 4: Use lcm-spy (if available)
```bash
# On MacBook
lcm-spy
```

## Alternative: Direct UDP (Non-Multicast)

If multicast doesn't work, use direct UDP:

**Publisher configuration:**
```toml
[network]
lcm_url = "udp://<macbook-ip>:7667"
```

**MacBook subscriber:**
```python
lc = lcm.LCM("udp://0.0.0.0:7667")
```

## Network Configuration Issues

### Router Configuration
Some routers block multicast traffic between devices. Check:
1. Multicast forwarding enabled
2. IGMP snooping disabled (or properly configured)
3. Devices are on the same VLAN

### WiFi vs Ethernet
- Multicast often works better on Ethernet
- Some WiFi routers block multicast by default
- Try connecting both devices via Ethernet

## Quick Test

**On Publisher:**
```bash
python3 -c "
import lcm
from lidar.lidar_frame_t import lidar_frame_t
import time

lc = lcm.LCM('udpm://239.255.76.67:7667?ttl=255')
for i in range(10):
    frame = lidar_frame_t()
    frame.scan_id = i
    frame.num_points = 10
    frame.device_id = 'test'
    lc.publish('LIDAR_FRAME', frame.encode())
    print(f'Sent {i}')
    time.sleep(1)
"
```

**On MacBook:**
```bash
python3 -c "
import lcm
from lidar.lidar_frame_t import lidar_frame_t

def handler(ch, data):
    frame = lidar_frame_t.decode(data)
    print(f'✓ Received scan {frame.scan_id}')

lc = lcm.LCM('udpm://239.255.76.67:7667?ttl=255')
lc.subscribe('LIDAR_FRAME', handler)
print('Listening...')
while True:
    lc.handle()
"
```

If the MacBook receives messages, the configuration is correct!
