"""
Map builder for accumulating LiDAR scans into world map.
Maintains point cloud and occupancy grid representation.
"""

import numpy as np
from typing import Optional, Tuple, List
from collections import deque
from dataclasses import dataclass
import time


@dataclass
class MapFrame:
    """Container for a stored map frame (for replay)."""
    timestamp: int
    points: np.ndarray
    frame_index: int


class MapBuilder:
    """
    Accumulates LiDAR scans into a world map.
    Maintains both point cloud and occupancy grid representations.
    """
    
    def __init__(
        self,
        map_size: float = 50.0,
        resolution: float = 0.1,
        buffer_size: int = 100
    ):
        """
        Args:
            map_size: Map extent in meters (square map)
            resolution: Grid cell size in meters
            buffer_size: Number of recent frames to keep for replay
        """
        self.map_size = map_size
        self.resolution = resolution
        self.buffer_size = buffer_size
        
        # Calculate grid dimensions
        self.grid_size = int(map_size / resolution)
        
        # World map storage (all accumulated points)
        self.world_points: List[np.ndarray] = []
        self.total_points = 0
        
        # Occupancy grid (2D)
        self.occupancy_grid = np.zeros((self.grid_size, self.grid_size), dtype=np.float32)
        self.grid_counts = np.zeros((self.grid_size, self.grid_size), dtype=np.int32)
        
        # Frame buffer for replay
        self.frame_buffer: deque = deque(maxlen=buffer_size)
        self.frame_count = 0
        
        # Transform parameters (can be adjusted by user)
        self.transform_x = 0.0
        self.transform_y = 0.0
        self.transform_theta = 0.0
        
    def add_scan(
        self,
        points: np.ndarray,
        timestamp: int,
        apply_transform: bool = True
    ) -> int:
        """
        Add a new LiDAR scan to the map.
        
        Args:
            points: Nx2 array of (x, y) points
            timestamp: Scan timestamp in microseconds
            apply_transform: Whether to apply current transform
            
        Returns:
            Number of points added
        """
        if points.shape[0] == 0:
            return 0
        
        # Apply transform if requested
        if apply_transform:
            from utils import apply_transform_2d
            transformed_points = apply_transform_2d(
                points,
                self.transform_x,
                self.transform_y,
                self.transform_theta
            )
        else:
            transformed_points = points.copy()
        
        # Filter points outside map bounds
        half_size = self.map_size / 2
        valid_mask = (
            (transformed_points[:, 0] >= -half_size) &
            (transformed_points[:, 0] <= half_size) &
            (transformed_points[:, 1] >= -half_size) &
            (transformed_points[:, 1] <= half_size)
        )
        valid_points = transformed_points[valid_mask]
        
        if valid_points.shape[0] == 0:
            return 0
        
        # Add to world map
        self.world_points.append(valid_points)
        self.total_points += valid_points.shape[0]
        
        # Update occupancy grid
        self._update_occupancy_grid(valid_points)
        
        # Store frame for replay
        frame = MapFrame(
            timestamp=timestamp,
            points=valid_points.copy(),
            frame_index=self.frame_count
        )
        self.frame_buffer.append(frame)
        self.frame_count += 1
        
        return valid_points.shape[0]
    
    def get_all_points(self) -> np.ndarray:
        """
        Get all accumulated points as a single array.
        
        Returns:
            Nx2 array of all points
        """
        if not self.world_points:
            return np.zeros((0, 2))
        
        return np.vstack(self.world_points)
    
    def get_occupancy_grid(self) -> np.ndarray:
        """
        Get occupancy grid (normalized to [0, 1]).
        
        Returns:
            Grid array where 1 = occupied, 0 = free
        """
        # Normalize by max count for visualization
        max_count = self.grid_counts.max()
        if max_count > 0:
            return np.minimum(self.grid_counts / max_count, 1.0)
        else:
            return self.occupancy_grid
    
    def get_frame(self, index: int) -> Optional[MapFrame]:
        """
        Get a specific frame from the buffer.
        
        Args:
            index: Frame index (0 = oldest, -1 = newest)
            
        Returns:
            MapFrame or None if index out of range
        """
        try:
            return self.frame_buffer[index]
        except IndexError:
            return None
    
    def get_frame_count(self) -> int:
        """Get total number of frames processed."""
        return self.frame_count
    
    def get_buffered_frame_count(self) -> int:
        """Get number of frames currently in buffer."""
        return len(self.frame_buffer)
    
    def clear_map(self):
        """Clear all accumulated data."""
        self.world_points.clear()
        self.total_points = 0
        self.occupancy_grid.fill(0)
        self.grid_counts.fill(0)
        self.frame_buffer.clear()
        self.frame_count = 0
        print("Map cleared.")
    
    def set_transform(self, x: float, y: float, theta: float):
        """
        Set transform parameters for incoming scans.
        
        Args:
            x: Translation in x (meters)
            y: Translation in y (meters)
            theta: Rotation angle (radians)
        """
        self.transform_x = x
        self.transform_y = y
        self.transform_theta = theta
    
    def get_transform(self) -> Tuple[float, float, float]:
        """Get current transform parameters."""
        return self.transform_x, self.transform_y, self.transform_theta
    
    def get_map_info(self) -> dict:
        """
        Get map statistics and information.
        
        Returns:
            Dictionary with map info
        """
        return {
            'total_points': self.total_points,
            'frame_count': self.frame_count,
            'buffered_frames': len(self.frame_buffer),
            'map_size': self.map_size,
            'resolution': self.resolution,
            'grid_size': self.grid_size,
            'occupied_cells': (self.grid_counts > 0).sum(),
            'transform': (self.transform_x, self.transform_y, self.transform_theta)
        }
    
    def downsample_map(self, voxel_size: float) -> np.ndarray:
        """
        Get downsampled version of map for export/visualization.
        
        Args:
            voxel_size: Voxel grid size for downsampling
            
        Returns:
            Downsampled point cloud
        """
        all_points = self.get_all_points()
        
        if all_points.shape[0] == 0:
            return all_points
        
        from utils import downsample_points
        return downsample_points(all_points, voxel_size)
    
    def export_map(self, filepath: str, downsample: Optional[float] = None) -> bool:
        """
        Export map to PLY file.
        
        Args:
            filepath: Output file path
            downsample: Optional voxel size for downsampling
            
        Returns:
            True if successful
        """
        from pathlib import Path
        from utils import export_to_ply
        
        # Get points
        if downsample:
            points = self.downsample_map(downsample)
        else:
            points = self.get_all_points()
        
        if points.shape[0] == 0:
            print("Error: No points to export.")
            return False
        
        # Get latest timestamp
        timestamp = self.frame_buffer[-1].timestamp if self.frame_buffer else None
        
        # Create comment
        info = self.get_map_info()
        comment = f"Total points: {info['total_points']}, Frames: {info['frame_count']}"
        
        # Export
        success = export_to_ply(
            points,
            Path(filepath),
            timestamp=timestamp,
            comment=comment
        )
        
        if success:
            print(f"Exported {points.shape[0]} points to {filepath}")
        
        return success
    
    def _update_occupancy_grid(self, points: np.ndarray):
        """
        Update occupancy grid with new points.
        
        Args:
            points: Nx2 array of points
        """
        # Convert world coordinates to grid indices
        half_size = self.map_size / 2
        grid_x = ((points[:, 0] + half_size) / self.resolution).astype(np.int32)
        grid_y = ((points[:, 1] + half_size) / self.resolution).astype(np.int32)
        
        # Clip to grid bounds
        grid_x = np.clip(grid_x, 0, self.grid_size - 1)
        grid_y = np.clip(grid_y, 0, self.grid_size - 1)
        
        # Increment counts
        for gx, gy in zip(grid_x, grid_y):
            self.grid_counts[gy, gx] += 1
            self.occupancy_grid[gy, gx] = 1.0
    
    def grid_to_world(self, grid_x: int, grid_y: int) -> Tuple[float, float]:
        """
        Convert grid coordinates to world coordinates.
        
        Args:
            grid_x: Grid x index
            grid_y: Grid y index
            
        Returns:
            (world_x, world_y) in meters
        """
        half_size = self.map_size / 2
        world_x = grid_x * self.resolution - half_size
        world_y = grid_y * self.resolution - half_size
        return world_x, world_y
    
    def world_to_grid(self, world_x: float, world_y: float) -> Tuple[int, int]:
        """
        Convert world coordinates to grid coordinates.
        
        Args:
            world_x: World x coordinate (meters)
            world_y: World y coordinate (meters)
            
        Returns:
            (grid_x, grid_y) indices
        """
        half_size = self.map_size / 2
        grid_x = int((world_x + half_size) / self.resolution)
        grid_y = int((world_y + half_size) / self.resolution)
        return grid_x, grid_y


class ReplayController:
    """
    Controls frame replay functionality.
    """
    
    def __init__(self, map_builder: MapBuilder):
        """
        Args:
            map_builder: MapBuilder instance to control
        """
        self.map_builder = map_builder
        self.replay_mode = False
        self.replay_index = 0
        
    def enable_replay(self):
        """Enable replay mode."""
        self.replay_mode = True
        self.replay_index = max(0, self.map_builder.get_buffered_frame_count() - 1)
        
    def disable_replay(self):
        """Disable replay mode."""
        self.replay_mode = False
        
    def is_replay_active(self) -> bool:
        """Check if replay mode is active."""
        return self.replay_mode
    
    def step_forward(self) -> Optional[MapFrame]:
        """
        Step to next frame in replay.
        
        Returns:
            Next frame or None if at end
        """
        if not self.replay_mode:
            return None
        
        max_index = self.map_builder.get_buffered_frame_count() - 1
        if self.replay_index < max_index:
            self.replay_index += 1
            return self.map_builder.get_frame(self.replay_index)
        
        return None
    
    def step_backward(self) -> Optional[MapFrame]:
        """
        Step to previous frame in replay.
        
        Returns:
            Previous frame or None if at beginning
        """
        if not self.replay_mode:
            return None
        
        if self.replay_index > 0:
            self.replay_index -= 1
            return self.map_builder.get_frame(self.replay_index)
        
        return None
    
    def get_current_frame(self) -> Optional[MapFrame]:
        """Get current replay frame."""
        if not self.replay_mode:
            return None
        
        return self.map_builder.get_frame(self.replay_index)
    
    def get_replay_position(self) -> Tuple[int, int]:
        """
        Get current replay position.
        
        Returns:
            (current_index, total_frames)
        """
        return self.replay_index, self.map_builder.get_buffered_frame_count()
