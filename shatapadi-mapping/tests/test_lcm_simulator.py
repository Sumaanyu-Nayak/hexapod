"""
Unit tests for simulated LCM data generator.
"""

import pytest
import numpy as np
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from simulated_lcm import SimulatedLCM, SimulatedLidarScan, generate_test_sequence


class TestSimulatedLidarScan:
    """Test cases for SimulatedLidarScan message."""
    
    def test_initialization(self):
        """Test scan message initialization."""
        scan = SimulatedLidarScan()
        
        assert scan.timestamp == 0
        assert scan.num_points == 0
        assert len(scan.ranges) == 0
        assert len(scan.angles) == 0


class TestSimulatedLCM:
    """Test cases for SimulatedLCM generator."""
    
    def test_initialization(self):
        """Test simulator initialization with default parameters."""
        sim = SimulatedLCM()
        
        assert sim.num_points == 360
        assert sim.scan_rate == 10.0
        assert sim.radius == 5.0
        assert sim.noise_std == 0.05
    
    def test_custom_initialization(self):
        """Test simulator with custom parameters."""
        sim = SimulatedLCM(
            num_points=180,
            scan_rate=20.0,
            radius=10.0,
            noise_std=0.1
        )
        
        assert sim.num_points == 180
        assert sim.scan_rate == 20.0
        assert sim.radius == 10.0
        assert sim.noise_std == 0.1
    
    def test_generate_scan_structure(self):
        """Test that generated scan has correct structure."""
        sim = SimulatedLCM(num_points=360)
        scan = sim.generate_scan()
        
        assert scan.num_points == 360
        assert len(scan.ranges) == 360
        assert len(scan.angles) == 360
        assert scan.timestamp > 0
    
    def test_scan_angles_range(self):
        """Test that scan angles cover full 360 degrees."""
        sim = SimulatedLCM(num_points=360)
        scan = sim.generate_scan()
        
        # Angles should span [0, 2π)
        assert scan.angles[0] >= 0
        assert scan.angles[-1] < 2 * np.pi
        
        # Should be evenly spaced
        angle_step = scan.angles[1] - scan.angles[0]
        expected_step = 2 * np.pi / 360
        assert abs(angle_step - expected_step) < 0.001
    
    def test_scan_ranges_positive(self):
        """Test that all ranges are positive."""
        sim = SimulatedLCM(num_points=360)
        scan = sim.generate_scan()
        
        assert np.all(scan.ranges > 0)
    
    def test_scan_ranges_reasonable(self):
        """Test that ranges are within reasonable bounds."""
        sim = SimulatedLCM(num_points=360, radius=5.0)
        scan = sim.generate_scan()
        
        # Ranges should be around the radius (with obstacle and noise)
        # Most points should be within reasonable range
        assert np.all(scan.ranges < 20.0)  # Not too large
        assert np.all(scan.ranges > 0.1)   # Not too small
    
    def test_obstacle_present(self):
        """Test that obstacle creates variation in ranges."""
        sim = SimulatedLCM(num_points=360, radius=5.0, noise_std=0.0)
        scan = sim.generate_scan()
        
        # With obstacle, should have different range values
        unique_ranges = len(np.unique(np.round(scan.ranges, 1)))
        assert unique_ranges > 1  # More than one unique range
    
    def test_multiple_scans_differ(self):
        """Test that consecutive scans differ (obstacle moves)."""
        sim = SimulatedLCM(num_points=360, noise_std=0.0)
        
        scan1 = sim.generate_scan()
        scan2 = sim.generate_scan()
        
        # Scans should differ due to moving obstacle
        assert not np.allclose(scan1.ranges, scan2.ranges)
    
    def test_obstacle_movement(self):
        """Test that obstacle position changes over time."""
        sim = SimulatedLCM(num_points=360)
        
        initial_angle = sim.obstacle_angle
        
        # Generate several scans
        for _ in range(10):
            sim.generate_scan()
        
        # Obstacle angle should have changed
        assert sim.obstacle_angle != initial_angle


class TestGenerateTestSequence:
    """Test cases for test sequence generation."""
    
    def test_sequence_length(self):
        """Test that correct number of scans is generated."""
        scans = generate_test_sequence(num_scans=10)
        
        assert len(scans) == 10
    
    def test_sequence_timestamps_increasing(self):
        """Test that timestamps increase monotonically."""
        scans = generate_test_sequence(num_scans=20)
        
        timestamps = [scan.timestamp for scan in scans]
        
        # Timestamps should be strictly increasing
        for i in range(len(timestamps) - 1):
            assert timestamps[i+1] > timestamps[i]
    
    def test_sequence_scans_valid(self):
        """Test that all scans in sequence are valid."""
        scans = generate_test_sequence(num_scans=15)
        
        for scan in scans:
            assert scan.num_points == 360
            assert len(scan.ranges) == 360
            assert len(scan.angles) == 360
            assert np.all(scan.ranges > 0)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
