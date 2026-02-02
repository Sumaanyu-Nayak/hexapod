#!/usr/bin/env python3
"""Test LCM with TCP provider instead of UDP multicast."""

import lcm
import time
import struct

message_count = 0

def handler(channel, data):
    global message_count
    message_count += 1
    
    # Try to decode header
    try:
        header_size = struct.calcsize('<qiifBB')
        timestamp_us, scan_id, num_points, scan_rate, compressed, device_id_len = struct.unpack(
            '<qiifBB',
            data[:header_size]
        )
        print(f"Message #{message_count}: {num_points} points, scan_rate={scan_rate:.1f}Hz, compressed={compressed}")
    except Exception as e:
        print(f"Message #{message_count}: {len(data)} bytes (decode error: {e})")

def main():
    print("LCM TCP Test Receiver")
    print("=" * 60)
    print("This will try to receive using TCP relay")
    print("You need to start lcm-tun or lcm-relay on the Raspberry Pi")
    print("Press Ctrl+C to stop")
    print("=" * 60)
    
    # Try with file:// provider which works locally
    try:
        print("Trying file:// provider for local testing...")
        lc = lcm.LCM("file:///tmp/lcm_test?mode=r")
        print("LCM file provider initialized")
        lc.subscribe("LIDAR_FRAME", handler)
        print("Subscribed to channel")
        
        last_report = time.time()
        while True:
            result = lc.handle()
            
            # Report status every 5 seconds
            now = time.time()
            if now - last_report >= 5.0:
                print(f"Still listening... ({message_count} messages received so far)")
                last_report = now
                
    except KeyboardInterrupt:
        print(f"\n\nReceived {message_count} messages total")
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
