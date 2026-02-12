#!/usr/bin/env python3
"""
Quick test to verify LCM works on same machine first.
Run this on the publisher machine to test locally.
"""

import lcm
import sys
import time
import threading
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from lidar.lidar_frame_t import lidar_frame_t
from lidar.point2d_t import point2d_t

received_count = 0


def receiver_thread(lcm_url):
    """Receiver thread."""
    global received_count
    
    def handler(channel, data):
        global received_count
        frame = lidar_frame_t.decode(data)
        received_count += 1
        print(f"  ✓ Received scan {frame.scan_id}: {frame.num_points} points")
    
    lc = lcm.LCM(lcm_url)
    lc.subscribe("LIDAR_FRAME", handler)
    
    print("Receiver ready...\n")
    
    while received_count < 10:
        lc.handle()


def main():
    # Test with ttl=2 (same as working example)
    lcm_url = "udpm://239.255.76.67:7667?ttl=2"
    
    print("=" * 70)
    print("Local LCM Test (Publisher + Receiver on same machine)")
    print("=" * 70)
    print(f"LCM URL: {lcm_url}")
    print()
    
    # Start receiver in background
    receiver = threading.Thread(target=receiver_thread, args=(lcm_url,), daemon=True)
    receiver.start()
    
    time.sleep(1)
    
    # Send 10 test messages
    lc = lcm.LCM(lcm_url)
    
    print("Sending 10 test messages...\n")
    
    for i in range(10):
        frame = lidar_frame_t()
        frame.timestamp_us = int(time.time() * 1e6)
        frame.scan_id = i
        frame.device_id = "local_test"
        frame.num_points = 50 + i * 10
        frame.scan_rate_hz = 10.0
        frame.robot_x = 0.0
        frame.robot_y = 0.0
        frame.robot_theta = 0.0
        
        # Add some points
        for j in range(min(frame.num_points, 100)):
            frame.points[j].x = float(j)
            frame.points[j].y = float(j * 2)
            frame.points[j].intensity = 100.0
        
        lc.publish("LIDAR_FRAME", frame.encode())
        print(f"Sent scan {i}")
        time.sleep(0.2)
    
    # Wait for receiver
    time.sleep(1)
    
    print()
    print("=" * 70)
    if received_count == 10:
        print("✓ SUCCESS: All 10 messages received locally")
        print()
        print("The publisher is working! Network issue is likely:")
        print("  1. Router blocking multicast between devices")
        print("  2. MacBook firewall blocking incoming UDP")
        print("  3. Different subnet or VLAN")
        print()
        print("Try direct UDP instead:")
        print(f"  MacBook: python3 test_direct_udp.py --mode receive")
        print(f"  Publisher: python3 test_direct_udp.py --mode send --target-ip <macbook-ip>")
    else:
        print(f"✗ FAILED: Only received {received_count}/10 messages")
    print("=" * 70)


if __name__ == "__main__":
    main()
