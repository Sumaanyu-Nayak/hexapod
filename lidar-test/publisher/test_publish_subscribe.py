#!/usr/bin/env python3
"""
Comprehensive test to verify LCM publishing is working correctly.
"""

import sys
import time
import threading
sys.path.insert(0, 'src')
sys.path.insert(0, '.')

import lcm
from lidar.lidar_frame_t import lidar_frame_t
from lidar.point2d_t import point2d_t


class Publisher:
    def __init__(self):
        self.lc = lcm.LCM()
        
    def publish_test_frame(self, scan_id, num_points):
        """Publish a test frame."""
        frame = lidar_frame_t()
        frame.timestamp_us = int(time.time() * 1000000)
        frame.scan_id = scan_id
        frame.device_id = "test_device"
        frame.scan_rate_hz = 10.0
        frame.num_points = num_points
        frame.robot_x = 0.0
        frame.robot_y = 0.0
        frame.robot_theta = 0.0
        
        # Fill in points
        for i in range(num_points):
            frame.points[i].x = float(i * 0.1)
            frame.points[i].y = float(i * 0.2)
            frame.points[i].intensity = float(100 + i)
        
        encoded = frame.encode()
        self.lc.publish("LIDAR_FRAME", encoded)
        return len(encoded)


class Subscriber:
    def __init__(self):
        self.lc = lcm.LCM()
        self.received_count = 0
        self.last_scan_id = -1
        self.running = True
        
    def handler(self, channel, data):
        """Handle incoming message."""
        try:
            frame = lidar_frame_t.decode(data)
            self.received_count += 1
            self.last_scan_id = frame.scan_id
            print(f"✓ Received scan {frame.scan_id}: {frame.num_points} points, {len(data)} bytes")
        except Exception as e:
            print(f"✗ Error: {e}")
    
    def start(self):
        """Start listening."""
        self.lc.subscribe("LIDAR_FRAME", self.handler)
        
    def run(self):
        """Run the subscriber."""
        while self.running:
            self.lc.handle_timeout(100)  # 100ms timeout


def main():
    print("=" * 70)
    print("LCM Publisher/Subscriber Test")
    print("=" * 70)
    
    # Start subscriber in background thread
    subscriber = Subscriber()
    subscriber.start()
    
    sub_thread = threading.Thread(target=subscriber.run, daemon=True)
    sub_thread.start()
    
    time.sleep(0.5)  # Let subscriber start
    
    # Create publisher
    publisher = Publisher()
    
    print("\nPublishing test messages...")
    
    # Test 1: Publish frames with varying point counts
    test_cases = [0, 1, 10, 100, 360, 1000, 3999, 4000]
    
    for i, num_points in enumerate(test_cases):
        msg_size = publisher.publish_test_frame(i, num_points)
        print(f"  Published scan {i}: {num_points} points → {msg_size} bytes")
        time.sleep(0.2)
    
    time.sleep(1)  # Wait for all messages to be received
    
    print("\n" + "=" * 70)
    print("Results:")
    print("=" * 70)
    print(f"Published: {len(test_cases)} frames")
    print(f"Received: {subscriber.received_count} frames")
    
    if subscriber.received_count == len(test_cases):
        print("✓ SUCCESS: All messages received!")
        return 0
    else:
        print(f"✗ FAIL: Missing {len(test_cases) - subscriber.received_count} messages")
        return 1


if __name__ == "__main__":
    sys.exit(main())
