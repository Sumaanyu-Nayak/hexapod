#!/usr/bin/env python3
"""
Test receiver for MacOS.
Run this on your MacBook to receive LiDAR messages from the publisher.

Requirements:
    pip3 install python-lcm

Usage:
    python3 test_receiver_macos.py
"""

import lcm
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent))

from lidar.lidar_frame_t import lidar_frame_t

# Message counter
message_count = 0
start_time = None


def handler(channel, data):
    """Handle incoming LCM messages."""
    global message_count, start_time
    
    try:
        # Decode the message
        frame = lidar_frame_t.decode(data)
        
        # Track timing
        if start_time is None:
            import time
            start_time = time.time()
        
        message_count += 1
        
        # Print every message
        print(f"✓ [{message_count:4d}] Scan {frame.scan_id:6d}: "
              f"{frame.num_points:4d} points, "
              f"device={frame.device_id}, "
              f"rate={frame.scan_rate_hz:.1f} Hz")
        
        # Print summary every 50 messages
        if message_count % 50 == 0:
            import time
            elapsed = time.time() - start_time
            rate = message_count / elapsed
            print(f"\n--- Summary: {message_count} messages in {elapsed:.1f}s "
                  f"(avg {rate:.1f} Hz) ---\n")
                  
    except Exception as e:
        print(f"✗ Error decoding message: {e}")


def main():
    print("=" * 70)
    print("LiDAR Frame Receiver for MacOS")
    print("=" * 70)
    print()
    
    # Use TTL=255 for cross-network communication
    lcm_url = "udpm://239.255.76.67:7667?ttl=255"
    
    print(f"LCM URL: {lcm_url}")
    print(f"Channel: LIDAR_FRAME")
    print(f"Waiting for messages... (Press Ctrl+C to exit)")
    print()
    
    try:
        # Initialize LCM with high TTL
        lc = lcm.LCM(lcm_url)
        
        # Subscribe to the channel
        lc.subscribe("LIDAR_FRAME", handler)
        
        # Handle messages
        while True:
            lc.handle()
            
    except KeyboardInterrupt:
        print("\n\nStopped by user")
        print(f"Total messages received: {message_count}")
    except Exception as e:
        print(f"\n✗ Error: {e}")
        print("\nTroubleshooting:")
        print("1. Check firewall: sudo /usr/libexec/ApplicationFirewall/socketfilterfw --getglobalstate")
        print("2. Check network connectivity: ping <publisher-ip>")
        print("3. Check multicast: sudo tcpdump -i any -n udp port 7667")
        return 1
    
    return 0


if __name__ == "__main__":
    sys.exit(main())
