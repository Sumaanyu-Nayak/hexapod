#!/usr/bin/env python3
"""
Simple LCM listener - runs for 30 seconds and reports all messages received.
"""

import lcm
import sys
import os
import time
import signal

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lidar.lidar_frame_t import lidar_frame_t

message_count = 0
start_time = time.time()
last_message_time = 0

def handler(channel, data):
    global message_count, last_message_time
    message_count += 1
    last_message_time = time.time()
    
    try:
        msg = lidar_frame_t.decode(data)
        elapsed = time.time() - start_time
        print(f"[{elapsed:6.2f}s] Message #{message_count}: device={msg.device_id}, "
              f"scan_id={msg.scan_id}, points={msg.num_points}, rate={msg.scan_rate_hz:.1f}Hz")
    except Exception as e:
        print(f"[{time.time()-start_time:6.2f}s] Message #{message_count}: DECODE ERROR - {e}")

def main():
    print("=" * 70)
    print("LISTENING FOR LIDAR MESSAGES (30 second test)")
    print("=" * 70)
    print(f"Channel: LIDAR_FRAME")
    print(f"Started at: {time.strftime('%H:%M:%S')}")
    print("=" * 70)
    print()
    
    # Initialize LCM with explicit multicast
    lc = lcm.LCM("udpm://239.255.76.67:7667?ttl=255")
    lc.subscribe("LIDAR_FRAME", handler)
    
    # Listen for 30 seconds
    timeout_time = time.time() + 30.0
    
    try:
        while time.time() < timeout_time:
            # Use handle_timeout so we can exit cleanly
            lc.handle_timeout(500)  # 500ms timeout
            
            # Print status every 5 seconds
            elapsed = time.time() - start_time
            if int(elapsed) % 5 == 0 and int(elapsed) > 0:
                if message_count == 0:
                    print(f"[{elapsed:6.2f}s] Still waiting... (0 messages received)")
                time.sleep(1)  # Prevent multiple prints in same second
    
    except KeyboardInterrupt:
        print("\n\nInterrupted by user")
    
    # Final report
    elapsed = time.time() - start_time
    print()
    print("=" * 70)
    print("RESULTS:")
    print(f"  Duration: {elapsed:.1f} seconds")
    print(f"  Messages received: {message_count}")
    if message_count > 0:
        print(f"  Average rate: {message_count/elapsed:.2f} Hz")
        print(f"  Last message: {time.time() - last_message_time:.1f}s ago")
        print("\n  ✓ SUCCESS - Receiving messages from Raspberry Pi!")
    else:
        print("\n  ✗ NO MESSAGES RECEIVED")
        print("  Possible issues:")
        print("    1. Raspberry Pi publisher not running")
        print("    2. Network/router blocking multicast")
        print("    3. Different LCM channel name")
        print("    4. Firewall blocking UDP port 7667")
    print("=" * 70)

if __name__ == "__main__":
    main()
