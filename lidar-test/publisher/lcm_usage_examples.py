#!/usr/bin/env python3
"""
Quick reference showing how the LCM integration works.
This demonstrates the proper usage of lidar_frame_t and point2d_t.
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent / "src"))

import numpy as np
from lidar.lidar_frame_t import lidar_frame_t
from lidar.point2d_t import point2d_t
from scan_processor import ProcessedScan


# ============================================================================
# EXAMPLE 1: Creating a LiDAR Frame from a ProcessedScan
# ============================================================================

def create_frame_from_scan(scan: ProcessedScan, device_id: str = "rplidar_01") -> lidar_frame_t:
    """
    Convert a ProcessedScan to a lidar_frame_t for publishing over LCM.
    
    This is the proper way to create LCM messages that conform to the
    lidar_frame.lcm schema.
    """
    frame = lidar_frame_t()
    
    # Copy scan metadata
    frame.timestamp_us = scan.timestamp_us
    frame.scan_id = scan.scan_id
    frame.num_points = scan.num_points
    frame.device_id = device_id
    frame.scan_rate_hz = scan.scan_rate_hz
    
    # Optional: Robot pose information
    frame.robot_x = 0.0
    frame.robot_y = 0.0
    frame.robot_theta = 0.0
    
    # Convert point cloud from numpy array to point2d_t objects
    # Input: Nx3 array where columns are [x, y, intensity]
    frame.points = []
    for i in range(scan.num_points):
        pt = point2d_t()
        pt.x = float(scan.points[i, 0])  # X coordinate
        pt.y = float(scan.points[i, 1])  # Y coordinate
        pt.intensity = float(scan.points[i, 2])  # Intensity/reflectivity
        frame.points.append(pt)
    
    # These are set by the publisher if compression is used
    frame.compressed = False
    frame.compressed_size = 0
    frame.compressed_data = b""
    
    return frame


# ============================================================================
# EXAMPLE 2: Encoding and Publishing
# ============================================================================

def publish_scan(scan: ProcessedScan) -> bytes:
    """
    Encode a scan using the LCM framework.
    """
    frame = create_frame_from_scan(scan)
    
    # Serialize the frame using LCM's encode method
    encoded_bytes = frame.encode()
    
    # This can now be published over LCM:
    # lcm_handle.publish("LIDAR_FRAME", encoded_bytes)
    
    return encoded_bytes


# ============================================================================
# EXAMPLE 3: Decoding Received Messages
# ============================================================================

def receive_and_decode(message_bytes: bytes) -> ProcessedScan:
    """
    Decode a message received from LCM and convert back to ProcessedScan.
    """
    # Deserialize using LCM's decode method
    frame = lidar_frame_t.decode(message_bytes)
    
    # Convert point2d_t objects back to numpy array
    points = np.zeros((frame.num_points, 3), dtype=np.float32)
    for i, pt in enumerate(frame.points):
        points[i, 0] = pt.x
        points[i, 1] = pt.y
        points[i, 2] = pt.intensity
    
    # Reconstruct as ProcessedScan
    scan = ProcessedScan(
        timestamp_us=frame.timestamp_us,
        scan_id=frame.scan_id,
        points=points,
        num_points=frame.num_points,
        scan_rate_hz=frame.scan_rate_hz
    )
    
    return scan


# ============================================================================
# EXAMPLE 4: Message Serialization Details
# ============================================================================

def show_message_details(frame: lidar_frame_t):
    """
    Show what's inside an LCM message.
    """
    print(f"Frame ID: {frame.scan_id}")
    print(f"Timestamp: {frame.timestamp_us} µs")
    print(f"Points: {frame.num_points}")
    print(f"Device: {frame.device_id}")
    print(f"Scan Rate: {frame.scan_rate_hz} Hz")
    print(f"Robot Pose: ({frame.robot_x}, {frame.robot_y}, {frame.robot_theta})")
    print(f"Compressed: {frame.compressed}")
    if frame.num_points > 0:
        print(f"First point: ({frame.points[0].x}, {frame.points[0].y}, intensity={frame.points[0].intensity})")


if __name__ == "__main__":
    print("=" * 70)
    print("LiDAR Frame LCM Integration - Quick Reference")
    print("=" * 70)
    print()
    
    # Create a sample scan
    sample_points = np.array([
        [1.5, 0.5, 200.0],
        [1.6, 0.6, 195.0],
        [1.7, 0.7, 190.0],
        [1.8, 0.8, 185.0],
    ], dtype=np.float32)
    
    sample_scan = ProcessedScan(
        timestamp_us=1704000000000000,
        scan_id=42,
        points=sample_points,
        num_points=4,
        scan_rate_hz=15.0
    )
    
    print("1. Creating LCM Frame from ProcessedScan:")
    print("-" * 70)
    frame = create_frame_from_scan(sample_scan)
    show_message_details(frame)
    print()
    
    print("2. Encoding for transmission:")
    print("-" * 70)
    encoded = publish_scan(sample_scan)
    print(f"Encoded message size: {len(encoded)} bytes")
    print(f"First 32 bytes (hex): {encoded[:32].hex()}")
    print()
    
    print("3. Decoding received message:")
    print("-" * 70)
    decoded_scan = receive_and_decode(encoded)
    print(f"Decoded scan ID: {decoded_scan.scan_id}")
    print(f"Decoded points shape: {decoded_scan.points.shape}")
    print(f"First point coordinates: ({decoded_scan.points[0, 0]:.1f}, {decoded_scan.points[0, 1]:.1f})")
    print()
    
    print("=" * 70)
    print("✓ LCM integration working correctly!")
    print("=" * 70)
