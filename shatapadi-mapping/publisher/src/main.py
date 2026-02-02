"""
Main entry point for Shatapadi LiDAR Publisher.
Coordinates all components and manages application lifecycle.
"""

import sys
import signal
import argparse
import logging
import threading
import time
from pathlib import Path
from typing import Optional

from utils import load_config, setup_logging, Statistics
from simulated_lidar import SimulatedLidar
from lidar_driver import LidarDriver
from scan_processor import ScanProcessor
from queue_manager import QueueManager, OverflowPolicy
from lcm_publisher import LCMPublisher


logger = None  # Will be initialized after argument parsing


class LidarPublisherApp:
    """
    Main application that coordinates LiDAR reading, processing, and publishing.
    """
    
    def __init__(self, config: dict, simulate: bool = False):
        """
        Args:
            config: Configuration dictionary
            simulate: Use simulated LiDAR
        """
        self.config = config
        self.simulate = simulate
        
        # Components
        self.lidar = None
        self.processor = None
        self.queue = None
        self.publisher = None
        
        # Threads
        self.reader_thread = None
        self.publisher_thread = None
        
        # State
        self.running = False
        self.shutdown_event = threading.Event()
        
        # Statistics
        self.scan_stats = Statistics(window_size=30)
        self.last_stats_log_time = 0.0
        self.stats_log_interval = config['logging']['log_scan_stats_interval']
        
        logger.info("Application initialized")
    
    def initialize(self):
        """Initialize all components."""
        logger.info("Initializing components...")
        
        # Initialize LiDAR (simulated or hardware)
        if self.simulate:
            self.lidar = SimulatedLidar(
                scan_rate_hz=self.config['scanning']['scan_rate_hz'],
                num_points=360,
                min_distance=self.config['scanning']['min_distance_m'],
                max_distance=self.config['scanning']['max_distance_m']
            )
        else:
            self.lidar = LidarDriver(
                port=self.config['device']['port'],
                baudrate=self.config['device']['baudrate'],
                auto_detect=self.config['device']['auto_detect']
            )
        
        # Initialize scan processor
        self.processor = ScanProcessor(
            min_distance=self.config['scanning']['min_distance_m'],
            max_distance=self.config['scanning']['max_distance_m'],
            calibration_offset_x=self.config['processing']['calibration_offset_x'],
            calibration_offset_y=self.config['processing']['calibration_offset_y'],
            calibration_rotation_deg=self.config['processing']['calibration_rotation_deg'],
            downsample_factor=self.config['processing']['downsample_factor']
        )
        
        # Initialize queue
        overflow_policy = (
            OverflowPolicy.DROP_OLDEST
            if self.config['queue']['overflow_policy'] == 'drop_oldest'
            else OverflowPolicy.DROP_LATEST
        )
        self.queue = QueueManager(
            max_size=self.config['queue']['max_size'],
            overflow_policy=overflow_policy
        )
        
        # Initialize LCM publisher
        self.publisher = LCMPublisher(
            channel=self.config['publishing']['lcm_channel'],
            device_id=self.config['device']['device_id'],
            compress=self.config['publishing']['compress'],
            compression_level=self.config['publishing']['compression_level'],
            max_rate_hz=self.config['publishing']['publish_rate_hz'],
            lcm_url=self.config['network']['lcm_url']
        )
        
        logger.info("Components initialized successfully")
    
    def start(self):
        """Start the application."""
        if self.running:
            logger.warning("Application already running")
            return
        
        logger.info("Starting application...")
        
        # Start LiDAR
        if not self.lidar.start():
            logger.error("Failed to start LiDAR")
            return
        
        self.running = True
        
        # Start reader thread
        self.reader_thread = threading.Thread(
            target=self._reader_loop,
            name="ReaderThread",
            daemon=True
        )
        self.reader_thread.start()
        
        # Start publisher thread
        self.publisher_thread = threading.Thread(
            target=self._publisher_loop,
            name="PublisherThread",
            daemon=True
        )
        self.publisher_thread.start()
        
        logger.info("Application started successfully")
        logger.info("Press Ctrl+C to stop")
    
    def _reader_loop(self):
        """Reader thread: reads scans from LiDAR and processes them."""
        logger.info("Reader thread started")
        
        try:
            for scan in self.lidar.read_scans():
                if not self.running:
                    break
                
                # Process scan
                processed = self.processor.process(scan)
                
                # Enqueue for publishing
                success = self.queue.put(processed, timeout=0)
                
                if not success:
                    logger.debug(f"Failed to enqueue scan {scan.scan_id}")
                
                # Update statistics
                current_time = time.time()
                self.scan_stats.add(current_time)
                
                # Log statistics periodically
                if (current_time - self.last_stats_log_time) >= self.stats_log_interval:
                    self._log_statistics()
                    self.last_stats_log_time = current_time
        
        except Exception as e:
            logger.error(f"Reader thread error: {e}", exc_info=True)
        
        finally:
            logger.info("Reader thread stopped")
    
    def _publisher_loop(self):
        """Publisher thread: publishes processed scans from queue."""
        logger.info("Publisher thread started")
        
        try:
            while self.running:
                # Get processed scan from queue
                processed = self.queue.get(timeout=0.1)
                
                if processed is None:
                    continue
                
                # Calculate scan rate
                scan_rate = self.scan_stats.get_rate()
                
                # Publish
                self.publisher.publish(processed, scan_rate_hz=scan_rate)
        
        except Exception as e:
            logger.error(f"Publisher thread error: {e}", exc_info=True)
        
        finally:
            logger.info("Publisher thread stopped")
    
    def _log_statistics(self):
        """Log application statistics."""
        scan_rate = self.scan_stats.get_rate()
        processor_stats = self.processor.get_statistics()
        queue_stats = self.queue.get_statistics()
        publisher_stats = self.publisher.get_statistics()
        
        logger.info(
            f"Stats: scan_rate={scan_rate:.1f}Hz, "
            f"points_per_scan={processor_stats['avg_points_per_scan']:.0f}, "
            f"queue={queue_stats['current_size']}/{queue_stats['max_size']}, "
            f"dropped={queue_stats['total_dropped']}, "
            f"published={publisher_stats['frames_sent']}, "
            f"bytes_sent={publisher_stats['bytes_sent']}"
        )
    
    def stop(self):
        """Stop the application."""
        if not self.running:
            return
        
        logger.info("Stopping application...")
        
        self.running = False
        self.shutdown_event.set()
        
        # Wait for threads
        if self.reader_thread and self.reader_thread.is_alive():
            self.reader_thread.join(timeout=2.0)
        
        if self.publisher_thread and self.publisher_thread.is_alive():
            self.publisher_thread.join(timeout=2.0)
        
        # Stop components
        if self.lidar:
            self.lidar.stop()
        
        if self.publisher:
            self.publisher.close()
        
        # Final statistics
        self._log_statistics()
        
        logger.info("Application stopped")
    
    def run(self):
        """Run the application (blocking)."""
        # Setup signal handlers
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)
        
        # Start
        self.start()
        
        # Wait for shutdown
        try:
            self.shutdown_event.wait()
        except KeyboardInterrupt:
            pass
        
        # Stop
        self.stop()
    
    def _signal_handler(self, signum, frame):
        """Handle shutdown signals."""
        logger.info(f"Received signal {signum}, shutting down...")
        self.shutdown_event.set()


def main():
    """Command-line interface."""
    parser = argparse.ArgumentParser(
        description="Shatapadi LiDAR Publisher - Publish LiDAR scans over LCM",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter
    )
    
    parser.add_argument(
        "--simulate",
        action="store_true",
        help="Use simulated LiDAR data instead of hardware"
    )
    
    parser.add_argument(
        "--config",
        type=str,
        default=None,
        help="Configuration file path (TOML format)"
    )
    
    parser.add_argument(
        "--device",
        type=str,
        default=None,
        help="Serial device path (e.g., /dev/ttyUSB0)"
    )
    
    parser.add_argument(
        "--baud",
        type=int,
        default=None,
        help="Baud rate (115200 for RPLiDAR A2/A3)"
    )
    
    parser.add_argument(
        "--publish-rate",
        type=float,
        default=None,
        help="Maximum publish rate in Hz"
    )
    
    parser.add_argument(
        "--compress",
        action="store_true",
        help="Enable zlib compression"
    )
    
    parser.add_argument(
        "--channel",
        type=str,
        default=None,
        help="LCM channel name"
    )
    
    parser.add_argument(
        "--queue-size",
        type=int,
        default=None,
        help="Queue size for buffering scans"
    )
    
    parser.add_argument(
        "--log-level",
        type=str,
        default="INFO",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        help="Logging level"
    )
    
    parser.add_argument(
        "--log-file",
        type=str,
        default=None,
        help="Log file path (default: stdout only)"
    )
    
    args = parser.parse_args()
    
    # Load configuration
    config = load_config(args.config)
    
    # Override config with command-line arguments
    if args.device:
        config['device']['port'] = args.device
    if args.baud:
        config['device']['baudrate'] = args.baud
    if args.publish_rate:
        config['publishing']['publish_rate_hz'] = args.publish_rate
    if args.compress:
        config['publishing']['compress'] = True
    if args.channel:
        config['publishing']['lcm_channel'] = args.channel
    if args.queue_size:
        config['queue']['max_size'] = args.queue_size
    if args.log_file:
        config['logging']['log_file'] = args.log_file
    
    # Setup logging
    global logger
    setup_logging(args.log_level, config['logging']['log_file'])
    logger = logging.getLogger(__name__)
    
    # Print banner
    print("=" * 70)
    print("Shatapadi LiDAR Publisher")
    print("=" * 70)
    print(f"Mode: {'SIMULATION' if args.simulate else 'HARDWARE'}")
    if not args.simulate:
        print(f"Device: {config['device']['port']} @ {config['device']['baudrate']} baud")
    print(f"LCM Channel: {config['publishing']['lcm_channel']}")
    print(f"Publish Rate: {config['publishing']['publish_rate_hz']} Hz")
    print(f"Compression: {'ENABLED' if config['publishing']['compress'] else 'DISABLED'}")
    print(f"Queue Size: {config['queue']['max_size']}")
    print("=" * 70)
    print()
    
    # Create and run application
    app = LidarPublisherApp(config, simulate=args.simulate)
    
    try:
        app.initialize()
        app.run()
    except Exception as e:
        logger.error(f"Fatal error: {e}", exc_info=True)
        return 1
    
    return 0


if __name__ == "__main__":
    sys.exit(main())
