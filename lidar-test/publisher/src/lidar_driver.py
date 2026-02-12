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
        Read scans using RPLiDAR serial protocol.
        Implements basic RPLIDAR protocol parsing.
        """
        import numpy as np
        import struct
        
        logger.info("Starting RPLiDAR serial protocol reader")
        
        # Try to stop any ongoing scan and reset
        try:
            self.device.write(b'\xA5\x25')  # STOP command
            time.sleep(0.1)
            self.device.reset_input_buffer()
            self.device.reset_output_buffer()
        except:
            pass
        
        # Start scan - Send SCAN command (0xA5 0x20)
        try:
            self.device.write(b'\xA5\x20')
            time.sleep(0.1)
        except Exception as e:
            logger.error(f"Failed to send SCAN command: {e}")
            return
        
        # Read response descriptor (7 bytes)
        try:
            descriptor = self.device.read(7)
            if len(descriptor) != 7:
                logger.error(f"Invalid descriptor length: {len(descriptor)}")
                return
            
            # Verify start bytes
            if descriptor[0] != 0xA5 or descriptor[1] != 0x5A:
                logger.error(f"Invalid descriptor start bytes: {descriptor[0]:02x} {descriptor[1]:02x}")
                # Continue anyway - might work
        except Exception as e:
            logger.error(f"Failed to read descriptor: {e}")
            return
        
        logger.info("RPLiDAR scan started, reading data...")
        
        scan_data = []
        
        while self.running:
            try:
                # Read one measurement (5 bytes per point)
                data = self.device.read(5)
                
                if len(data) != 5:
                    continue
                
                # Parse measurement packet
                # Byte 0: Quality (bits 7-2), Start flag (bit 0)
                # Byte 1-2: Angle (little-endian, degrees * 64)
                # Byte 3-4: Distance (little-endian, mm / 4)
                
                quality = (data[0] >> 2) & 0x3F
                start_flag = (data[0] & 0x01) == 1
                angle_raw = (data[2] << 8) | data[1]
                distance_raw = (data[4] << 8) | data[3]
                
                # Convert to actual values
                angle_deg = (angle_raw >> 1) / 64.0  # Remove check bit and convert
                distance_m = (distance_raw / 4.0) / 1000.0  # Convert to meters
                
                # If start flag, yield previous scan and start new one
                if start_flag and len(scan_data) > 10:  # Min 10 points for valid scan
                    # Convert to numpy arrays
                    angles = np.array([p[0] for p in scan_data], dtype=np.float32)
                    distances = np.array([p[1] for p in scan_data], dtype=np.float32)
                    intensities = np.array([p[2] for p in scan_data], dtype=np.uint8)
                    
                    # Yield scan
                    lidar_scan = LidarScan(
                        timestamp_us=get_timestamp_us(),
                        scan_id=self.scan_id,
                        angles=angles,
                        distances=distances,
                        intensities=intensities
                    )
                    
                    self.scan_id += 1
                    yield lidar_scan
                    
                    # Start new scan
                    scan_data = []
                
                # Add point to current scan (only if valid distance)
                if distance_m > 0.01:  # Filter out zero/invalid readings
                    scan_data.append((angle_deg, distance_m, quality))
                
            except Exception as e:
                logger.error(f"Error reading scan data: {e}")
                time.sleep(0.1)
                # Try to recover
                try:
                    self.device.reset_input_buffer()
                except:
                    pass
