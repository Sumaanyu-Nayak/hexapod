"""
LCM Publisher for LiDAR frames.
Encodes and publishes scans over LCM network.
"""

import logging
import time
import zlib
import struct
import threading
from typing import Optional
from dataclasses import dataclass

# Try to import LCM, fallback if not available
try:
    import lcm
    import sys
    import os
    # Add parent directory to path to import generated LCM types
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../..'))
    from lidar import lidar_frame_t, point2d_t
    LCM_AVAILABLE = True
except ImportError as e:
    LCM_AVAILABLE = False
    logging.warning(f"python-lcm or LCM types not available: {e}")

from utils import get_timestamp_us, RateLimit
from scan_processor import ProcessedScan


logger = logging.getLogger(__name__)


@dataclass
class PublishStats:
    """Publishing statistics."""
    frames_sent: int = 0
    bytes_sent: int = 0
    frames_compressed: int = 0
    compression_ratio: float = 0.0
    last_publish_time_us: int = 0


class LCMPublisher:
    """
    Publishes LiDAR frames over LCM.
    Supports compression and rate limiting.
    """
    
    def __init__(
        self,
        channel: str = "LIDAR_FRAME",
        device_id: str = "rplidar_01",
        compress: bool = False,
        compression_level: int = 6,
        max_rate_hz: float = 10.0,
        lcm_url: str = ""
    ):
        """
        Args:
            channel: LCM channel name
            device_id: Device identifier
            compress: Enable zlib compression
            compression_level: Compression level (1-9)
            max_rate_hz: Maximum publish rate
            lcm_url: LCM URL (empty for default multicast)
        """
        self.channel = channel
        self.device_id = device_id
        self.compress = compress
        self.compression_level = compression_level
        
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
                else:
                    self.lcm_handle = lcm.LCM()
                logger.info(f"LCM initialized: channel={channel}, url={lcm_url or 'default'}")
            except Exception as e:
                logger.error(f"Failed to initialize LCM: {e}")
                self.lcm_handle = None
        else:
            logger.warning("LCM not available - frames will not be published")
        
        logger.info(
            f"LCMPublisher initialized: channel={channel}, "
            f"compress={compress}, rate={max_rate_hz}Hz"
        )
    
    def publish(self, scan: ProcessedScan, scan_rate_hz: float = 0.0) -> bool:
        """
        Publish a processed scan.
        
        Args:
            scan: ProcessedScan object
            scan_rate_hz: Actual scan rate (for metadata)
            
        Returns:
            True if published successfully
        """
        # Check rate limit
        if not self.rate_limiter.should_allow():
            logger.debug("Rate limited, skipping publish")
            return False
        
        # If LCM not available, log to file as fallback
        if self.lcm_handle is None:
            self._fallback_publish(scan)
            return False
        
        try:
            # Encode message
            message_bytes = self._encode_frame(scan, scan_rate_hz)
            
            # Publish over LCM
            self.lcm_handle.publish(self.channel, message_bytes)
            
            # Update statistics
            with self.stats_lock:
                self.stats.frames_sent += 1
                self.stats.bytes_sent += len(message_bytes)
                self.stats.last_publish_time_us = get_timestamp_us()
            
            logger.debug(
                f"Published scan {scan.scan_id}: "
                f"{scan.num_points} points, {len(message_bytes)} bytes"
            )
            
            return True
        
        except Exception as e:
            logger.error(f"Failed to publish scan: {e}")
            return False
    
    def _encode_frame(self, scan: ProcessedScan, scan_rate_hz: float) -> bytes:
        """
        Encode scan into LCM message format using generated bindings.
        
        Args:
            scan: ProcessedScan object
            scan_rate_hz: Scan rate
            
        Returns:
            Encoded LCM message bytes
        """
        # Create LCM message
        msg = lidar_frame_t()
        msg.timestamp_us = scan.timestamp_us
        msg.scan_id = scan.scan_id
        msg.num_points = min(scan.num_points, 4000)  # Cap at max array size
        msg.device_id = self.device_id
        msg.scan_rate_hz = scan_rate_hz
        
        # Robot pose (default to 0 if not available)
        msg.robot_x = 0.0
        msg.robot_y = 0.0
        msg.robot_theta = 0.0
        
        # Prepare points data - use fixed-size array
        points_data = scan.points[:msg.num_points]  # Truncate if needed
        
        # Initialize all 4000 points (LCM fixed array)
        msg.points = [point2d_t() for _ in range(4000)]
        
        # Fill in actual points
        for i in range(msg.num_points):
            msg.points[i].x = float(points_data[i, 0])
            msg.points[i].y = float(points_data[i, 1])
            msg.points[i].intensity = float(points_data[i, 2])
        
        # Encode to bytes
        return msg.encode()
    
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
                'frames_compressed': self.stats.frames_compressed,
                'compression_ratio': self.stats.compression_ratio,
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
    Decode a frame message (for testing/subscriber).
    
    Args:
        message_bytes: Encoded message
        
    Returns:
        ProcessedScan object or None if decode fails
    """
    try:
        # Parse header
        header_size = struct.calcsize('<qiifBB')
        if len(message_bytes) < header_size:
            return None
        
        timestamp_us, scan_id, num_points, scan_rate, compressed, device_id_len = struct.unpack(
            '<qiifBB',
            message_bytes[:header_size]
        )
        
        # Extract device_id
        offset = header_size
        device_id = message_bytes[offset:offset + device_id_len].decode('utf-8')
        offset += device_id_len
        
        # Extract points data
        points_bytes = message_bytes[offset:]
        
        # Decompress if needed
        if compressed:
            points_bytes = zlib.decompress(points_bytes)
        
        # Convert to numpy array
        import numpy as np
        points = np.frombuffer(points_bytes, dtype=np.float32).reshape(-1, 3)
        
        # Create ProcessedScan
        scan = ProcessedScan(
            timestamp_us=timestamp_us,
            scan_id=scan_id,
            points=points,
            num_points=num_points,
            scan_rate_hz=scan_rate
        )
        
        return scan
    
    except Exception as e:
        logger.error(f"Failed to decode frame: {e}")
        return None
