"""
LCM listener for receiving LiDAR scan data.
Runs in background thread and pushes decoded messages to thread-safe queue.
"""

import threading
import queue
import time
import struct
import zlib
import numpy as np
import sys
import os
from typing import Optional, Dict, Any, Callable
from dataclasses import dataclass

# Add parent directory to import LCM types
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)) + '/..')
from lidar import lidar_frame_t, point2d_t

# Try to import LCM
try:
    import lcm
    HAS_LCM = True
except ImportError:
    HAS_LCM = False


@dataclass
class LidarFrame:
    """Container for decoded LiDAR frame data."""
    timestamp: int  # microseconds
    points: np.ndarray  # Nx2 array of (x, y) points in meters
    ranges: Optional[np.ndarray] = None  # Raw ranges (optional)
    angles: Optional[np.ndarray] = None  # Raw angles (optional)


class LCMListener:
    """
    LCM listener that runs in a background thread.
    Decodes messages and pushes frames to a thread-safe queue.
    """
    
    def __init__(
        self,
        channel: str = "LIDAR_SCAN",
        queue_size: int = 100,
        message_decoder: Optional[Callable] = None
    ):
        """
        Args:
            channel: LCM channel name to subscribe to
            queue_size: Maximum number of frames to buffer
            message_decoder: Optional custom decoder function
        """
        self.channel = channel
        self.frame_queue = queue.Queue(maxsize=queue_size)
        self.message_decoder = message_decoder or self._default_decoder
        
        # Thread control
        self.running = False
        self.thread: Optional[threading.Thread] = None
        self.lc: Optional[Any] = None
        
        # Statistics
        self.frames_received = 0
        self.frames_dropped = 0
        self.last_timestamp = 0
        
    def start(self) -> bool:
        """
        Start the LCM listener thread.
        
        Returns:
            True if started successfully, False otherwise
        """
        if not HAS_LCM:
            print("Warning: LCM not installed. Listener cannot start.")
            return False
        
        if self.running:
            print("Warning: Listener already running.")
            return False
        
        try:
            # Initialize LCM
            self.lc = lcm.LCM()
            self.lc.subscribe(self.channel, self._message_handler)
            
            # Start listener thread
            self.running = True
            self.thread = threading.Thread(target=self._run, daemon=True)
            self.thread.start()
            
            print(f"LCM listener started on channel: {self.channel}")
            return True
            
        except Exception as e:
            print(f"Error starting LCM listener: {e}")
            self.running = False
            return False
    
    def stop(self):
        """Stop the LCM listener thread."""
        if not self.running:
            return
        
        print("Stopping LCM listener...")
        self.running = False
        
        if self.thread:
            self.thread.join(timeout=2.0)
        
        self.lc = None
        print("LCM listener stopped.")
    
    def get_frame(self, timeout: float = 0.1) -> Optional[LidarFrame]:
        """
        Get next frame from queue (non-blocking with timeout).
        
        Args:
            timeout: Maximum time to wait for frame (seconds)
            
        Returns:
            LidarFrame or None if queue is empty
        """
        try:
            return self.frame_queue.get(timeout=timeout)
        except queue.Empty:
            return None
    
    def clear_queue(self):
        """Clear all pending frames from queue."""
        while not self.frame_queue.empty():
            try:
                self.frame_queue.get_nowait()
            except queue.Empty:
                break
    
    def get_stats(self) -> Dict[str, Any]:
        """
        Get listener statistics.
        
        Returns:
            Dictionary with statistics
        """
        return {
            'frames_received': self.frames_received,
            'frames_dropped': self.frames_dropped,
            'queue_size': self.frame_queue.qsize(),
            'last_timestamp': self.last_timestamp,
            'running': self.running
        }
    
    def _run(self):
        """Main listener loop (runs in background thread)."""
        print("LCM listener thread started.")
        
        while self.running:
            try:
                # Handle LCM messages (blocking call)
                self.lc.handle()
                    
            except Exception as e:
                if self.running:
                    print(f"Error in LCM listener: {e}")
                break
        
        print("LCM listener thread stopped.")
    
    def _message_handler(self, channel: str, data: bytes):
        """
        LCM message handler callback.
        
        Args:
            channel: Channel name
            data: Raw message data
        """
        try:
            # Debug: Print when message received
            print(f"Received LCM message on {channel}: {len(data)} bytes")
            
            # Decode message
            frame = self.message_decoder(data)
            
            if frame is None:
                print("Warning: Decoder returned None")
                return
            
            print(f"Decoded frame: {len(frame.points)} points")
            
            # Update statistics
            self.frames_received += 1
            self.last_timestamp = frame.timestamp
            
            # Push to queue (drop oldest if full)
            try:
                self.frame_queue.put_nowait(frame)
                print(f"Frame queued. Queue size: {self.frame_queue.qsize()}")
            except queue.Full:
                # Drop oldest frame and try again
                try:
                    self.frame_queue.get_nowait()
                    self.frame_queue.put_nowait(frame)
                    self.frames_dropped += 1
                except:
                    pass
                    
        except Exception as e:
            print(f"Error decoding LCM message: {e}")
            import traceback
            traceback.print_exc()
    
    def _default_decoder(self, data: bytes) -> Optional[LidarFrame]:
        """
        Default message decoder - decodes LCM lidar_frame_t message.
        
        Args:
            data: Raw LCM message data
            
        Returns:
            LidarFrame or None if decoding fails
        """
        try:
            # Decode LCM message
            msg = lidar_frame_t.decode(data)
            
            # Extract points from fixed-size array (only use num_points entries)
            points = np.zeros((msg.num_points, 2), dtype=np.float32)
            for i in range(msg.num_points):
                points[i, 0] = msg.points[i].x
                points[i, 1] = msg.points[i].y
            
            print(f"Decoded LCM message: {msg.num_points} points from device {msg.device_id}")
            
            # Create LidarFrame
            frame = LidarFrame(
                timestamp=msg.timestamp_us,
                points=points,
                ranges=None,  # Not available in processed format
                angles=None   # Not available in processed format
            )
            
            return frame
            
        except Exception as e:
            print(f"Error decoding LCM message: {e}")
            import traceback
            traceback.print_exc()
            return None
    
    @staticmethod
    def _polar_to_cartesian(ranges: np.ndarray, angles: np.ndarray) -> np.ndarray:
        """
        Convert polar coordinates to Cartesian.
        
        Args:
            ranges: Array of distances
            angles: Array of angles (radians)
            
        Returns:
            Nx2 array of (x, y) points
        """
        x = ranges * np.cos(angles)
        y = ranges * np.sin(angles)
        return np.column_stack((x, y))


class SimulatedListener:
    """
    Simulated listener for testing without LCM.
    Generates synthetic data at a controlled rate.
    """
    
    def __init__(
        self,
        channel: str = "SIMULATED",
        frame_rate: float = 10.0
    ):
        """
        Args:
            channel: Channel name (for compatibility)
            frame_rate: Frames per second to generate
        """
        self.channel = channel
        self.frame_rate = frame_rate
        self.frame_queue = queue.Queue(maxsize=100)
        
        self.running = False
        self.thread: Optional[threading.Thread] = None
        
        # Statistics
        self.frames_received = 0
        self.frames_dropped = 0
        self.last_timestamp = 0
        
        # Import simulator
        from simulated_lcm import SimulatedLCM
        self.simulator = SimulatedLCM(num_points=360, scan_rate=frame_rate)
    
    def start(self) -> bool:
        """Start the simulated listener."""
        if self.running:
            return False
        
        self.running = True
        self.thread = threading.Thread(target=self._run, daemon=True)
        self.thread.start()
        
        print(f"Simulated listener started (channel: {self.channel}, rate: {self.frame_rate} Hz)")
        return True
    
    def stop(self):
        """Stop the simulated listener."""
        self.running = False
        if self.thread:
            self.thread.join(timeout=2.0)
        print("Simulated listener stopped.")
    
    def get_frame(self, timeout: float = 0.1) -> Optional[LidarFrame]:
        """Get next frame from queue."""
        try:
            return self.frame_queue.get(timeout=timeout)
        except queue.Empty:
            return None
    
    def clear_queue(self):
        """Clear queue."""
        while not self.frame_queue.empty():
            try:
                self.frame_queue.get_nowait()
            except queue.Empty:
                break
    
    def get_stats(self) -> Dict[str, Any]:
        """Get statistics."""
        return {
            'frames_received': self.frames_received,
            'frames_dropped': self.frames_dropped,
            'queue_size': self.frame_queue.qsize(),
            'last_timestamp': self.last_timestamp,
            'running': self.running
        }
    
    def _run(self):
        """Generator loop."""
        interval = 1.0 / self.frame_rate
        
        while self.running:
            start_time = time.time()
            
            # Generate scan
            scan = self.simulator.generate_scan()
            
            # Convert to Cartesian
            points = np.column_stack((
                scan.ranges * np.cos(scan.angles),
                scan.ranges * np.sin(scan.angles)
            ))
            
            # Create frame
            frame = LidarFrame(
                timestamp=scan.timestamp,
                points=points,
                ranges=scan.ranges,
                angles=scan.angles
            )
            
            # Push to queue
            try:
                self.frame_queue.put_nowait(frame)
                self.frames_received += 1
                self.last_timestamp = frame.timestamp
            except queue.Full:
                try:
                    self.frame_queue.get_nowait()
                    self.frame_queue.put_nowait(frame)
                    self.frames_dropped += 1
                except:
                    pass
            
            # Maintain rate
            elapsed = time.time() - start_time
            sleep_time = max(0, interval - elapsed)
            time.sleep(sleep_time)
