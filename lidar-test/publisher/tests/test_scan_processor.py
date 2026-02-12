"""
Unit tests for scan processor.
Tests polar-to-cartesian conversion, filtering, and calibration.
"""

import pytest
import numpy as np
import sys
sys.path.insert(0, '../src')

from scan_processor import (
    ScanProcessor,
    ProcessedScan,
    cartesian_to_polar,
    downsample_points,
    filter_by_angle_range
)
from simulated_lidar import LidarScan


class TestPolarToCartesian:
    """Test polar to Cartesian conversion."""
    
    def test_zero_angle(self):
        """Test conversion at 0 degrees (positive X-axis)."""
        processor = ScanProcessor()
        
        angles = np.array([0.0], dtype=np.float32)
        distances = np.array([1.0], dtype=np.float32)
        
        x, y = processor._polar_to_cartesian(angles, distances)
        
        assert np.isclose(x[0], 1.0, atol=1e-6)
        assert np.isclose(y[0], 0.0, atol=1e-6)
    
    def test_90_degrees(self):
        """Test conversion at 90 degrees (positive Y-axis)."""
        processor = ScanProcessor()
        
        angles = np.array([np.pi / 2], dtype=np.float32)
        distances = np.array([1.0], dtype=np.float32)
        
        x, y = processor._polar_to_cartesian(angles, distances)
        
        assert np.isclose(x[0], 0.0, atol=1e-6)
        assert np.isclose(y[0], 1.0, atol=1e-6)
    
    def test_180_degrees(self):
        """Test conversion at 180 degrees (negative X-axis)."""
        processor = ScanProcessor()
        
        angles = np.array([np.pi], dtype=np.float32)
        distances = np.array([1.0], dtype=np.float32)
        
        x, y = processor._polar_to_cartesian(angles, distances)
        
        assert np.isclose(x[0], -1.0, atol=1e-6)
        assert np.isclose(y[0], 0.0, atol=1e-6)
    
    def test_round_trip(self):
        """Test polar->cartesian->polar round trip."""
        # Original polar coordinates
        angles_orig = np.array([0.0, np.pi/4, np.pi/2, np.pi, 3*np.pi/2], dtype=np.float32)
        distances_orig = np.array([1.0, 2.0, 3.0, 4.0, 5.0], dtype=np.float32)
        
        # Convert to cartesian
        processor = ScanProcessor()
        x, y = processor._polar_to_cartesian(angles_orig, distances_orig)
        
        # Convert back to polar
        angles_back, distances_back = cartesian_to_polar(x, y)
        
        # Check distances match
        assert np.allclose(distances_orig, distances_back, atol=1e-6)
        
        # Check angles match (accounting for wraparound)
        for i in range(len(angles_orig)):
            angle_diff = abs(angles_orig[i] - angles_back[i])
            angle_diff = min(angle_diff, 2*np.pi - angle_diff)
            assert angle_diff < 1e-5


class TestRangeFiltering:
    """Test distance range filtering."""
    
    def test_filter_invalid_distances(self):
        """Test filtering of out-of-range measurements."""
        processor = ScanProcessor(min_distance=0.2, max_distance=10.0)
        
        # Create scan with some invalid distances
        angles = np.array([0.0, np.pi/4, np.pi/2, np.pi, 3*np.pi/2], dtype=np.float32)
        distances = np.array([0.1, 1.0, 5.0, 12.0, 3.0], dtype=np.float32)  # 0.1 and 12.0 invalid
        intensities = np.array([100, 150, 200, 50, 180], dtype=np.uint8)
        
        scan = LidarScan(
            timestamp_us=1000000,
            scan_id=0,
            angles=angles,
            distances=distances,
            intensities=intensities
        )
        
        processed = processor.process(scan)
        
        # Should have 3 valid points (1.0, 5.0, 3.0)
        assert processed.num_points == 3
        
        # Check that invalid points were filtered
        valid_distances = distances[(distances >= 0.2) & (distances <= 10.0)]
        assert len(valid_distances) == 3


class TestCalibration:
    """Test calibration transform."""
    
    def test_translation_only(self):
        """Test translation calibration."""
        processor = ScanProcessor(
            calibration_offset_x=1.0,
            calibration_offset_y=2.0,
            calibration_rotation_deg=0.0
        )
        
        # Point at origin in polar coordinates
        x = np.array([0.0], dtype=np.float32)
        y = np.array([0.0], dtype=np.float32)
        
        x_cal, y_cal = processor._apply_calibration(x, y)
        
        assert np.isclose(x_cal[0], 1.0, atol=1e-6)
        assert np.isclose(y_cal[0], 2.0, atol=1e-6)
    
    def test_rotation_only(self):
        """Test rotation calibration."""
        processor = ScanProcessor(
            calibration_offset_x=0.0,
            calibration_offset_y=0.0,
            calibration_rotation_deg=90.0  # 90 degrees counterclockwise
        )
        
        # Point on X-axis
        x = np.array([1.0], dtype=np.float32)
        y = np.array([0.0], dtype=np.float32)
        
        x_cal, y_cal = processor._apply_calibration(x, y)
        
        # After 90° rotation, should be on Y-axis
        assert np.isclose(x_cal[0], 0.0, atol=1e-6)
        assert np.isclose(y_cal[0], 1.0, atol=1e-6)
    
    def test_combined_transform(self):
        """Test combined rotation and translation."""
        processor = ScanProcessor(
            calibration_offset_x=1.0,
            calibration_offset_y=1.0,
            calibration_rotation_deg=45.0
        )
        
        # Point on X-axis
        x = np.array([1.0], dtype=np.float32)
        y = np.array([0.0], dtype=np.float32)
        
        x_cal, y_cal = processor._apply_calibration(x, y)
        
        # After 45° rotation: (cos(45°), sin(45°)) ≈ (0.707, 0.707)
        # Then translate by (1, 1)
        expected_x = np.cos(np.deg2rad(45)) + 1.0
        expected_y = np.sin(np.deg2rad(45)) + 1.0
        
        assert np.isclose(x_cal[0], expected_x, atol=1e-5)
        assert np.isclose(y_cal[0], expected_y, atol=1e-5)


class TestDownsampling:
    """Test downsampling functionality."""
    
    def test_no_downsample(self):
        """Test with downsampling disabled."""
        processor = ScanProcessor(downsample_factor=1)
        
        # Create scan with 10 points
        angles = np.linspace(0, 2*np.pi, 10, endpoint=False, dtype=np.float32)
        distances = np.ones(10, dtype=np.float32)
        intensities = np.ones(10, dtype=np.uint8) * 100
        
        scan = LidarScan(
            timestamp_us=1000000,
            scan_id=0,
            angles=angles,
            distances=distances,
            intensities=intensities
        )
        
        processed = processor.process(scan)
        
        # All points should be kept
        assert processed.num_points == 10
    
    def test_downsample_2x(self):
        """Test 2x downsampling."""
        processor = ScanProcessor(downsample_factor=2)
        
        # Create scan with 10 points
        angles = np.linspace(0, 2*np.pi, 10, endpoint=False, dtype=np.float32)
        distances = np.ones(10, dtype=np.float32)
        intensities = np.ones(10, dtype=np.uint8) * 100
        
        scan = LidarScan(
            timestamp_us=1000000,
            scan_id=0,
            angles=angles,
            distances=distances,
            intensities=intensities
        )
        
        processed = processor.process(scan)
        
        # Should keep every 2nd point (5 points)
        assert processed.num_points == 5


class TestStatistics:
    """Test statistics tracking."""
    
    def test_statistics_accumulation(self):
        """Test that statistics accumulate correctly."""
        processor = ScanProcessor()
        
        # Process multiple scans
        for i in range(5):
            angles = np.linspace(0, 2*np.pi, 360, endpoint=False, dtype=np.float32)
            distances = np.ones(360, dtype=np.float32)
            intensities = np.ones(360, dtype=np.uint8) * 100
            
            scan = LidarScan(
                timestamp_us=1000000 + i * 100000,
                scan_id=i,
                angles=angles,
                distances=distances,
                intensities=intensities
            )
            
            processor.process(scan)
        
        stats = processor.get_statistics()
        
        assert stats['total_scans'] == 5
        assert stats['total_points_in'] == 5 * 360
        assert stats['total_points_out'] == 5 * 360  # All valid
        assert np.isclose(stats['filter_ratio'], 1.0)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
