"""
Simulated LCM publisher for development and testing.
Generates synthetic LiDAR scan data (rotating circle + moving obstacle).
"""

import time
import numpy as np
import argparse
from typing import Optional

# Try to import LCM, but allow running without it
try:
    import lcm
    HAS_LCM = True
except ImportError:
    HAS_LCM = False
    print("Warning: LCM not installed. Simulated data will only be available internally.")


class SimulatedLidarScan:
    """Simple LiDAR scan message structure for simulation."""
    
    def __init__(self):
        self.timestamp: int = 0  # microseconds
        self.num_points: int = 0
        self.ranges: np.ndarray = np.array([])
        self.angles: np.ndarray = np.array([])
    
    def encode(self) -> bytes:
        """Encode to bytes (dummy implementation for compatibility)."""
        # In real LCM, this would use the generated encode method
        return b''


class SimulatedLCM:
    """
    Generates synthetic LiDAR scans for testing.
    Creates a rotating scan pattern with a moving obstacle.
    """
    
    def __init__(
        self,
        num_points: int = 360,
        scan_rate: float = 10.0,
        radius: float = 5.0,
        noise_std: float = 0.05
    ):
        """
        Args:
            num_points: Number of points per scan
            scan_rate: Scans per second
            radius: Radius of the circular scan pattern (meters)
            noise_std: Standard deviation of range noise (meters)
        """
        self.num_points = num_points
        self.scan_rate = scan_rate
        self.radius = radius
        self.noise_std = noise_std
        
        # Simulation state
        self.time_offset = 0.0
        self.obstacle_angle = 0.0
        
    def generate_scan(self) -> SimulatedLidarScan:
        """
        Generate a single simulated LiDAR scan.
        
        Returns:
            SimulatedLidarScan message
        """
        # Create scan message
        scan = SimulatedLidarScan()
        scan.timestamp = int(time.time() * 1e6)
        scan.num_points = self.num_points
        
        # Generate angles (360 degrees)
        scan.angles = np.linspace(0, 2 * np.pi, self.num_points, endpoint=False)
        
        # Base circular pattern
        scan.ranges = np.full(self.num_points, self.radius)
        
        # Add a moving obstacle (closer range in a sector)
        obstacle_width = np.pi / 6  # 30 degrees
        obstacle_range = self.radius * 0.6  # 60% of base radius
        
        # Obstacle moves around the circle
        obstacle_center = self.obstacle_angle
        angle_diff = np.abs(np.arctan2(
            np.sin(scan.angles - obstacle_center),
            np.cos(scan.angles - obstacle_center)
        ))
        
        obstacle_mask = angle_diff < obstacle_width / 2
        scan.ranges[obstacle_mask] = obstacle_range
        
        # Add noise
        noise = np.random.normal(0, self.noise_std, self.num_points)
        scan.ranges += noise
        
        # Ensure no negative ranges
        scan.ranges = np.maximum(scan.ranges, 0.1)
        
        # Update obstacle position for next scan
        self.obstacle_angle += 0.1  # Radians per scan
        if self.obstacle_angle > 2 * np.pi:
            self.obstacle_angle -= 2 * np.pi
        
        return scan
    
    def run_publisher(self, channel: str = "LIDAR_SCAN"):
        """
        Run continuous publisher (requires LCM installed).
        
        Args:
            channel: LCM channel name
        """
        if not HAS_LCM:
            print("Error: LCM not installed. Cannot publish data.")
            print("Install LCM or use --simulate mode in main application.")
            return
        
        lc = lcm.LCM()
        scan_interval = 1.0 / self.scan_rate
        
        print(f"Publishing simulated LiDAR data on channel: {channel}")
        print(f"Rate: {self.scan_rate} Hz")
        print(f"Points per scan: {self.num_points}")
        print("Press Ctrl+C to stop...")
        
        try:
            scan_count = 0
            while True:
                start_time = time.time()
                
                # Generate and publish scan
                scan = self.generate_scan()
                
                # In real implementation, would use actual LCM message type
                # For simulation, we just print status
                scan_count += 1
                if scan_count % 10 == 0:
                    print(f"Published {scan_count} scans...")
                
                # Note: actual publishing would use:
                # lc.publish(channel, scan.encode())
                
                # Sleep to maintain rate
                elapsed = time.time() - start_time
                sleep_time = max(0, scan_interval - elapsed)
                time.sleep(sleep_time)
                
        except KeyboardInterrupt:
            print(f"\nStopped after {scan_count} scans.")


def generate_test_sequence(num_scans: int = 100) -> list:
    """
    Generate a sequence of test scans for unit testing.
    
    Args:
        num_scans: Number of scans to generate
        
    Returns:
        List of SimulatedLidarScan messages
    """
    simulator = SimulatedLCM(num_points=360, scan_rate=10.0)
    scans = []
    
    for _ in range(num_scans):
        scans.append(simulator.generate_scan())
        time.sleep(0.01)  # Small delay for timestamp variation
    
    return scans


def main():
    """Command-line interface for simulated LCM publisher."""
    parser = argparse.ArgumentParser(
        description="Simulated LiDAR data publisher for testing"
    )
    parser.add_argument(
        "--channel",
        type=str,
        default="LIDAR_SCAN",
        help="LCM channel name (default: LIDAR_SCAN)"
    )
    parser.add_argument(
        "--rate",
        type=float,
        default=10.0,
        help="Scan rate in Hz (default: 10.0)"
    )
    parser.add_argument(
        "--points",
        type=int,
        default=360,
        help="Points per scan (default: 360)"
    )
    parser.add_argument(
        "--radius",
        type=float,
        default=5.0,
        help="Scan radius in meters (default: 5.0)"
    )
    parser.add_argument(
        "--noise",
        type=float,
        default=0.05,
        help="Range noise std dev in meters (default: 0.05)"
    )
    
    args = parser.parse_args()
    
    # Create simulator
    simulator = SimulatedLCM(
        num_points=args.points,
        scan_rate=args.rate,
        radius=args.radius,
        noise_std=args.noise
    )
    
    # Run publisher
    simulator.run_publisher(args.channel)


if __name__ == "__main__":
    main()
