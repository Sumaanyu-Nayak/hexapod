# Setup Instructions for MacBook Receiver

## Quick Start

### 1. Copy Files to Your MacBook

Copy these files from the publisher to your MacBook:
```bash
# On your Linux machine (publisher), create a tarball
cd /home/shatapadi/main-code/lidar-test/publisher
tar -czf lidar-receiver-macos.tar.gz \
    test_receiver_macos.py \
    lidar/__init__.py \
    lidar/lidar_frame_t.py \
    lidar/point2d_t.py

# Transfer to MacBook (replace with your MacBook's IP)
scp lidar-receiver-macos.tar.gz youruser@<macbook-ip>:~/
```

### 2. On Your MacBook - Install Dependencies

```bash
# Extract files
cd ~
tar -xzf lidar-receiver-macos.tar.gz

# Install LCM
pip3 install python-lcm

# Or if using Homebrew:
brew install lcm
pip3 install python-lcm
```

### 3. Run the Receiver

```bash
cd ~/
python3 test_receiver_macos.py
```

You should see:
```
======================================================================
LiDAR Frame Receiver for MacOS
======================================================================

LCM URL: udpm://239.255.76.67:7667?ttl=255
Channel: LIDAR_FRAME
Waiting for messages... (Press Ctrl+C to exit)

✓ [   1] Scan      0: 360 points, device=sim_rplidar, rate=10.0 Hz
✓ [   2] Scan      1: 360 points, device=sim_rplidar, rate=10.0 Hz
✓ [   3] Scan      2: 360 points, device=sim_rplidar, rate=10.0 Hz
...
```

## Troubleshooting

### Problem: "No messages received"

**Check 1: Firewall**
```bash
# Check if firewall is active
sudo /usr/libexec/ApplicationFirewall/socketfilterfw --getglobalstate

# If enabled, allow Python
sudo /usr/libexec/ApplicationFirewall/socketfilterfw --add /usr/local/bin/python3
sudo /usr/libexec/ApplicationFirewall/socketfilterfw --add /opt/homebrew/bin/python3
```

**Check 2: Network Connectivity**
```bash
# Ping the publisher (replace with publisher's IP)
ping <publisher-ip>

# Should see replies
# 64 bytes from <publisher-ip>: icmp_seq=0 ttl=64 time=1.234 ms
```

**Check 3: Multicast Traffic**
```bash
# Monitor UDP traffic on port 7667
sudo tcpdump -i any -n udp port 7667

# Should see packets like:
# 12:34:56.789012 IP <publisher-ip>.12345 > 239.255.76.67.7667: UDP, length 48056
```

**Check 4: Publisher is Running**
On the Linux/RaspberryPi machine:
```bash
cd /home/shatapadi/main-code/lidar-test
source lider-venv/bin/activate
cd publisher
python3 src/main.py --simulate
```

Should see output like:
```
INFO - LCM initialized: channel=LIDAR_FRAME, url=udpm://239.255.76.67:7667?ttl=255
INFO - Published scan 0: 360 points, 48056 bytes
```

### Problem: "ModuleNotFoundError: No module named 'lidar'"

Make sure you copied all the files correctly:
```bash
# You need this directory structure on MacBook:
~/
  test_receiver_macos.py
  lidar/
    __init__.py
    lidar_frame_t.py
    point2d_t.py
```

### Problem: Router Blocking Multicast

Some routers block multicast traffic between WiFi devices.

**Solution 1: Use Ethernet**
Connect both machines via Ethernet cable or switch.

**Solution 2: Change Router Settings**
- Enable multicast forwarding
- Disable IGMP snooping (or configure it properly)
- Check if devices are on different VLANs

**Solution 3: Use Direct UDP Instead of Multicast**

On Publisher (`config/config.toml`):
```toml
[network]
# Direct UDP to MacBook (replace with MacBook's IP)
lcm_url = "udp://<macbook-ip>:7667"
```

On MacBook (`test_receiver_macos.py`):
```python
# Line 51: Change to
lcm_url = "udp://0.0.0.0:7667"
```

## Advanced Testing

### Use LCM Tools

If you installed LCM via Homebrew, you can use `lcm-spy`:

```bash
# View all LCM messages graphically
lcm-spy

# Or monitor from command line
lcm-logger
```

### Test Publisher Locally First

On the Linux/RaspberryPi machine, run receiver and publisher simultaneously:

**Terminal 1:**
```bash
cd /home/shatapadi/main-code/lidar-test
source lider-venv/bin/activate
cd publisher
python3 monitor_lcm.py
```

**Terminal 2:**
```bash
cd /home/shatapadi/main-code/lidar-test
source lider-venv/bin/activate
cd publisher
python3 src/main.py --simulate
```

If Terminal 1 shows messages, the publisher is working.

### Check Network Interface

Make sure multicast is going out the right interface:

```bash
# On Linux/RaspberryPi
ip route get 239.255.76.67

# Should show your network interface (e.g., eth0, wlan0)
```

```bash
# On MacBook
route get 239.255.76.67

# Should show your network interface (e.g., en0, en1)
```

## Performance Tips

- **Use Ethernet**: Better reliability and less packet loss
- **Same Subnet**: Easier for multicast routing
- **Check WiFi Band**: 5GHz typically better for data streaming
- **Disable Power Saving**: Prevents WiFi from sleeping

## Contact / Support

If still having issues:
1. Check both machines are on same subnet (e.g., 192.168.1.x)
2. Temporarily disable firewalls to test
3. Try direct UDP instead of multicast
4. Check router/switch multicast support
