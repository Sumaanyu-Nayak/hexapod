#!/usr/bin/env python3
"""Simple test to verify LCM messages are being received."""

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
    print("LCM Test Receiver")
    print("=" * 60)
    print("Listening on channel: LIDAR_FRAME")
    print("URL: udpm://239.255.76.67:7667?ttl=255")
    print("Press Ctrl+C to stop")
    print("=" * 60)
    
    try:
        lc = lcm.LCM()
        print("LCM initialized successfully")
        lc.subscribe("LIDAR_FRAME", handler)
        print("Subscribed to channel")
        
        last_report = time.time()
        while True:
            result = lc.handle_timeout(100)  # 100ms timeout
            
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
