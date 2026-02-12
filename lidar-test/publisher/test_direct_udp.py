#!/usr/bin/env python3
"""
Test LCM with DIRECT UDP instead of multicast.
Use this when multicast doesn't work across networks.

Run on MacBook:
    python3 test_direct_udp.py --mode receive

Run on Publisher:
    python3 test_direct_udp.py --mode send --target-ip <macbook-ip>
"""

import lcm
import sys
import time
import argparse
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent))

from lidar.lidar_frame_t import lidar_frame_t
from lidar.point2d_t import point2d_t

message_count = 0
start_time = None


def handler(channel, data):
    """Handle incoming messages."""
    global message_count, start_time
    
    try:
        frame = lidar_frame_t.decode(data)
        
        if start_time is None:
            start_time = time.time()
        
        message_count += 1
        
        print(f"✓ [{message_count:4d}] Scan {frame.scan_id:6d}: "
              f"{frame.num_points:4d} points, device={frame.device_id}")
        
        if message_count % 10 == 0:
            elapsed = time.time() - start_time
            rate = message_count / elapsed
            print(f"    Rate: {rate:.1f} Hz (avg)")
                  
    except Exception as e:
        print(f"✗ Error: {e}")


def receive_mode():
    """Receive messages (run on MacBook)."""
    print("=" * 70)
    print("RECEIVER MODE - Direct UDP")
    print("=" * 70)
    
    # Listen on all interfaces, port 7667
    lcm_url = "udp://0.0.0.0:7667"
    
    print(f"LCM URL: {lcm_url}")
    print(f"Listening on port 7667...")
    print(f"Waiting for messages (Press Ctrl+C to exit)\n")
    
    try:
        lc = lcm.LCM(lcm_url)
        lc.subscribe("LIDAR_FRAME", handler)
        
        while True:
            lc.handle()
            
    except KeyboardInterrupt:
        print(f"\n\nTotal messages: {message_count}")


def send_mode(target_ip: str):
    """Send test messages (run on publisher)."""
    print("=" * 70)
    print("SENDER MODE - Direct UDP")
    print("=" * 70)
    
    # Send directly to target IP
    lcm_url = f"udp://{target_ip}:7667"
    
    print(f"LCM URL: {lcm_url}")
    print(f"Sending to {target_ip}:7667")
    print(f"Sending 100 test messages...\n")
    
    try:
        lc = lcm.LCM(lcm_url)
        
        for i in range(100):
            # Create test frame
            frame = lidar_frame_t()
            frame.timestamp_us = int(time.time() * 1e6)
            frame.scan_id = i
            frame.device_id = "test_sender"
            frame.num_points = 10 + (i % 100)
            frame.scan_rate_hz = 10.0
            
            # Add some test points
            for j in range(min(frame.num_points, 10)):
                frame.points[j].x = float(j)
                frame.points[j].y = float(j * 2)
                frame.points[j].intensity = 100.0
            
            # Publish
            lc.publish("LIDAR_FRAME", frame.encode())
            print(f"Sent scan {i:3d} ({frame.num_points} points)")
            
            time.sleep(0.1)  # 10 Hz
        
        print(f"\n✓ Sent 100 messages to {target_ip}")
        
    except Exception as e:
        print(f"\n✗ Error: {e}")
        return 1
    
    return 0


def main():
    parser = argparse.ArgumentParser(description='Test direct UDP LCM communication')
    parser.add_argument('--mode', choices=['send', 'receive'], required=True,
                       help='send (publisher) or receive (MacBook)')
    parser.add_argument('--target-ip', 
                       help='Target IP address (required for send mode)')
    
    args = parser.parse_args()
    
    if args.mode == 'receive':
        receive_mode()
    else:
        if not args.target_ip:
            print("Error: --target-ip required for send mode")
            print("Example: python3 test_direct_udp.py --mode send --target-ip 192.168.1.100")
            return 1
        send_mode(args.target_ip)
    
    return 0


if __name__ == "__main__":
    sys.exit(main())
