#!/usr/bin/env python3
"""Test LCM receiver using proper LCM message types."""

import lcm
import time
import sys
import os

# Add parent directory to path to import generated LCM types
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lidar import lidar_frame_t

message_count = 0

def handler(channel, data):
    global message_count
    message_count += 1
    
    # Decode using LCM message type
    try:
        msg = lidar_frame_t.decode(data)
        print(f"Message #{message_count}:")
        print(f"  Device: {msg.device_id}")
        print(f"  Scan ID: {msg.scan_id}")
        print(f"  Points: {msg.num_points}")
        print(f"  Scan rate: {msg.scan_rate_hz:.1f} Hz")
        print(f"  Compressed: {msg.compressed}")
        if not msg.compressed:
            print(f"  First 3 points: {[(p.x, p.y, p.intensity) for p in msg.points[:3]]}")
        print()
    except Exception as e:
        print(f"Message #{message_count}: Decode error: {e}")
        import traceback
        traceback.print_exc()

def main():
    print("LCM Test Receiver (using lidar_frame_t)")
    print("=" * 60)
    print("Listening on channel: LIDAR_FRAME")
    print("Press Ctrl+C to stop")
    print("=" * 60)
    
    lc = lcm.LCM("udpm://239.255.76.67:7667?ttl=255")
    print("LCM initialized successfully")
    subscription = lc.subscribe("LIDAR_FRAME", handler)
    print("Subscribed to channel")
    print("Waiting for messages...")
    
    try:
        while True:
            lc.handle()
    except KeyboardInterrupt:
        print(f"\n\nReceived {message_count} messages total")
        pass

if __name__ == "__main__":
    main()
