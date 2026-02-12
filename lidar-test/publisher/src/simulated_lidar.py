"""
Simulated LiDAR data generator for testing.
Generates realistic rotating scans with obstacles.
"""

import numpy as np
import time
import logging
from typing import Optional, Generator, NamedTuple
from dataclasses import dataclass
from pathlib import Path


logger = logging.getLogger(__name__)


@dataclass
class LidarScan:
    """
    Container for a single LiDAR scan.
    
    Attributes:
        timestamp_us: Microseconds since epoch
        scan_id: Monotonic scan counter
        angles: Array of angles in radians (Nx1)
        distances: Array of distances in meters (Nx1)
        intensities: Array of intensity values 0-255 (Nx1)
    """
    timestamp_us: int
    scan_id: int
    angles: np.ndarray      # Shape: (N,) radians
    distances: np.ndarray   # Shape: (N,) meters
    intensities: np.ndarray # Shape: (N,) 0-255


class SimulatedLidar:
    """
    Simulated LiDAR device that generates realistic scans.
    Includes rotating obstacles and configurable parameters.
    """
    
    def __init__(
        self,
        scan_rate_hz: float = 10.0,
        num_points: int = 720,  # Increased from 360 for better resolution
        min_distance: float = 0.15,
        max_distance: float = 12.0,
        room_size: float = 10.0,
        num_obstacles: int = 3,
        noise_stddev: float = 0.02
    ):
        """
        Args:
            scan_rate_hz: Scan rate in Hz
            num_points: Number of points per scan
            min_distance: Minimum valid distance (meters)
            max_distance: Maximum valid distance (meters)
            room_size: Size of simulated room (meters, square)
            num_obstacles: Number of moving obstacles
            noise_stddev: Standard deviation of distance noise (meters)
        """
        self.scan_rate_hz = scan_rate_hz
        self.num_points = num_points
        self.min_distance = min_distance
        self.max_distance = max_distance
        self.room_size = room_size
        self.num_obstacles = num_obstacles
        self.noise_stddev = noise_stddev
        
        # State
        self.scan_id = 0
        self.running = False
        self.start_time = 0.0
        
        # Obstacle positions and velocities
        self.obstacle_positions = []
        self.obstacle_velocities = []
        self.obstacle_radii = []
        
        # Initialize obstacles
        np.random.seed(42)  # Reproducible simulation
        for i in range(num_obstacles):
            # Random position in room
            pos = np.array([
                np.random.uniform(-room_size/3, room_size/3),
                np.random.uniform(-room_size/3, room_size/3)
            ])
            # Random velocity (slow movement)
            vel = np.array([
                np.random.uniform(-0.3, 0.3),
                np.random.uniform(-0.3, 0.3)
            ])
            # Random radius
            radius = np.random.uniform(0.2, 0.5)
            
            self.obstacle_positions.append(pos)
            self.obstacle_velocities.append(vel)
            self.obstacle_radii.append(radius)
        
        logger.info(f"Simulated LiDAR initialized: {scan_rate_hz} Hz, {num_points} points/scan")
    
    def start(self) -> bool:
        """Start the simulated LiDAR."""
        self.running = True
        self.start_time = time.time()
        self.scan_id = 0
        logger.info("Simulated LiDAR started")
        return True
    
    def stop(self):
        """Stop the simulated LiDAR."""
        self.running = False
        logger.info("Simulated LiDAR stopped")
    
    def is_running(self) -> bool:
        """Check if LiDAR is running."""
        return self.running
    
    def _update_obstacles(self, dt: float):
        """Update obstacle positions based on velocities."""
        for i in range(len(self.obstacle_positions)):
            # Update position
            self.obstacle_positions[i] += self.obstacle_velocities[i] * dt
            
            # Bounce off walls
            for axis in range(2):
                if abs(self.obstacle_positions[i][axis]) > self.room_size / 2:
                    self.obstacle_positions[i][axis] = np.clip(
                        self.obstacle_positions[i][axis],
                        -self.room_size / 2,
                        self.room_size / 2
                    )
                    self.obstacle_velocities[i][axis] *= -1
    
    def _raycast(self, angle: float) -> tuple[float, float]:
        """
        Cast a ray at given angle and find intersection distance.
        
        Args:
            angle: Ray angle in radians
            
        Returns:
            (distance, intensity) tuple
        """
        # Ray direction
        ray_dir = np.array([np.cos(angle), np.sin(angle)])
        
        # Calculate distance to each wall of the rectangular room
        # Walls are at x = ±room_size/2 and y = ±room_size/2
        half_size = self.room_size / 2
        
        wall_distances = []
        
        # Right wall (x = +half_size)
        if ray_dir[0] > 1e-10:  # Ray pointing right
            t = half_size / ray_dir[0]
            y = t * ray_dir[1]
            if abs(y) <= half_size:
                wall_distances.append(t)
        
        # Left wall (x = -half_size)
        if ray_dir[0] < -1e-10:  # Ray pointing left
            t = -half_size / ray_dir[0]
            y = t * ray_dir[1]
            if abs(y) <= half_size:
                wall_distances.append(t)
        
        # Top wall (y = +half_size)
        if ray_dir[1] > 1e-10:  # Ray pointing up
            t = half_size / ray_dir[1]
            x = t * ray_dir[0]
            if abs(x) <= half_size:
                wall_distances.append(t)
        
        # Bottom wall (y = -half_size)
        if ray_dir[1] < -1e-10:  # Ray pointing down
            t = -half_size / ray_dir[1]
            x = t * ray_dir[0]
            if abs(x) <= half_size:
                wall_distances.append(t)
        
        # Get minimum wall distance (closest wall)
        if wall_distances:
            min_distance = min(wall_distances)
        else:
            min_distance = self.max_distance  # Fallback
        
        # Check obstacle intersections
        for i, pos in enumerate(self.obstacle_positions):
            # Distance to obstacle center
            to_obstacle = pos
            proj = np.dot(to_obstacle, ray_dir)
            
            if proj < 0:
                continue  # Obstacle behind
            
            # Closest point on ray to obstacle center
            closest_point = proj * ray_dir
            distance_to_center = np.linalg.norm(to_obstacle - closest_point)
            
            # Check if ray intersects obstacle circle
            if distance_to_center < self.obstacle_radii[i]:
                # Calculate intersection distance
                chord_half = np.sqrt(self.obstacle_radii[i]**2 - distance_to_center**2)
                intersection_dist = proj - chord_half
                
                if intersection_dist > 0 and intersection_dist < min_distance:
                    min_distance = intersection_dist
        
        # Calculate intensity (closer = brighter, with randomness)
        intensity_base = 255 * (1.0 - min_distance / self.max_distance)
        intensity = np.clip(intensity_base + np.random.normal(0, 20), 0, 255)
        
        # Add measurement noise
        distance_noisy = min_distance + np.random.normal(0, self.noise_stddev)
        distance_noisy = np.clip(distance_noisy, self.min_distance, self.max_distance)
        
        return distance_noisy, intensity
    
    def generate_scan(self) -> LidarScan:
        """
        Generate a single scan.
        
        Returns:
            LidarScan object
        """
        if not self.running:
            raise RuntimeError("Simulated LiDAR not started")
        
        # Update obstacles
        current_time = time.time()
        dt = 1.0 / self.scan_rate_hz
        self._update_obstacles(dt)
        
        # Generate angles (0 to 2π)
        angles = np.linspace(0, 2 * np.pi, self.num_points, endpoint=False)
        
        # Raycast for each angle
        distances = np.zeros(self.num_points, dtype=np.float32)
        intensities = np.zeros(self.num_points, dtype=np.float32)
        
        for i, angle in enumerate(angles):
            dist, intensity = self._raycast(angle)
            distances[i] = dist
            intensities[i] = intensity
        
        # Create scan object
        timestamp_us = int(current_time * 1_000_000)
        scan = LidarScan(
            timestamp_us=timestamp_us,
            scan_id=self.scan_id,
            angles=angles.astype(np.float32),
            distances=distances,
            intensities=intensities.astype(np.uint8)
        )
        
        self.scan_id += 1
        return scan
    
    def read_scans(self) -> Generator[LidarScan, None, None]:
        """
        Generator that yields scans at configured rate.
        
        Yields:
            LidarScan objects
        """
        scan_interval = 1.0 / self.scan_rate_hz
        next_scan_time = time.time()
        
        while self.running:
            current_time = time.time()
            
            if current_time >= next_scan_time:
                # Generate and yield scan
                scan = self.generate_scan()
                yield scan
                
                # Schedule next scan
                next_scan_time += scan_interval
                
                # Prevent drift if we're running behind
                if next_scan_time < current_time:
                    next_scan_time = current_time + scan_interval
            else:
                # Sleep until next scan
                sleep_time = next_scan_time - current_time
                if sleep_time > 0:
                    time.sleep(min(sleep_time, 0.01))  # Sleep max 10ms at a time


class FilePlayback:
    """
    Playback LiDAR scans from a recorded file.
    File format: Binary dump of LidarScan objects.
    """
    
    def __init__(self, filepath: str, loop: bool = False):
        """
        Args:
            filepath: Path to recorded scan file
            loop: Loop playback when reaching end
        """
        self.filepath = Path(filepath)
        self.loop = loop
        self.scans = []
        self.current_index = 0
        self.running = False
        
        # Load scans from file
        self._load_scans()
    
    def _load_scans(self):
        """Load scans from file."""
        if not self.filepath.exists():
            raise FileNotFoundError(f"Scan file not found: {self.filepath}")
        
        # TODO: Implement binary file format loading
        # For now, this is a placeholder
        logger.warning("File playback not fully implemented")
        self.scans = []
    
    def start(self) -> bool:
        """Start playback."""
        self.running = True
        self.current_index = 0
        logger.info(f"Started playback from {self.filepath}")
        return True
    
    def stop(self):
        """Stop playback."""
        self.running = False
        logger.info("Stopped playback")
    
    def read_scans(self) -> Generator[LidarScan, None, None]:
        """
        Generator that yields scans from file.
        
        Yields:
            LidarScan objects
        """
        while self.running:
            if self.current_index >= len(self.scans):
                if self.loop:
                    self.current_index = 0
                else:
                    break
            
            yield self.scans[self.current_index]
            self.current_index += 1
            
            # Maintain approximate timing
            time.sleep(0.1)  # 10 Hz default
