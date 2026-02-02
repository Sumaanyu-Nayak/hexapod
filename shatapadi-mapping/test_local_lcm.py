#!/usr/bin/env python3
"""
Local loopback test: Publish and receive on the same Mac.
This isolates whether the issue is network or code.
"""

import lcm
import sys
import os
import time
import threading

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lidar.lidar_frame_t import lidar_frame_t
from lidar.point2d_t import point2d_t

received_count = 0
stop_flag = False

def handler(channel, data):
    global received_count
    received_count += 1
    
    try:
        msg = lidar_frame_t.decode(data)
        print(f"✓ Received message #{received_count}:")
        print(f"  Device: {msg.device_id}")
        print(f"  Scan ID: {msg.scan_id}")
        print(f"  Points: {msg.num_points}")
        print(f"  Scan rate: {msg.scan_rate_hz:.1f} Hz")
        if msg.num_points > 0:
            print(f"  First point: x={msg.points[0].x:.3f}, y={msg.points[0].y:.3f}, i={msg.points[0].intensity:.1f}")
        print()
    except Exception as e:
        print(f"✗ Decode error: {e}")
        import traceback
        traceback.print_exc()

def receiver_thread():
    """Receiver runs in background thread."""
    global stop_flag
    lc = lcm.LCM()
    lc.subscribe("LIDAR_FRAME", handler)
    print("Receiver: Subscribed to LIDAR_FRAME\n")
    
    while not stop_flag:
        lc.handle_timeout(100)  # 100ms timeout

def main():
    global stop_flag
    
    print("=" * 70)
    print("LOCAL LOOPBACK TEST - Publish and receive on same machine")
    print("=" * 70)
    print()
    
    # Start receiver thread
    print("Starting receiver thread...")
    recv_thread = threading.Thread(target=receiver_thread, daemon=True)
    recv_thread.start()
    time.sleep(0.5)  # Let receiver start
    
    # Create publisher
    print("Creating publisher...")
    lc_pub = lcm.LCM()
    
    # Publish 5 test messages
    print("\nPublishing 5 test messages...\n")
    for i in range(5):
        # Create test message
        frame = lidar_frame_t()
        frame.timestamp_us = int(time.time() * 1e6)
        frame.scan_id = i
        frame.device_id = "test_publisher"
        frame.scan_rate_hz = 10.0
        frame.num_points = 10
        
        # Fill first 10 points with test data
        for j in range(10):
            frame.points[j].x = float(j)
            frame.points[j].y = float(j * 0.5)
            frame.points[j].intensity = float(100 + j)
        
        # Robot pose
        frame.robot_x = 0.0
        frame.robot_y = 0.0
        frame.robot_theta = 0.0
        
        # Encode and publish
        data = frame.encode()
        lc_pub.publish("LIDAR_FRAME", data)
        print(f"Published message {i+1}: {len(data)} bytes")
        
        time.sleep(0.2)  # 200ms between messages
    
    # Wait for messages to be received
    print("\nWaiting for messages to be received...")
    time.sleep(1.0)
    
    # Stop receiver
    stop_flag = True
    recv_thread.join(timeout=1.0)
    
    # Results
    print("\n" + "=" * 70)
    print(f"RESULTS: Published 5 messages, Received {received_count} messages")
    if received_count == 5:
        print("✓ SUCCESS - Local LCM communication works!")
    else:
        print(f"✗ FAILURE - Expected 5 messages, got {received_count}")
    print("=" * 70)

if __name__ == "__main__":
    main()
