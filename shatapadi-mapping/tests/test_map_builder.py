"""
Unit tests for map builder functionality.
"""

import pytest
import numpy as np
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from map_builder import MapBuilder, ReplayController


class TestMapBuilder:
    """Test cases for MapBuilder class."""
    
    def test_initialization(self):
        """Test map builder initialization."""
        builder = MapBuilder(map_size=20.0, resolution=0.1, buffer_size=50)
        
        assert builder.map_size == 20.0
        assert builder.resolution == 0.1
        assert builder.buffer_size == 50
        assert builder.grid_size == 200  # 20 / 0.1
        assert builder.total_points == 0
        assert builder.frame_count == 0
    
    def test_add_single_scan(self):
        """Test adding a single scan to map."""
        builder = MapBuilder(map_size=50.0, resolution=0.1)
        
        # Create test points (10 points in a line)
        points = np.array([[i, 0] for i in range(10)], dtype=np.float32)
        timestamp = 1000000
        
        points_added = builder.add_scan(points, timestamp, apply_transform=False)
        
        assert points_added == 10
        assert builder.total_points == 10
        assert builder.frame_count == 1
        assert len(builder.frame_buffer) == 1
    
    def test_add_multiple_scans(self):
        """Test accumulating multiple scans."""
        builder = MapBuilder(map_size=50.0, resolution=0.1)
        
        # Add 3 scans
        for i in range(3):
            points = np.random.rand(100, 2) * 10  # Random points
            timestamp = 1000000 + i * 100000
            builder.add_scan(points, timestamp, apply_transform=False)
        
        assert builder.frame_count == 3
        assert builder.total_points == 300
        assert len(builder.frame_buffer) == 3
    
    def test_transform_application(self):
        """Test that transform is applied to incoming scans."""
        builder = MapBuilder(map_size=50.0, resolution=0.1)
        
        # Set transform: translate by (5, 0)
        builder.set_transform(5.0, 0.0, 0.0)
        
        # Add scan at origin
        points = np.array([[0, 0]], dtype=np.float32)
        builder.add_scan(points, 1000000, apply_transform=True)
        
        # Get accumulated points
        all_points = builder.get_all_points()
        
        # Should be transformed to (5, 0)
        assert np.allclose(all_points[0], [5.0, 0.0], atol=0.01)
    
    def test_points_outside_bounds_filtered(self):
        """Test that points outside map bounds are filtered."""
        builder = MapBuilder(map_size=10.0, resolution=0.1)  # Small map
        
        # Create points both inside and outside bounds
        points = np.array([
            [0, 0],      # Inside
            [100, 100],  # Outside
            [2, 2],      # Inside
            [-100, 0]    # Outside
        ], dtype=np.float32)
        
        points_added = builder.add_scan(points, 1000000, apply_transform=False)
        
        # Only 2 points should be added
        assert points_added == 2
        assert builder.total_points == 2
    
    def test_buffer_size_limit(self):
        """Test that frame buffer respects size limit."""
        builder = MapBuilder(map_size=50.0, resolution=0.1, buffer_size=5)
        
        # Add 10 scans (more than buffer size)
        for i in range(10):
            points = np.array([[i, 0]], dtype=np.float32)
            builder.add_scan(points, 1000000 + i, apply_transform=False)
        
        # Frame count should be 10, but buffer should only have 5
        assert builder.frame_count == 10
        assert len(builder.frame_buffer) == 5
    
    def test_clear_map(self):
        """Test clearing all map data."""
        builder = MapBuilder(map_size=50.0, resolution=0.1)
        
        # Add some data
        points = np.random.rand(100, 2) * 10
        builder.add_scan(points, 1000000, apply_transform=False)
        
        # Clear
        builder.clear_map()
        
        assert builder.total_points == 0
        assert builder.frame_count == 0
        assert len(builder.frame_buffer) == 0
        assert len(builder.world_points) == 0
    
    def test_get_occupancy_grid(self):
        """Test occupancy grid generation."""
        builder = MapBuilder(map_size=10.0, resolution=0.5)
        
        # Add points at known locations
        points = np.array([[0, 0], [1, 1], [2, 2]], dtype=np.float32)
        builder.add_scan(points, 1000000, apply_transform=False)
        
        # Get occupancy grid
        grid = builder.get_occupancy_grid()
        
        assert grid.shape == (20, 20)  # 10 / 0.5
        assert grid.max() > 0  # Some cells should be occupied
    
    def test_grid_world_conversion(self):
        """Test conversion between grid and world coordinates."""
        builder = MapBuilder(map_size=10.0, resolution=1.0)
        
        # Center of map should be at grid (5, 5)
        grid_x, grid_y = builder.world_to_grid(0, 0)
        assert grid_x == 5
        assert grid_y == 5
        
        # Convert back
        world_x, world_y = builder.grid_to_world(grid_x, grid_y)
        assert abs(world_x) < 0.01
        assert abs(world_y) < 0.01
    
    def test_export_empty_map(self):
        """Test exporting empty map."""
        builder = MapBuilder(map_size=50.0, resolution=0.1)
        
        success = builder.export_map("test_empty.ply")
        
        assert not success  # Should fail for empty map


class TestReplayController:
    """Test cases for ReplayController."""
    
    def test_initialization(self):
        """Test replay controller initialization."""
        builder = MapBuilder()
        controller = ReplayController(builder)
        
        assert not controller.is_replay_active()
        assert controller.replay_index == 0
    
    def test_enable_disable_replay(self):
        """Test enabling and disabling replay mode."""
        builder = MapBuilder()
        controller = ReplayController(builder)
        
        controller.enable_replay()
        assert controller.is_replay_active()
        
        controller.disable_replay()
        assert not controller.is_replay_active()
    
    def test_step_forward(self):
        """Test stepping forward through frames."""
        builder = MapBuilder(buffer_size=10)
        
        # Add some frames
        for i in range(5):
            points = np.array([[i, 0]], dtype=np.float32)
            builder.add_scan(points, 1000000 + i, apply_transform=False)
        
        controller = ReplayController(builder)
        controller.enable_replay()
        
        # Should start at last frame (index 4)
        assert controller.replay_index == 4
        
        # Can't step forward from last frame
        frame = controller.step_forward()
        assert frame is None
        assert controller.replay_index == 4
    
    def test_step_backward(self):
        """Test stepping backward through frames."""
        builder = MapBuilder(buffer_size=10)
        
        # Add some frames
        for i in range(5):
            points = np.array([[i, 0]], dtype=np.float32)
            builder.add_scan(points, 1000000 + i, apply_transform=False)
        
        controller = ReplayController(builder)
        controller.enable_replay()
        
        # Step backward
        frame = controller.step_backward()
        assert frame is not None
        assert controller.replay_index == 3
        
        # Step backward again
        frame = controller.step_backward()
        assert frame is not None
        assert controller.replay_index == 2
    
    def test_replay_position(self):
        """Test getting replay position."""
        builder = MapBuilder(buffer_size=10)
        
        # Add frames
        for i in range(5):
            points = np.array([[i, 0]], dtype=np.float32)
            builder.add_scan(points, 1000000 + i, apply_transform=False)
        
        controller = ReplayController(builder)
        controller.enable_replay()
        
        current, total = controller.get_replay_position()
        assert current == 4  # Last frame
        assert total == 5    # Total frames


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
