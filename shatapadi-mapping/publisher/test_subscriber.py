"""
Test LCM subscriber to verify publisher is working.
Subscribes to LIDAR_FRAME channel and prints statistics.
"""

import sys
import time
import signal
from typing import Optional

# Try to import LCM
try:
    import lcm
    LCM_AVAILABLE = True
except ImportError:
    print("ERROR: python-lcm not installed")
    print("Install with: pip install python-lcm")
    sys.exit(1)

# Import decoder from publisher
sys.path.insert(0, '../src')
from lcm_publisher import decode_frame


class FrameStats:
    """Track frame statistics."""
    
    def __init__(self):
        self.total_frames = 0
        self.total_points = 0
        self.last_scan_id = -1
        self.missed_frames = 0
        self.start_time = time.time()
        self.last_print_time = 0
    
    def update(self, scan_id: int, num_points: int):
        """Update statistics with new frame."""
        self.total_frames += 1
        self.total_points += num_points
        
        # Check for missed frames
        if self.last_scan_id >= 0:
            expected_id = self.last_scan_id + 1
            if scan_id != expected_id:
                missed = scan_id - expected_id
                self.missed_frames += missed
                print(f"WARNING: Missed {missed} frames (expected {expected_id}, got {scan_id})")
        
        self.last_scan_id = scan_id
    
    def print_stats(self, force: bool = False):
        """Print statistics (throttled to once per second)."""
        current_time = time.time()
        
        if force or (current_time - self.last_print_time) >= 1.0:
            elapsed = current_time - self.start_time
            fps = self.total_frames / elapsed if elapsed > 0 else 0
            avg_points = self.total_points / self.total_frames if self.total_frames > 0 else 0
            
            print(
                f"Frames: {self.total_frames}, "
                f"FPS: {fps:.1f}, "
                f"Avg points/frame: {avg_points:.0f}, "
                f"Missed: {self.missed_frames}"
            )
            
            self.last_print_time = current_time


class TestSubscriber:
    """LCM subscriber for testing."""
    
    def __init__(self, channel: str = "LIDAR_FRAME"):
        """
        Args:
            channel: LCM channel to subscribe to
        """
        self.channel = channel
        self.lc = None
        self.stats = FrameStats()
        self.running = False
        
        print(f"Initializing subscriber on channel: {channel}")
    
    def start(self):
        """Start subscriber."""
        try:
            self.lc = lcm.LCM()
            self.lc.subscribe(self.channel, self._message_handler)
            self.running = True
            
            print(f"Subscribed to {self.channel}")
            print("Waiting for messages... (Ctrl+C to stop)")
            print()
            
        except Exception as e:
            print(f"ERROR: Failed to start subscriber: {e}")
            return False
        
        return True
    
    def _message_handler(self, channel: str, data: bytes):
        """
        Handle incoming LCM message.
        
        Args:
            channel: Channel name
            data: Message bytes
        """
        try:
            # Decode frame
            scan = decode_frame(data)
            
            if scan is None:
                print("ERROR: Failed to decode frame")
                return
            
            # Update statistics
            self.stats.update(scan.scan_id, scan.num_points)
            
            # Print frame info (first frame only)
            if self.stats.total_frames == 1:
                print(f"First frame received:")
                print(f"  Scan ID: {scan.scan_id}")
                print(f"  Points: {scan.num_points}")
                print(f"  Timestamp: {scan.timestamp_us}")
                print()
            
            # Print statistics
            self.stats.print_stats()
        
        except Exception as e:
            print(f"ERROR: Message handler failed: {e}")
    
    def run(self):
        """Run subscriber (blocking)."""
        if not self.start():
            return
        
        try:
            while self.running:
                # Handle LCM messages (timeout 1 second)
                self.lc.handle_timeout(1000)
        
        except KeyboardInterrupt:
            print("\nShutting down...")
        
        finally:
            self.stats.print_stats(force=True)
            print("\nFinal statistics:")
            print(f"  Total frames: {self.stats.total_frames}")
            print(f"  Total points: {self.stats.total_points}")
            print(f"  Missed frames: {self.stats.missed_frames}")
            
            elapsed = time.time() - self.stats.start_time
            print(f"  Runtime: {elapsed:.1f}s")
            print(f"  Average FPS: {self.stats.total_frames / elapsed:.2f}")
    
    def stop(self):
        """Stop subscriber."""
        self.running = False


def main():
    """Main function."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Test LCM Subscriber for LiDAR Publisher")
    parser.add_argument(
        "--channel",
        type=str,
        default="LIDAR_FRAME",
        help="LCM channel to subscribe to"
    )
    
    args = parser.parse_args()
    
    # Create and run subscriber
    subscriber = TestSubscriber(channel=args.channel)
    
    # Setup signal handler
    def signal_handler(sig, frame):
        subscriber.stop()
    
    signal.signal(signal.SIGINT, signal_handler)
    
    # Run
    subscriber.run()
    
    return 0


if __name__ == "__main__":
    sys.exit(main())
