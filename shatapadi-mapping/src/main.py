"""
Main entry point for Shatapadi LiDAR Mapping Application.
Initializes GUI, LCM listener, and manages application lifecycle.
"""

import sys
import argparse
import time
import numpy as np
from pathlib import Path
from typing import Optional

from PySide6.QtWidgets import QApplication

# Import application modules
from gui_main import MainGUI
from renderer_2d import Renderer2D
from renderer_3d import Renderer3D
from map_builder import MapBuilder, ReplayController
from lcm_listener import LCMListener, SimulatedListener, LidarFrame
from gps_listener import GPSListener
from gps_stats_widget import GPSStatsWidget
from utils import timestamp_to_datetime


class MappingApplication:
    """
    Main application controller.
    Coordinates GUI, data ingestion, and map building.
    """
    
    def __init__(
        self,
        use_simulation: bool = False,
        lcm_channel: str = "LIDAR_FRAME",
        update_rate: float = 30.0,
        map_size: float = 50.0,
        resolution: float = 0.1,
        buffer_size: int = 100
    ):
        """
        Args:
            use_simulation: Use simulated data instead of LCM
            lcm_channel: LCM channel name
            update_rate: GUI update rate (Hz)
            map_size: Map extent (meters)
            resolution: Grid resolution (meters)
            buffer_size: Number of frames to buffer
        """
        self.use_simulation = use_simulation
        self.lcm_channel = lcm_channel
        self.update_rate = update_rate
        
        # Create map builder
        self.map_builder = MapBuilder(
            map_size=map_size,
            resolution=resolution,
            buffer_size=buffer_size
        )
        
        # Create replay controller
        self.replay_controller = ReplayController(self.map_builder)
        
        # Create LCM listener
        if use_simulation:
            print("Starting in SIMULATION mode...")
            self.listener = SimulatedListener(
                channel=lcm_channel,
                frame_rate=10.0
            )
        else:
            print("Starting with LCM listener...")
            self.listener = LCMListener(
                channel=lcm_channel,
                queue_size=100
            )
        
        # GUI components (initialized later)
        self.app: Optional[QApplication] = None
        self.gui: Optional[MainGUI] = None
        self.renderer_2d: Optional[Renderer2D] = None
        self.renderer_3d: Optional[Renderer3D] = None
        self.gps_listener: Optional[GPSListener] = None
        self.gps_widget: Optional[GPSStatsWidget] = None
        
        # State
        self.running = False
        self.is_live = True
        self.last_update_time = 0.0
        self.frame_times = []
        
    def initialize_gui(self):
        """Initialize Qt application and GUI."""
        # Create Qt application
        self.app = QApplication(sys.argv)
        
        # Create renderers
        self.renderer_2d = Renderer2D(map_size=self.map_builder.map_size)
        self.renderer_3d = Renderer3D()
        
        # Create GPS widget
        self.gps_widget = GPSStatsWidget()
        
        # Create main window
        self.gui = MainGUI(
            renderer_2d=self.renderer_2d,
            renderer_3d=self.renderer_3d,
            gps_widget=self.gps_widget,
            update_callback=self.update
        )
        
        # Connect GUI callbacks
        self.gui.on_live_toggled = self.on_live_toggled
        self.gui.on_replay_toggled = self.on_replay_toggled
        self.gui.on_replay_step = self.on_replay_step
        self.gui.on_clear_map = self.on_clear_map
        self.gui.on_export_map = self.on_export_map
        self.gui.on_transform_changed = self.on_transform_changed
        self.gui.on_close = self.on_close
        
        # Show window
        self.gui.show()
        
        print("GUI initialized.")
    
    def start(self):
        """Start the application."""
        # Start LiDAR listener
        success = self.listener.start()
        if not success and not self.use_simulation:
            print("Warning: LCM listener failed to start. No data will be received.")
        
        # Start GPS listener
        self.gps_listener = GPSListener()
        self.gps_listener.start()
        
        self.running = True
        
        # Initialize GUI
        self.initialize_gui()
        
        # Start Qt event loop
        return self.app.exec()
    
    def update(self):
        """
        Main update loop (called periodically by GUI timer).
        Processes incoming frames and updates visualization.
        """
        if not self.running:
            return
        
        current_time = time.time()
        
        # Update in live mode
        if self.is_live and not self.replay_controller.is_replay_active():
            # Get latest frame from listener
            frame = self.listener.get_frame(timeout=0.01)
            
            if frame is not None:
                print(f"Processing frame with {len(frame.points)} points")
                
                # Add to map
                points_added = self.map_builder.add_scan(
                    frame.points,
                    frame.timestamp,
                    apply_transform=True
                )
                
                print(f"Added {points_added} points to map")
                
                # Update current scan overlay
                self.renderer_2d.update_current_scan(frame.points)
                
                # Track frame timing
                self.frame_times.append(current_time)
                if len(self.frame_times) > 30:
                    self.frame_times.pop(0)
        
        # Update map visualization
        all_points = self.map_builder.get_all_points()
        self.renderer_2d.update_map(all_points)
        self.renderer_3d.update_points(all_points)
        
        # Update robot pose (using current transform)
        x, y, theta = self.map_builder.get_transform()
        self.renderer_2d.update_robot_pose(x, y, theta)
        
        # Update GPS data
        if self.gps_listener:
            gps_data = self.gps_listener.get_latest_gps()
            satellite_data = self.gps_listener.get_latest_satellites()
            gps_stats = self.gps_listener.get_statistics()
            
            if self.gps_widget:
                self.gps_widget.update_gps_data(gps_data)
                self.gps_widget.update_satellite_data(satellite_data)
                self.gps_widget.update_statistics(gps_stats)
        
        # Update statistics
        self._update_statistics()
        
        self.last_update_time = current_time
    
    def _update_statistics(self):
        """Update GUI statistics display."""
        # Calculate FPS
        fps = 0.0
        if len(self.frame_times) > 1:
            time_span = self.frame_times[-1] - self.frame_times[0]
            if time_span > 0:
                fps = len(self.frame_times) / time_span
        
        # Get map info
        info = self.map_builder.get_map_info()
        
        # Get replay position if active
        replay_pos = None
        if self.replay_controller.is_replay_active():
            replay_pos = self.replay_controller.get_replay_position()
        
        # Update GUI
        if self.gui:
            self.gui.update_stats(
                frame_count=info['frame_count'],
                point_count=info['total_points'],
                fps=fps,
                replay_pos=replay_pos
            )
    
    def on_live_toggled(self, is_live: bool):
        """Handle live mode toggle."""
        self.is_live = is_live
        print(f"Live mode: {'ON' if is_live else 'OFF'}")
    
    def on_replay_toggled(self, is_replay: bool):
        """Handle replay mode toggle."""
        if is_replay:
            self.replay_controller.enable_replay()
            print("Replay mode enabled")
        else:
            self.replay_controller.disable_replay()
            print("Replay mode disabled")
    
    def on_replay_step(self, direction: int):
        """
        Handle replay step.
        
        Args:
            direction: +1 for forward, -1 for backward
        """
        if direction > 0:
            frame = self.replay_controller.step_forward()
            if frame:
                print(f"Replay forward: frame {frame.frame_index}")
        else:
            frame = self.replay_controller.step_backward()
            if frame:
                print(f"Replay backward: frame {frame.frame_index}")
    
    def on_clear_map(self):
        """Handle clear map request."""
        self.map_builder.clear_map()
        self.renderer_2d.clear()
        self.renderer_3d.clear()
        self.frame_times.clear()
        print("Map cleared")
    
    def on_export_map(self, filepath: str) -> bool:
        """
        Handle map export request.
        
        Args:
            filepath: Output file path
            
        Returns:
            True if successful
        """
        print(f"Exporting map to {filepath}...")
        
        # Export with slight downsampling for efficiency
        success = self.map_builder.export_map(
            filepath,
            downsample=0.05  # 5cm voxels
        )
        
        return success
    
    def on_transform_changed(self, x: float, y: float, theta: float):
        """
        Handle transform parameter change.
        
        Args:
            x, y: Translation (meters)
            theta: Rotation (radians)
        """
        self.map_builder.set_transform(x, y, theta)
        print(f"Transform updated: x={x:.2f}, y={y:.2f}, θ={np.rad2deg(theta):.1f}°")
    
    def on_close(self):
        """Handle application close."""
        print("Shutting down...")
        self.running = False
        
        # Stop listener
        self.listener.stop()
        
        # Print final statistics
        stats = self.listener.get_stats()
        print(f"Final statistics:")
        print(f"  Frames received: {stats['frames_received']}")
        print(f"  Frames dropped: {stats['frames_dropped']}")
        
        info = self.map_builder.get_map_info()
        print(f"  Total points: {info['total_points']}")
        print(f"  Total frames: {info['frame_count']}")


def main():
    """Command-line interface."""
    parser = argparse.ArgumentParser(
        description="Shatapadi LiDAR Mapping Application",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter
    )
    
    parser.add_argument(
        "--simulate",
        action="store_true",
        help="Run with simulated LCM data"
    )
    
    parser.add_argument(
        "--channel",
        type=str,
        default="LIDAR_FRAME",
        help="LCM channel name"
    )
    
    parser.add_argument(
        "--rate",
        type=float,
        default=30.0,
        help="GUI update rate (Hz)"
    )
    
    parser.add_argument(
        "--buffer-size",
        type=int,
        default=100,
        help="Number of frames to buffer for replay"
    )
    
    parser.add_argument(
        "--map-size",
        type=float,
        default=50.0,
        help="Map size in meters (square)"
    )
    
    parser.add_argument(
        "--resolution",
        type=float,
        default=0.1,
        help="Map grid resolution in meters"
    )
    
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Enable verbose output"
    )
    
    args = parser.parse_args()
    
    # Print configuration
    print("=" * 60)
    print("Shatapadi LiDAR Mapping Application")
    print("=" * 60)
    print(f"Mode: {'SIMULATION' if args.simulate else 'LCM'}")
    if not args.simulate:
        print(f"LCM Channel: {args.channel}")
    print(f"Map Size: {args.map_size} m")
    print(f"Resolution: {args.resolution} m")
    print(f"Buffer Size: {args.buffer_size} frames")
    print(f"Update Rate: {args.rate} Hz")
    print("=" * 60)
    print("\nKeyboard Shortcuts:")
    print("  Space - Toggle Live/Pause")
    print("  R     - Toggle Replay Mode")
    print("  C     - Clear Map")
    print("  Q     - Quit")
    print("  1     - Switch to 2D View")
    print("  2     - Switch to 3D View")
    print("=" * 60)
    print()
    
    # Create and start application
    app = MappingApplication(
        use_simulation=args.simulate,
        lcm_channel=args.channel,
        update_rate=args.rate,
        map_size=args.map_size,
        resolution=args.resolution,
        buffer_size=args.buffer_size
    )
    
    return app.start()


if __name__ == "__main__":
    sys.exit(main())
