"""
Unit tests for utility functions.
"""

import pytest
import numpy as np
import sys
from pathlib import Path
from datetime import datetime
import tempfile
import os

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from utils import (
    timestamp_to_datetime,
    datetime_to_timestamp,
    apply_transform_2d,
    polar_to_cartesian,
    cartesian_to_polar,
    export_to_ply,
    load_from_ply,
    downsample_points,
    compute_bounding_box,
    filter_by_distance,
    normalize_angle
)


class TestTimestampConversion:
    """Test timestamp conversion functions."""
    
    def test_timestamp_to_datetime(self):
        """Test converting microsecond timestamp to datetime."""
        # Known timestamp: 2020-01-01 00:00:00
        timestamp_us = 1577836800 * 1000000
        dt = timestamp_to_datetime(timestamp_us)
        
        assert dt.year == 2020
        assert dt.month == 1
        assert dt.day == 1
    
    def test_datetime_to_timestamp(self):
        """Test converting datetime to microsecond timestamp."""
        dt = datetime(2020, 1, 1, 0, 0, 0)
        timestamp_us = datetime_to_timestamp(dt)
        
        # Should be around 1577836800000000
        expected = 1577836800 * 1000000
        assert abs(timestamp_us - expected) < 1000000  # Within 1 second
    
    def test_round_trip_conversion(self):
        """Test that conversion is reversible."""
        original_ts = 1577836800000000
        dt = timestamp_to_datetime(original_ts)
        back_to_ts = datetime_to_timestamp(dt)
        
        # Should be very close (microsecond precision)
        assert abs(back_to_ts - original_ts) < 1000


class TestTransforms:
    """Test coordinate transformation functions."""
    
    def test_apply_transform_translation_only(self):
        """Test 2D transform with only translation."""
        points = np.array([[0, 0], [1, 0], [0, 1]], dtype=np.float32)
        
        transformed = apply_transform_2d(points, x=5, y=3, theta=0)
        
        expected = np.array([[5, 3], [6, 3], [5, 4]], dtype=np.float32)
        assert np.allclose(transformed, expected, atol=0.01)
    
    def test_apply_transform_rotation_only(self):
        """Test 2D transform with only rotation."""
        points = np.array([[1, 0]], dtype=np.float32)
        
        # Rotate 90 degrees (π/2 radians)
        transformed = apply_transform_2d(points, x=0, y=0, theta=np.pi/2)
        
        expected = np.array([[0, 1]], dtype=np.float32)
        assert np.allclose(transformed, expected, atol=0.01)
    
    def test_apply_transform_combined(self):
        """Test 2D transform with both translation and rotation."""
        points = np.array([[1, 0]], dtype=np.float32)
        
        # Rotate 90° and translate by (2, 3)
        transformed = apply_transform_2d(points, x=2, y=3, theta=np.pi/2)
        
        expected = np.array([[2, 4]], dtype=np.float32)
        assert np.allclose(transformed, expected, atol=0.01)
    
    def test_polar_to_cartesian(self):
        """Test polar to Cartesian conversion."""
        ranges = np.array([1.0, 2.0, 3.0])
        angles = np.array([0, np.pi/2, np.pi])
        
        points = polar_to_cartesian(ranges, angles)
        
        expected = np.array([[1, 0], [0, 2], [-3, 0]], dtype=np.float32)
        assert np.allclose(points, expected, atol=0.01)
    
    def test_cartesian_to_polar(self):
        """Test Cartesian to polar conversion."""
        points = np.array([[1, 0], [0, 2], [-3, 0]], dtype=np.float32)
        
        ranges, angles = cartesian_to_polar(points)
        
        expected_ranges = np.array([1.0, 2.0, 3.0])
        expected_angles = np.array([0, np.pi/2, np.pi])
        
        assert np.allclose(ranges, expected_ranges, atol=0.01)
        assert np.allclose(angles, expected_angles, atol=0.01)
    
    def test_polar_cartesian_round_trip(self):
        """Test that polar<->Cartesian conversion is reversible."""
        original_ranges = np.array([1.0, 2.0, 3.0])
        original_angles = np.array([0.5, 1.0, 1.5])
        
        points = polar_to_cartesian(original_ranges, original_angles)
        ranges, angles = cartesian_to_polar(points)
        
        assert np.allclose(ranges, original_ranges, atol=0.01)
        assert np.allclose(angles, original_angles, atol=0.01)


class TestPLYExport:
    """Test PLY file export/import."""
    
    def test_export_2d_points(self):
        """Test exporting 2D points to PLY."""
        points = np.array([[1, 2], [3, 4], [5, 6]], dtype=np.float32)
        
        with tempfile.NamedTemporaryFile(suffix='.ply', delete=False) as f:
            filepath = Path(f.name)
        
        try:
            success = export_to_ply(points, filepath)
            assert success
            assert filepath.exists()
            
            # Check file contents
            content = filepath.read_text()
            assert "ply" in content
            assert "element vertex 3" in content
            
        finally:
            if filepath.exists():
                filepath.unlink()
    
    def test_export_3d_points(self):
        """Test exporting 3D points to PLY."""
        points = np.array([[1, 2, 3], [4, 5, 6]], dtype=np.float32)
        
        with tempfile.NamedTemporaryFile(suffix='.ply', delete=False) as f:
            filepath = Path(f.name)
        
        try:
            success = export_to_ply(points, filepath)
            assert success
            assert filepath.exists()
        finally:
            if filepath.exists():
                filepath.unlink()
    
    def test_export_with_metadata(self):
        """Test exporting with timestamp and comment."""
        points = np.array([[1, 2]], dtype=np.float32)
        
        with tempfile.NamedTemporaryFile(suffix='.ply', delete=False) as f:
            filepath = Path(f.name)
        
        try:
            timestamp = 1577836800000000
            comment = "Test export"
            
            success = export_to_ply(points, filepath, timestamp=timestamp, comment=comment)
            assert success
            
            content = filepath.read_text()
            assert "2020" in content  # Timestamp converted to date
            assert "Test export" in content
            
        finally:
            if filepath.exists():
                filepath.unlink()
    
    def test_load_ply(self):
        """Test loading PLY file."""
        # Create and export points
        original_points = np.array([[1, 2], [3, 4], [5, 6]], dtype=np.float32)
        
        with tempfile.NamedTemporaryFile(suffix='.ply', delete=False) as f:
            filepath = Path(f.name)
        
        try:
            export_to_ply(original_points, filepath)
            
            # Load back
            loaded_points = load_from_ply(filepath)
            
            assert loaded_points is not None
            assert loaded_points.shape[0] == 3
            assert loaded_points.shape[1] == 3  # Z=0 added
            
            # Check XY coordinates match
            assert np.allclose(loaded_points[:, :2], original_points, atol=0.01)
            
        finally:
            if filepath.exists():
                filepath.unlink()


class TestPointOperations:
    """Test point cloud operations."""
    
    def test_downsample_points(self):
        """Test point cloud downsampling."""
        # Create dense points
        points = np.random.rand(1000, 2) * 10
        
        # Downsample with 1m voxels
        downsampled = downsample_points(points, voxel_size=1.0)
        
        # Should have fewer points
        assert downsampled.shape[0] < points.shape[0]
        assert downsampled.shape[1] == 2
    
    def test_compute_bounding_box(self):
        """Test bounding box computation."""
        points = np.array([[0, 0], [5, 3], [-2, 4]], dtype=np.float32)
        
        min_coords, max_coords = compute_bounding_box(points)
        
        assert np.allclose(min_coords, [-2, 0])
        assert np.allclose(max_coords, [5, 4])
    
    def test_filter_by_distance(self):
        """Test filtering points by distance."""
        points = np.array([
            [0, 0],    # distance = 0
            [3, 4],    # distance = 5
            [6, 8],    # distance = 10
            [9, 12]    # distance = 15
        ], dtype=np.float32)
        
        filtered = filter_by_distance(points, max_distance=10.0)
        
        # Should keep first 3 points
        assert filtered.shape[0] == 3
    
    def test_normalize_angle(self):
        """Test angle normalization."""
        # Test various angles
        assert abs(normalize_angle(0)) < 0.01
        assert abs(normalize_angle(np.pi) - np.pi) < 0.01
        assert abs(normalize_angle(-np.pi) - (-np.pi)) < 0.01
        
        # Test wrapping
        assert abs(normalize_angle(3 * np.pi) - (-np.pi)) < 0.01
        assert abs(normalize_angle(-3 * np.pi) - np.pi) < 0.01


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
