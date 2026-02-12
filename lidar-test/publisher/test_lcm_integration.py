#!/usr/bin/env python3
"""
Test script to verify that lidar_frame_t is properly integrated with lcm_publisher.
Tests the FIXED-SIZE ARRAY implementation (4000 points max).
"""

import sys
import numpy as np
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from lidar.lidar_frame_t import lidar_frame_t
from lidar.point2d_t import point2d_t
from scan_processor import ProcessedScan
from lcm_publisher import decode_frame


def test_lcm_frame_creation():
    """Test creating and encoding a lidar_frame_t directly."""
    print("Test 1: Creating lidar_frame_t with fixed-size array...")
    
    frame = lidar_frame_t()
    frame.timestamp_us = 1234567890
    frame.scan_id = 1
    frame.num_points = 3
    frame.device_id = "test_device"
    frame.scan_rate_hz = 10.0
    frame.robot_x = 0.0
    frame.robot_y = 0.0
    frame.robot_theta = 0.0
    
    # Set points in the pre-allocated array
    for i in range(3):
        frame.points[i].x = float(i)
        frame.points[i].y = float(i * 2)
        frame.points[i].intensity = float(i * 100)
    
    # Encode and decode
    encoded = frame.encode()
    print(f"  Encoded size: {len(encoded)} bytes (includes full 4000-point array)")
    
    decoded = lidar_frame_t.decode(encoded)
    print(f"  Decoded frame ID: {decoded.scan_id}, num_points: {decoded.num_points}")
    print(f"  First point: x={decoded.points[0].x}, y={decoded.points[0].y}, intensity={decoded.points[0].intensity}")
    print("  ✓ Test 1 passed\n")


def test_processed_scan_to_lcm():
    """Test converting ProcessedScan to LCM frame."""
    print("Test 2: Converting ProcessedScan to LCM (fixed-size array)...")
    
    # Create a mock ProcessedScan
    points = np.array([
        [1.0, 2.0, 100.0],
        [2.0, 3.0, 150.0],
        [3.0, 4.0, 200.0],
    ], dtype=np.float32)
    
    scan = ProcessedScan(
        timestamp_us=9876543210,
        scan_id=42,
        points=points,
        num_points=3,
        scan_rate_hz=15.0
    )
    
    # Convert to lidar_frame_t
    frame = lidar_frame_t()
    frame.timestamp_us = scan.timestamp_us
    frame.scan_id = scan.scan_id
    frame.device_id = "rplidar_01"
    frame.scan_rate_hz = scan.scan_rate_hz
    frame.num_points = min(scan.num_points, 4000)  # Limit to max
    frame.robot_x = 0.0
    frame.robot_y = 0.0
    frame.robot_theta = 0.0
    
    # Fill the pre-allocated array
    for i in range(frame.num_points):
        frame.points[i].x = float(scan.points[i, 0])
        frame.points[i].y = float(scan.points[i, 1])
        frame.points[i].intensity = float(scan.points[i, 2])
    
    # Encode
    encoded = frame.encode()
    print(f"  Encoded size: {len(encoded)} bytes")
    print(f"  Array is fixed at 4000 points, using {frame.num_points} points")
    print("  ✓ Test 2 passed\n")


def test_decode_frame_function():
    """Test the decode_frame function."""
    print("Test 3: Testing decode_frame function...")
    
    # Create a frame
    frame = lidar_frame_t()
    frame.timestamp_us = 5555555
    frame.scan_id = 99
    frame.num_points = 2
    frame.device_id = "test"
    frame.scan_rate_hz = 20.0
    frame.robot_x = 1.5
    frame.robot_y = 2.5
    frame.robot_theta = 0.785
    
    # Add points to fixed-size array
    for i in range(2):
        frame.points[i].x = float(i * 1.5)
        frame.points[i].y = float(i * 2.5)
        frame.points[i].intensity = float(i * 50 + 100)
    
    # Encode and decode
    encoded = frame.encode()
    decoded_scan = decode_frame(encoded)
    
    assert decoded_scan is not None, "Decode failed"
    assert decoded_scan.scan_id == 99, f"Expected scan_id=99, got {decoded_scan.scan_id}"
    assert decoded_scan.num_points == 2, f"Expected num_points=2, got {decoded_scan.num_points}"
    assert decoded_scan.points.shape == (2, 3), f"Expected shape (2, 3), got {decoded_scan.points.shape}"
    
    print(f"  Decoded scan ID: {decoded_scan.scan_id}")
    print(f"  Decoded points shape: {decoded_scan.points.shape}")
    print(f"  First point: {decoded_scan.points[0]}")
    print("  ✓ Test 3 passed\n")


def test_large_scan():
    """Test with a scan approaching the 4000 point limit."""
    print("Test 4: Testing with 3800 points (near max)...")
    
    # Create a large scan
    num_points = 3800
    points = np.random.rand(num_points, 3).astype(np.float32)
    points[:, 2] *= 255  # Intensity 0-255
    
    scan = ProcessedScan(
        timestamp_us=7777777,
        scan_id=555,
        points=points,
        num_points=num_points,
        scan_rate_hz=12.0
    )
    
    # Encode
    frame = lidar_frame_t()
    frame.timestamp_us = scan.timestamp_us
    frame.scan_id = scan.scan_id
    frame.device_id = "rplidar_test"
    frame.scan_rate_hz = scan.scan_rate_hz
    frame.num_points = min(scan.num_points, 4000)
    frame.robot_x = 0.0
    frame.robot_y = 0.0
    frame.robot_theta = 0.0
    
    for i in range(frame.num_points):
        frame.points[i].x = float(scan.points[i, 0])
        frame.points[i].y = float(scan.points[i, 1])
        frame.points[i].intensity = float(scan.points[i, 2])
    
    encoded = frame.encode()
    decoded_scan = decode_frame(encoded)
    
    assert decoded_scan.num_points == num_points
    print(f"  Encoded {num_points} points successfully")
    print(f"  Message size: {len(encoded)} bytes")
    print("  ✓ Test 4 passed\n")


if __name__ == "__main__":
    print("=" * 60)
    print("Testing LiDAR Frame LCM Integration")
    print("Fixed-Size Array Implementation (4000 points max)")
    print("=" * 60 + "\n")
    
    try:
        test_lcm_frame_creation()
        test_processed_scan_to_lcm()
        test_decode_frame_function()
        test_large_scan()
        
        print("=" * 60)
        print("All tests passed! ✓")
        print("The lidar_frame.lcm is properly integrated.")
        print("Using fixed-size arrays (4000 points max)")
        print("=" * 60)
    except Exception as e:
        print(f"\n✗ Test failed with error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
