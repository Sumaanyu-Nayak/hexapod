#!/usr/bin/env python3
"""
Diagnostic tool to check LCM publishing status.
Run this alongside your publisher to verify messages are being sent.
"""

import sys
import time
import signal
sys.path.insert(0, '.')

import lcm
from lidar.lidar_frame_t import lidar_frame_t


received_count = 0
last_time = time.time()
running = True


def signal_handler(sig, frame):
    global running
    running = False
    print("\nShutting down...")


def handler(channel, data):
    """Handle incoming messages."""
    global received_count, last_time
    
    try:
        frame = lidar_frame_t.decode(data)
        received_count += 1
        current_time = time.time()
        
        # Print every message or every second
        if received_count % 10 == 0 or (current_time - last_time) >= 1.0:
            rate = received_count / (current_time - start_time) if current_time > start_time else 0
            print(f"[{received_count:4d}] scan_id={frame.scan_id:4d}, "
                  f"points={frame.num_points:4d}, "
                  f"device={frame.device_id}, "
                  f"rate={rate:.1f}Hz", 
                  end='\r')
            last_time = current_time
            
    except Exception as e:
        print(f"\n✗ Error decoding: {e}")


def main():
    global start_time, running
    
    signal.signal(signal.SIGINT, signal_handler)
    
    # Use LCM URL with ttl=2 (same as working example)
    lcm_url = "udpm://239.255.76.67:7667?ttl=2"
    
    print("=" * 70)
    print("LCM LIDAR_FRAME Monitor")
    print("=" * 70)
    print(f"LCM URL: {lcm_url}")
    print("Listening for messages on channel: LIDAR_FRAME")
    print("Press Ctrl+C to exit\n")
    
    lc = lcm.LCM(lcm_url)
    lc.subscribe("LIDAR_FRAME", handler)
    
    start_time = time.time()
    
    try:
        while running:
            lc.handle_timeout(100)  # 100ms timeout
    except KeyboardInterrupt:
        pass
    
    duration = time.time() - start_time
    avg_rate = received_count / duration if duration > 0 else 0
    
    print(f"\n\n" + "=" * 70)
    print(f"Received {received_count} messages in {duration:.1f} seconds")
    print(f"Average rate: {avg_rate:.2f} Hz")
    print("=" * 70)


if __name__ == "__main__":
    main()
