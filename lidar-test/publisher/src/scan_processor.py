"""
Scan processor: converts polar LiDAR data to Cartesian coordinates.
Applies filtering, calibration, and downsampling.
"""

import numpy as np
import logging
from typing import Tuple, Optional
from dataclasses import dataclass


logger = logging.getLogger(__name__)


@dataclass
class ProcessedScan:
    """
    Processed scan in Cartesian coordinates.
    
    Attributes:
        timestamp_us: Microseconds since epoch
        scan_id: Monotonic scan counter
        points: Nx3 array (x, y, intensity) in float32
        num_points: Number of points
        scan_rate_hz: Actual scan rate
    """
    timestamp_us: int
    scan_id: int
    points: np.ndarray  # Shape: (N, 3) - x, y, intensity
    num_points: int
    scan_rate_hz: float = 0.0


class ScanProcessor:
    """
    Processes raw LiDAR scans: polar→cartesian, filtering, calibration.
    """
    
    def __init__(
        self,
        min_distance: float = 0.15,
        max_distance: float = 12.0,
        calibration_offset_x: float = 0.0,
        calibration_offset_y: float = 0.0,
        calibration_rotation_deg: float = 0.0,
        downsample_factor: int = 1
    ):
        """
        Args:
            min_distance: Minimum valid distance (meters)
            max_distance: Maximum valid distance (meters)
            calibration_offset_x: X-axis calibration offset (meters)
            calibration_offset_y: Y-axis calibration offset (meters)
            calibration_rotation_deg: Rotation calibration offset (degrees)
            downsample_factor: Downsample by keeping every Nth point (1 = no downsample)
        """
        self.min_distance = min_distance
        self.max_distance = max_distance
        self.calibration_offset_x = calibration_offset_x
        self.calibration_offset_y = calibration_offset_y
        self.calibration_rotation_rad = np.deg2rad(calibration_rotation_deg)
        self.downsample_factor = max(1, downsample_factor)
        
        # Pre-compute rotation matrix for calibration
        cos_theta = np.cos(self.calibration_rotation_rad)
        sin_theta = np.sin(self.calibration_rotation_rad)
        self.rotation_matrix = np.array([
            [cos_theta, -sin_theta],
            [sin_theta, cos_theta]
        ], dtype=np.float32)
        
        # Statistics
        self.total_scans = 0
        self.total_points_in = 0
        self.total_points_out = 0
        
        logger.info(
            f"ScanProcessor initialized: "
            f"range=[{min_distance:.2f}, {max_distance:.2f}]m, "
            f"offset=({calibration_offset_x:.3f}, {calibration_offset_y:.3f}), "
            f"rotation={calibration_rotation_deg:.1f}°, "
            f"downsample={downsample_factor}x"
        )
    
    def process(self, scan: 'LidarScan') -> ProcessedScan:
        """
        Process a raw LiDAR scan.
        
        Args:
            scan: Raw LidarScan object (polar coordinates)
            
        Returns:
            ProcessedScan object (cartesian coordinates)
        """
        angles = scan.angles
        distances = scan.distances
        intensities = scan.intensities
        
        self.total_scans += 1
        self.total_points_in += len(distances)
        
        # Step 1: Filter invalid distances
        valid_mask = (distances >= self.min_distance) & (distances <= self.max_distance)
        
        # Step 2: Downsample if requested
        if self.downsample_factor > 1:
            downsample_mask = np.zeros_like(valid_mask, dtype=bool)
            downsample_mask[::self.downsample_factor] = True
            valid_mask = valid_mask & downsample_mask
        
        # Apply mask
        angles_valid = angles[valid_mask]
        distances_valid = distances[valid_mask]
        intensities_valid = intensities[valid_mask]
        
        # Step 3: Convert polar to Cartesian (vectorized)
        x, y = self._polar_to_cartesian(angles_valid, distances_valid)
        
        # Step 4: Apply calibration transform
        if self.calibration_rotation_rad != 0 or self.calibration_offset_x != 0 or self.calibration_offset_y != 0:
            x, y = self._apply_calibration(x, y)
        
        # Step 5: Package as Nx3 array (x, y, intensity)
        points = np.column_stack((x, y, intensities_valid)).astype(np.float32)
        
        self.total_points_out += len(points)
        
        # Create processed scan
        processed = ProcessedScan(
            timestamp_us=scan.timestamp_us,
            scan_id=scan.scan_id,
            points=points,
            num_points=len(points)
        )
        
        return processed
    
    def _polar_to_cartesian(
        self,
        angles: np.ndarray,
        distances: np.ndarray
    ) -> Tuple[np.ndarray, np.ndarray]:
        """
        Convert polar coordinates to Cartesian.
        Vectorized for performance.
        
        Args:
            angles: Array of angles in radians
            distances: Array of distances in meters
            
        Returns:
            (x, y) tuple of numpy arrays
        """
        x = distances * np.cos(angles)
        y = distances * np.sin(angles)
        return x.astype(np.float32), y.astype(np.float32)
    
    def _apply_calibration(
        self,
        x: np.ndarray,
        y: np.ndarray
    ) -> Tuple[np.ndarray, np.ndarray]:
        """
        Apply calibration transform (rotation + translation).
        
        Args:
            x, y: Input coordinates
            
        Returns:
            (x, y) transformed coordinates
        """
        # Stack into Nx2 matrix for rotation
        points = np.column_stack((x, y))
        
        # Apply rotation
        if self.calibration_rotation_rad != 0:
            points = points @ self.rotation_matrix.T
        
        # Apply translation
        points[:, 0] += self.calibration_offset_x
        points[:, 1] += self.calibration_offset_y
        
        return points[:, 0].astype(np.float32), points[:, 1].astype(np.float32)
    
    def get_statistics(self) -> dict:
        """
        Get processing statistics.
        
        Returns:
            Dictionary with statistics
        """
        filter_ratio = 0.0
        if self.total_points_in > 0:
            filter_ratio = self.total_points_out / self.total_points_in
        
        return {
            'total_scans': self.total_scans,
            'total_points_in': self.total_points_in,
            'total_points_out': self.total_points_out,
            'filter_ratio': filter_ratio,
            'avg_points_per_scan': self.total_points_out / max(1, self.total_scans)
        }
    
    def reset_statistics(self):
        """Reset processing statistics."""
        self.total_scans = 0
        self.total_points_in = 0
        self.total_points_out = 0


def cartesian_to_polar(x: np.ndarray, y: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
    """
    Convert Cartesian coordinates to polar (utility function).
    
    Args:
        x, y: Cartesian coordinates
        
    Returns:
        (angles, distances) in radians and meters
    """
    distances = np.sqrt(x**2 + y**2)
    angles = np.arctan2(y, x)
    return angles.astype(np.float32), distances.astype(np.float32)


def downsample_points(
    points: np.ndarray,
    voxel_size: float
) -> np.ndarray:
    """
    Downsample points using voxel grid approach.
    
    Args:
        points: Nx3 array (x, y, intensity)
        voxel_size: Voxel size in meters
        
    Returns:
        Downsampled points array
    """
    if len(points) == 0 or voxel_size <= 0:
        return points
    
    # Compute voxel indices
    voxel_indices = np.floor(points[:, :2] / voxel_size).astype(np.int32)
    
    # Create unique voxel keys
    voxel_keys = voxel_indices[:, 0] * 1000000 + voxel_indices[:, 1]
    
    # Find unique voxels
    unique_keys, unique_indices = np.unique(voxel_keys, return_index=True)
    
    # Return points at unique voxel centers
    return points[unique_indices]


def filter_by_angle_range(
    points: np.ndarray,
    min_angle_deg: float,
    max_angle_deg: float
) -> np.ndarray:
    """
    Filter points by angle range.
    
    Args:
        points: Nx3 array (x, y, intensity)
        min_angle_deg: Minimum angle in degrees
        max_angle_deg: Maximum angle in degrees
        
    Returns:
        Filtered points array
    """
    if len(points) == 0:
        return points
    
    # Convert to polar
    angles_rad = np.arctan2(points[:, 1], points[:, 0])
    angles_deg = np.rad2deg(angles_rad)
    
    # Normalize to [0, 360)
    angles_deg = angles_deg % 360
    
    # Filter
    mask = (angles_deg >= min_angle_deg) & (angles_deg <= max_angle_deg)
    
    return points[mask]
