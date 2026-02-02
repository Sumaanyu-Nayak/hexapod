"""
Hardware LiDAR driver with auto-detection and reconnection.
Supports RPLiDAR and generic serial devices.
"""

import logging
import time
import threading
from typing import Optional, Generator
from dataclasses import dataclass

# Try importing vendor SDKs
try:
    from rplidar import RPLidar as RPLidarSDK
    RPLIDAR_AVAILABLE = True
except ImportError:
    RPLIDAR_AVAILABLE = False

# Fallback to pyserial
try:
    import serial
    SERIAL_AVAILABLE = True
except ImportError:
    SERIAL_AVAILABLE = False

from simulated_lidar import LidarScan
from utils import get_timestamp_us


logger = logging.getLogger(__name__)


class LidarDriver:
    """
    Hardware LiDAR driver with reconnection logic.
    Auto-detects vendor SDK or falls back to serial.
    """
    
    def __init__(
        self,
        port: str = "/dev/ttyUSB0",
        baudrate: int = 115200,
        auto_detect: bool = True,
        reconnect_delay: float = 1.0,
        max_reconnect_attempts: int = 10
    ):
        """
        Args:
            port: Serial port device path
            baudrate: Baud rate (115200 for RPLiDAR A2/A3)
            auto_detect: Try to auto-detect LiDAR type
            reconnect_delay: Initial reconnection delay (seconds)
            max_reconnect_attempts: Maximum reconnection attempts
        """
        self.port = port
        self.baudrate = baudrate
        self.auto_detect = auto_detect
        self.reconnect_delay = reconnect_delay
        self.max_reconnect_attempts = max_reconnect_attempts
        
        # Device handle
        self.device = None
        self.device_type = None  # "rplidar" or "serial"
        
        # State
        self.running = False
        self.scan_id = 0
        self.reconnect_attempts = 0
        
        logger.info(
            f"LidarDriver initialized: port={port}, "
            f"baudrate={baudrate}, auto_detect={auto_detect}"
        )
    
    def start(self) -> bool:
        """
        Start the LiDAR device.
        
        Returns:
            True if started successfully
        """
        if self.running:
            logger.warning("LiDAR already running")
            return True
        
        # Try to connect
        if not self._connect():
            return False
        
        self.running = True
        self.scan_id = 0
        
        logger.info("LiDAR started successfully")
        return True
    
    def stop(self):
        """Stop the LiDAR device."""
        self.running = False
        self._disconnect()
        logger.info("LiDAR stopped")
    
    def is_running(self) -> bool:
        """Check if LiDAR is running."""
        return self.running
    
    def _connect(self) -> bool:
        """
        Connect to LiDAR device.
        
        Returns:
            True if connected successfully
        """
        # Try RPLiDAR SDK first if available
        if RPLIDAR_AVAILABLE and self.auto_detect:
            if self._connect_rplidar():
                return True
        
        # Fallback to generic serial
        if SERIAL_AVAILABLE:
            if self._connect_serial():
                return True
        
        logger.error("Failed to connect to LiDAR device")
        return False
    
    def _connect_rplidar(self) -> bool:
        """
        Connect using RPLiDAR SDK.
        
        Returns:
            True if connected successfully
        """
        try:
            logger.info("Attempting RPLiDAR SDK connection...")
            self.device = RPLidarSDK(self.port, baudrate=self.baudrate)
            
            # Get device info to verify connection
            info = self.device.get_info()
            logger.info(f"RPLiDAR connected: {info}")
            
            self.device_type = "rplidar"
            self.reconnect_attempts = 0
            return True
        
        except Exception as e:
            logger.warning(f"RPLiDAR SDK connection failed: {e}")
            self.device = None
            return False
    
    def _connect_serial(self) -> bool:
        """
        Connect using generic serial.
        
        Returns:
            True if connected successfully
        """
        try:
            logger.info("Attempting generic serial connection...")
            self.device = serial.Serial(
                self.port,
                baudrate=self.baudrate,
                timeout=1.0
            )
            
            logger.info("Serial connection established")
            self.device_type = "serial"
            self.reconnect_attempts = 0
            return True
        
        except Exception as e:
            logger.warning(f"Serial connection failed: {e}")
            self.device = None
            return False
    
    def _disconnect(self):
        """Disconnect from LiDAR device."""
        if self.device is None:
            return
        
        try:
            if self.device_type == "rplidar":
                self.device.stop()
                self.device.stop_motor()
                self.device.disconnect()
            elif self.device_type == "serial":
                self.device.close()
            
            logger.info("LiDAR disconnected")
        
        except Exception as e:
            logger.error(f"Error during disconnect: {e}")
        
        finally:
            self.device = None
            self.device_type = None
    
    def _reconnect(self) -> bool:
        """
        Attempt to reconnect with exponential backoff.
        
        Returns:
            True if reconnected successfully
        """
        if self.reconnect_attempts >= self.max_reconnect_attempts:
            logger.error("Max reconnection attempts reached")
            return False
        
        self.reconnect_attempts += 1
        delay = self.reconnect_delay * (2 ** (self.reconnect_attempts - 1))
        
        logger.info(
            f"Reconnection attempt {self.reconnect_attempts}/{self.max_reconnect_attempts}, "
            f"waiting {delay:.1f}s..."
        )
        time.sleep(delay)
        
        self._disconnect()
        return self._connect()
    
    def read_scans(self) -> Generator[LidarScan, None, None]:
        """
        Generator that yields scans from hardware.
        
        Yields:
            LidarScan objects
        """
        while self.running:
            try:
                if self.device is None:
                    # Attempt reconnection
                    if not self._reconnect():
                        break
                    continue
                
                # Read scan based on device type
                if self.device_type == "rplidar":
                    yield from self._read_scans_rplidar()
                elif self.device_type == "serial":
                    yield from self._read_scans_serial()
            
            except Exception as e:
                logger.error(f"Error reading scans: {e}")
                self.device = None  # Force reconnection
    
    def _read_scans_rplidar(self) -> Generator[LidarScan, None, None]:
        """Read scans using RPLiDAR SDK."""
        try:
            # Start scanning
            self.device.start_motor()
            
            for scan in self.device.iter_scans():
                if not self.running:
                    break
                
                # Convert RPLiDAR scan format to our format
                # scan is list of tuples: (quality, angle, distance)
                if len(scan) == 0:
                    continue
                
                import numpy as np
                
                # Extract data
                angles = np.array([np.deg2rad(point[1]) for point in scan], dtype=np.float32)
                distances = np.array([point[2] / 1000.0 for point in scan], dtype=np.float32)  # mm to m
                intensities = np.array([point[0] for point in scan], dtype=np.uint8)
                
                # Create scan
                lidar_scan = LidarScan(
                    timestamp_us=get_timestamp_us(),
                    scan_id=self.scan_id,
                    angles=angles,
                    distances=distances,
                    intensities=intensities
                )
                
                self.scan_id += 1
                yield lidar_scan
        
        except Exception as e:
            logger.error(f"RPLiDAR scan error: {e}")
            raise
    
    def _read_scans_serial(self) -> Generator[LidarScan, None, None]:
        """
        Read scans using generic serial (placeholder).
        Actual implementation depends on your LiDAR's protocol.
        """
        logger.warning("Generic serial reading not fully implemented")
        
        # Placeholder: generate empty scans to prevent blocking
        import numpy as np
        
        while self.running:
            # This would normally parse serial data
            # For now, just yield empty scans
            time.sleep(0.1)
            
            lidar_scan = LidarScan(
                timestamp_us=get_timestamp_us(),
                scan_id=self.scan_id,
                angles=np.array([], dtype=np.float32),
                distances=np.array([], dtype=np.float32),
                intensities=np.array([], dtype=np.uint8)
            )
            
            self.scan_id += 1
            yield lidar_scan
