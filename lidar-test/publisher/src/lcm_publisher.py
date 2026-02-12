"""
LCM Publisher for LiDAR frames.
Encodes and publishes scans over LCM network.
"""

import logging
import time
import struct
import threading
import numpy as np
from typing import Optional
from dataclasses import dataclass
from pathlib import Path

# Try to import LCM, fallback if not available
try:
    import lcm
    LCM_AVAILABLE = True
except ImportError:
    LCM_AVAILABLE = False
    logging.warning("python-lcm not available, LCM publishing disabled")

# Add parent directory to path to import lidar module
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from lidar.lidar_frame_t import lidar_frame_t
from lidar.point2d_t import point2d_t
from utils import get_timestamp_us, RateLimit
from scan_processor import ProcessedScan


logger = logging.getLogger(__name__)


@dataclass
class PublishStats:
    """Publishing statistics."""
    frames_sent: int = 0
    bytes_sent: int = 0
    last_publish_time_us: int = 0


class LCMPublisher:
    """
    Publishes LiDAR frames over LCM.
    Uses fixed-size arrays (4000 points max).
    """
    
    def __init__(
        self,
        channel: str = "LIDAR_FRAME",
        device_id: str = "rplidar_01",
        max_rate_hz: float = 10.0,
        lcm_url: str = ""
    ):
        """
        Args:
            channel: LCM channel name
            device_id: Device identifier
            max_rate_hz: Maximum publish rate
            lcm_url: LCM URL (empty for default multicast)
        """
        self.channel = channel
        self.device_id = device_id
        
        # Rate limiter
        self.rate_limiter = RateLimit(max_rate_hz)
        
        # Statistics
        self.stats = PublishStats()
        self.stats_lock = threading.Lock()
        
        # Initialize LCM
        self.lcm_handle = None
        if LCM_AVAILABLE:
            try:
                if lcm_url:
                    self.lcm_handle = lcm.LCM(lcm_url)
                    logger.info(f"LCM initialized: channel={channel}, url={lcm_url}")
                else:
                    self.lcm_handle = lcm.LCM()
                    logger.info(f"LCM initialized: channel={channel}, url=default")
            except Exception as e:
                logger.error(f"Failed to initialize LCM: {e}")
                self.lcm_handle = None
        else:
            logger.warning("LCM not available - frames will not be published")
        
        logger.info(
            f"LCMPublisher initialized: channel={channel}, "
            f"rate={max_rate_hz}Hz, max_points=4000"
        )
    
    def publish(self, scan: ProcessedScan, scan_rate_hz: float = 0.0) -> bool:
        """
        Publish a processed scan over LCM.
        
        Following the LCM pattern:
        - Create message → Set fields → Encode → Publish
        
        Args:
            scan: ProcessedScan object
            scan_rate_hz: Actual scan rate (for metadata)
            
        Returns:
            True if published successfully
        """
        # Rate limiting
        if not self.rate_limiter.should_allow():
            logger.debug("Rate limited, skipping publish")
            return False
        
        # Check if LCM is available
        if self.lcm_handle is None:
            self._fallback_publish(scan)
            return False
        
        try:
            # Encode the frame
            message_bytes = self._encode_frame(scan, scan_rate_hz)
            
            if len(message_bytes) == 0:
                logger.error("Encoded message is empty!")
                return False
            
            # Publish to LCM channel
            self.lcm_handle.publish(self.channel, message_bytes)
            
            # Update statistics
            with self.stats_lock:
                self.stats.frames_sent += 1
                self.stats.bytes_sent += len(message_bytes)
                self.stats.last_publish_time_us = get_timestamp_us()
            
            # Log periodically (every 100 frames)
            if scan.scan_id % 100 == 0:
                logger.info(
                    f"Published scan {scan.scan_id}: "
                    f"{scan.num_points} points, {len(message_bytes)} bytes"
                )
            else:
                logger.debug(
                    f"Published scan {scan.scan_id}: "
                    f"{scan.num_points} points, {len(message_bytes)} bytes"
                )
            
            return True
        
        except Exception as e:
            logger.error(f"Failed to publish scan {scan.scan_id}: {e}", exc_info=True)
            return False
    
    def _encode_frame(self, scan: ProcessedScan, scan_rate_hz: float) :
        """
        Encode scan into binary message format using LCM types.
        
        Following the LCM pattern:
        1. Create message object
        2. Set all fields
        3. Encode to bytes
        
        Args:
            scan: ProcessedScan object (Nx3 array: x, y, intensity)
            scan_rate_hz: Scan rate
            
        Returns:
            Encoded message bytes
        """
        # 1. Create lidar_frame_t message object
        frame = lidar_frame_t()
        
        # 2. Set all fields
        frame.timestamp_us = scan.timestamp_us
        frame.scan_id = scan.scan_id
        frame.device_id = self.device_id
        frame.scan_rate_hz = scan_rate_hz
        
        # Set number of points (limited to 4000 max by schema)
        frame.num_points = min(scan.num_points, 4000)
        
        # Convert point cloud: Nx3 numpy array → fixed-size point2d_t[4000] array
        # The frame.points array is pre-allocated with 4000 point2d_t objects
        for i in range(frame.num_points):
            frame.points[i].x = float(scan.points[i, 0])         # X coordinate
            frame.points[i].y = float(scan.points[i, 1])         # Y coordinate
            frame.points[i].intensity = float(scan.points[i, 2]) # Intensity value
        
        # Remaining points (4000 - num_points) are left as initialized zeros
        
        # Robot pose (optional, set to origin if not available)
        frame.robot_x = 0.0
        frame.robot_y = 0.0
        frame.robot_theta = 0.0
        
        # 3. Encode to bytes (LCM handles serialization)
        return frame.encode()
    
    def _fallback_publish(self, scan: ProcessedScan):
        """
        Fallback when LCM not available: log frame info.
        
        Args:
            scan: ProcessedScan object
        """
        logger.info(
            f"[FALLBACK] Scan {scan.scan_id}: "
            f"{scan.num_points} points, "
            f"timestamp={scan.timestamp_us}"
        )
    
    def get_statistics(self) -> dict:
        """
        Get publishing statistics.
        
        Returns:
            Statistics dictionary
        """
        with self.stats_lock:
            return {
                'frames_sent': self.stats.frames_sent,
                'bytes_sent': self.stats.bytes_sent,
                'last_publish_time_us': self.stats.last_publish_time_us
            }
    
    def reset_statistics(self):
        """Reset publishing statistics."""
        with self.stats_lock:
            self.stats = PublishStats()
    
    def close(self):
        """Close LCM connection."""
        if self.lcm_handle:
            # LCM doesn't have explicit close in Python binding
            self.lcm_handle = None
            logger.info("LCM publisher closed")


def decode_frame(message_bytes: bytes) -> Optional[ProcessedScan]:
    """
    Decode a frame message using LCM types.
    
    Args:
        message_bytes: Encoded message
        
    Returns:
        ProcessedScan object or None if decode fails
    """
    try:
        # Decode the LCM message
        frame = lidar_frame_t.decode(message_bytes)
        
        # Convert point2d_t objects back to numpy array (only num_points, not full 4000)
        # Nx3: x, y, intensity
        points = np.zeros((frame.num_points, 3), dtype=np.float32)
        for i in range(frame.num_points):
            points[i, 0] = frame.points[i].x
            points[i, 1] = frame.points[i].y
            points[i, 2] = frame.points[i].intensity
        
        # Create ProcessedScan
        scan = ProcessedScan(
            timestamp_us=frame.timestamp_us,
            scan_id=frame.scan_id,
            points=points,
            num_points=frame.num_points,
            scan_rate_hz=frame.scan_rate_hz
        )
        
        return scan
    
    except Exception as e:
        logger.error(f"Failed to decode frame: {e}")
        return None
