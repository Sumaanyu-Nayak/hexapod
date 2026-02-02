"""
GPS LCM Listener for receiving GPS fix and satellite data.
"""

import lcm
import threading
import time
import sys
import os
from queue import Queue, Empty
from dataclasses import dataclass
from typing import Optional

# Add parent directory to import GPS types
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from gps import gps_fix_t, satellite_info_t


@dataclass
class GPSData:
    """Container for GPS fix data."""
    timestamp_us: int
    gps_time_us: int
    fix_quality: int
    fix_mode: int
    satellites_used: int
    latitude_deg: float
    longitude_deg: float
    altitude_m: float
    hdop: float
    speed_kmh: float
    track_deg: float
    
    @property
    def has_fix(self) -> bool:
        """Check if GPS has a valid fix."""
        return self.fix_quality > 0
    
    @property
    def fix_type_str(self) -> str:
        """Get human-readable fix type."""
        types = {
            0: "No Fix",
            1: "GPS Fix",
            2: "DGPS Fix",
            3: "PPS Fix",
            4: "RTK Fix",
            5: "Float RTK",
            6: "Estimated",
            7: "Manual",
            8: "Simulation"
        }
        return types.get(self.fix_quality, "Unknown")


@dataclass
class SatelliteData:
    """Container for satellite information."""
    timestamp_us: int
    gps_satellites: int
    glonass_satellites: int
    satellites: list
    num_satellites: int
    
    @property
    def total_satellites(self) -> int:
        """Total satellites in view."""
        return self.gps_satellites + self.glonass_satellites


class GPSListener:
    """
    LCM listener for GPS data streams.
    Receives GPS fix and satellite information.
    """
    
    def __init__(
        self,
        lcm_url: str = "udpm://239.255.76.67:7667?ttl=2",
        gps_fix_channel: str = "/shatapadi/gps_fix",
        satellite_channel: str = "/shatapadi/gps_satellites",
        queue_size: int = 10
    ):
        """
        Args:
            lcm_url: LCM provider URL
            gps_fix_channel: Channel for GPS fix messages
            satellite_channel: Channel for satellite info messages
            queue_size: Maximum queue size
        """
        self.lcm_url = lcm_url
        self.gps_fix_channel = gps_fix_channel
        self.satellite_channel = satellite_channel
        
        # Data queues
        self.gps_queue = Queue(maxsize=queue_size)
        self.satellite_queue = Queue(maxsize=queue_size)
        
        # Latest data
        self.latest_gps: Optional[GPSData] = None
        self.latest_satellites: Optional[SatelliteData] = None
        
        # Statistics
        self.gps_frames_received = 0
        self.satellite_frames_received = 0
        self.gps_frames_dropped = 0
        self.satellite_frames_dropped = 0
        
        # Publishing status tracking
        self.last_gps_time = 0.0
        self.last_satellite_time = 0.0
        self.publisher_timeout = 3.0  # Consider offline after 3 seconds
        
        # Thread control
        self.running = False
        self.thread: Optional[threading.Thread] = None
        
        # LCM handle
        self.lc: Optional[lcm.LCM] = None
        
    def start(self):
        """Start listening for GPS data."""
        if self.running:
            print("GPS listener already running")
            return
        
        try:
            # Initialize LCM
            self.lc = lcm.LCM()
            
            # Subscribe to channels
            self.lc.subscribe(self.gps_fix_channel, self._gps_fix_handler)
            self.lc.subscribe(self.satellite_channel, self._satellite_handler)
            
            print(f"GPS Listener initialized:")
            print(f"  LCM URL: {self.lcm_url}")
            print(f"  GPS Fix channel: {self.gps_fix_channel}")
            print(f"  Satellite channel: {self.satellite_channel}")
            
            # Start listener thread
            self.running = True
            self.thread = threading.Thread(target=self._listener_loop, daemon=True)
            self.thread.start()
            
            print("GPS listener thread started")
            
        except Exception as e:
            print(f"Failed to start GPS listener: {e}")
            self.running = False
    
    def stop(self):
        """Stop listening."""
        self.running = False
        if self.thread:
            self.thread.join(timeout=2.0)
        print("GPS listener stopped")
    
    def _listener_loop(self):
        """Main listener loop (runs in background thread)."""
        print("GPS listener loop started")
        while self.running:
            try:
                self.lc.handle_timeout(100)  # 100ms timeout
            except Exception as e:
                if self.running:
                    print(f"GPS listener error: {e}")
                time.sleep(0.1)
    
    def _gps_fix_handler(self, channel, data):
        """Handle GPS fix message."""
        try:
            msg = gps_fix_t.decode(data)
            
            # Convert to GPSData
            gps_data = GPSData(
                timestamp_us=msg.timestamp_us,
                gps_time_us=msg.gps_time_us,
                fix_quality=msg.fix_quality,
                fix_mode=msg.fix_mode,
                satellites_used=msg.satellites_used,
                latitude_deg=msg.latitude_deg,
                longitude_deg=msg.longitude_deg,
                altitude_m=msg.altitude_m,
                hdop=msg.hdop,
                speed_kmh=msg.speed_kmh,
                track_deg=msg.track_deg
            )
            
            # Update latest
            self.latest_gps = gps_data
            self.gps_frames_received += 1
            self.last_gps_time = time.time()
            
            # Add to queue (drop oldest if full)
            try:
                self.gps_queue.put_nowait(gps_data)
            except:
                try:
                    self.gps_queue.get_nowait()  # Remove oldest
                    self.gps_queue.put_nowait(gps_data)
                    self.gps_frames_dropped += 1
                except:
                    pass
                    
        except Exception as e:
            print(f"Error decoding GPS fix: {e}")
    
    def _satellite_handler(self, channel, data):
        """Handle satellite info message."""
        try:
            msg = satellite_info_t.decode(data)
            
            # Extract satellite list
            satellites = []
            for i in range(msg.num_satellites):
                sat = msg.satellites[i]
                satellites.append({
                    'prn': sat.prn,
                    'elevation': sat.elevation,
                    'azimuth': sat.azimuth,
                    'snr': sat.snr
                })
            
            # Convert to SatelliteData
            sat_data = SatelliteData(
                timestamp_us=msg.timestamp_us,
                gps_satellites=msg.gps_satellites_in_view,
                glonass_satellites=msg.glonass_satellites_in_view,
                satellites=satellites,
                num_satellites=msg.num_satellites
            )
            
            # Update latest
            self.latest_satellites = sat_data
            self.satellite_frames_received += 1
            self.last_satellite_time = time.time()
            
            # Add to queue
            try:
                self.satellite_queue.put_nowait(sat_data)
            except:
                try:
                    self.satellite_queue.get_nowait()
                    self.satellite_queue.put_nowait(sat_data)
                    self.satellite_frames_dropped += 1
                except:
                    pass
                    
        except Exception as e:
            print(f"Error decoding satellite info: {e}")
    
    def get_latest_gps(self) -> Optional[GPSData]:
        """Get latest GPS fix data."""
        return self.latest_gps
    
    def get_latest_satellites(self) -> Optional[SatelliteData]:
        """Get latest satellite data."""
        return self.latest_satellites
    
    def is_gps_publishing(self) -> bool:
        """Check if GPS data is being actively published."""
        if self.last_gps_time == 0.0:
            return False
        return (time.time() - self.last_gps_time) < self.publisher_timeout
    
    def is_satellite_publishing(self) -> bool:
        """Check if satellite data is being actively published."""
        if self.last_satellite_time == 0.0:
            return False
        return (time.time() - self.last_satellite_time) < self.publisher_timeout
    
    def is_publishing(self) -> bool:
        """Check if any GPS data is being published."""
        return self.is_gps_publishing() or self.is_satellite_publishing()
    
    def get_time_since_last_gps(self) -> float:
        """Get seconds since last GPS message."""
        if self.last_gps_time == 0.0:
            return float('inf')
        return time.time() - self.last_gps_time
    
    def get_time_since_last_satellite(self) -> float:
        """Get seconds since last satellite message."""
        if self.last_satellite_time == 0.0:
            return float('inf')
        return time.time() - self.last_satellite_time
    
    def get_statistics(self) -> dict:
        """Get listener statistics."""
        return {
            'gps_frames_received': self.gps_frames_received,
            'satellite_frames_received': self.satellite_frames_received,
            'gps_frames_dropped': self.gps_frames_dropped,
            'satellite_frames_dropped': self.satellite_frames_dropped,
            'is_publishing': self.is_publishing(),
            'is_gps_publishing': self.is_gps_publishing(),
            'is_satellite_publishing': self.is_satellite_publishing(),
            'time_since_gps': self.get_time_since_last_gps(),
            'time_since_satellite': self.get_time_since_last_satellite()
        }
