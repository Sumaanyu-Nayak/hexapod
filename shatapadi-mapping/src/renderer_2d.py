"""
2D renderer using pyqtgraph for fast visualization.
Top-down view with pan and zoom support.
"""

import numpy as np
import pyqtgraph as pg
from pyqtgraph.Qt import QtCore
from typing import Optional, Tuple


class Renderer2D:
    """
    Fast 2D renderer for LiDAR map visualization.
    Uses pyqtgraph's ScatterPlotItem for efficient rendering.
    """
    
    def __init__(
        self,
        map_size: float = 50.0,
        parent=None
    ):
        """
        Args:
            map_size: Map extent in meters
            parent: Parent widget (optional)
        """
        self.map_size = map_size
        
        # Create plot widget
        self.plot_widget = pg.PlotWidget(parent=parent)
        self.plot_widget.setBackground('w')
        self.plot_widget.setAspectLocked(True)
        
        # Configure plot
        self.plot_widget.setLabel('left', 'Y', units='m')
        self.plot_widget.setLabel('bottom', 'X', units='m')
        self.plot_widget.setTitle('2D Map View')
        
        # Set plot range
        half_size = map_size / 2
        self.plot_widget.setXRange(-half_size, half_size)
        self.plot_widget.setYRange(-half_size, half_size)
        
        # Enable mouse interaction
        self.plot_widget.setMouseEnabled(x=True, y=True)
        
        # Create scatter plot items - increased size for better visibility
        self.map_scatter = pg.ScatterPlotItem(
            size=4,
            pen=pg.mkPen(None),
            brush=pg.mkBrush(0, 0, 255, 120)  # Blue with transparency
        )
        self.plot_widget.addItem(self.map_scatter)
        
        # Current scan overlay (different color)
        self.current_scan_scatter = pg.ScatterPlotItem(
            size=5,
            pen=pg.mkPen(None),
            brush=pg.mkBrush(255, 0, 0, 180)  # Red
        )
        self.plot_widget.addItem(self.current_scan_scatter)
        
        # Grid lines
        self._add_grid_lines()
        
        # Origin marker
        self._add_origin_marker()
        
        # Robot position indicator (optional)
        self.robot_marker = None
        self._add_robot_marker()
        
    def _add_grid_lines(self):
        """Add grid lines to plot."""
        half_size = self.map_size / 2
        
        # Major grid (every 5 meters)
        for i in range(-int(half_size), int(half_size) + 1, 5):
            # Vertical line
            line = pg.InfiniteLine(
                pos=i,
                angle=90,
                pen=pg.mkPen(color=(200, 200, 200), width=1, style=QtCore.Qt.PenStyle.DashLine)
            )
            self.plot_widget.addItem(line)
            
            # Horizontal line
            line = pg.InfiniteLine(
                pos=i,
                angle=0,
                pen=pg.mkPen(color=(200, 200, 200), width=1, style=QtCore.Qt.PenStyle.DashLine)
            )
            self.plot_widget.addItem(line)
    
    def _add_origin_marker(self):
        """Add origin (0, 0) marker."""
        # Cross at origin
        origin_x = pg.PlotCurveItem(
            x=[-0.5, 0.5],
            y=[0, 0],
            pen=pg.mkPen(color=(0, 0, 0), width=2)
        )
        origin_y = pg.PlotCurveItem(
            x=[0, 0],
            y=[-0.5, 0.5],
            pen=pg.mkPen(color=(0, 0, 0), width=2)
        )
        self.plot_widget.addItem(origin_x)
        self.plot_widget.addItem(origin_y)
    
    def _add_robot_marker(self):
        """Add robot position marker."""
        # Triangle pointing forward
        triangle = np.array([
            [0.3, 0],
            [-0.2, 0.2],
            [-0.2, -0.2],
            [0.3, 0]
        ])
        
        self.robot_marker = pg.PlotCurveItem(
            x=triangle[:, 0],
            y=triangle[:, 1],
            pen=pg.mkPen(color=(0, 255, 0), width=2),
            brush=pg.mkBrush(0, 255, 0, 100)
        )
        self.plot_widget.addItem(self.robot_marker)
    
    def update_map(self, points: np.ndarray):
        """
        Update map visualization with all accumulated points.
        
        Args:
            points: Nx2 array of (x, y) points
        """
        if points.shape[0] == 0:
            self.map_scatter.setData(x=[], y=[])
            return
        
        self.map_scatter.setData(
            x=points[:, 0],
            y=points[:, 1]
        )
    
    def update_current_scan(self, points: Optional[np.ndarray] = None):
        """
        Update current scan overlay.
        
        Args:
            points: Nx2 array of current scan points, or None to clear
        """
        if points is None or points.shape[0] == 0:
            self.current_scan_scatter.setData(x=[], y=[])
            return
        
        self.current_scan_scatter.setData(
            x=points[:, 0],
            y=points[:, 1]
        )
    
    def update_robot_pose(self, x: float, y: float, theta: float):
        """
        Update robot position and orientation.
        
        Args:
            x: Robot x position (meters)
            y: Robot y position (meters)
            theta: Robot orientation (radians)
        """
        if self.robot_marker is None:
            return
        
        # Create rotation matrix
        cos_theta = np.cos(theta)
        sin_theta = np.sin(theta)
        
        # Base triangle shape
        triangle = np.array([
            [0.3, 0],
            [-0.2, 0.2],
            [-0.2, -0.2],
            [0.3, 0]
        ])
        
        # Rotate and translate
        rotated = triangle.copy()
        rotated[:, 0] = triangle[:, 0] * cos_theta - triangle[:, 1] * sin_theta
        rotated[:, 1] = triangle[:, 0] * sin_theta + triangle[:, 1] * cos_theta
        rotated[:, 0] += x
        rotated[:, 1] += y
        
        self.robot_marker.setData(
            x=rotated[:, 0],
            y=rotated[:, 1]
        )
    
    def clear(self):
        """Clear all visualization data."""
        self.map_scatter.setData(x=[], y=[])
        self.current_scan_scatter.setData(x=[], y=[])
        if self.robot_marker:
            self.update_robot_pose(0, 0, 0)
    
    def reset_view(self):
        """Reset view to default zoom/pan."""
        half_size = self.map_size / 2
        self.plot_widget.setXRange(-half_size, half_size)
        self.plot_widget.setYRange(-half_size, half_size)
    
    def get_widget(self):
        """Get the plot widget for embedding in GUI."""
        return self.plot_widget
    
    def set_point_size(self, size: int):
        """
        Set size of rendered points.
        
        Args:
            size: Point size in pixels
        """
        self.map_scatter.setSize(size)
    
    def set_map_color(self, r: int, g: int, b: int, alpha: int = 120):
        """
        Set color of map points.
        
        Args:
            r, g, b: RGB values (0-255)
            alpha: Transparency (0-255)
        """
        self.map_scatter.setBrush(pg.mkBrush(r, g, b, alpha))
    
    def set_scan_color(self, r: int, g: int, b: int, alpha: int = 180):
        """
        Set color of current scan points.
        
        Args:
            r, g, b: RGB values (0-255)
            alpha: Transparency (0-255)
        """
        self.current_scan_scatter.setBrush(pg.mkBrush(r, g, b, alpha))
    
    def export_image(self, filepath: str):
        """
        Export current view as image.
        
        Args:
            filepath: Output file path (PNG)
        """
        exporter = pg.exporters.ImageExporter(self.plot_widget.plotItem)
        exporter.export(filepath)
        print(f"Exported view to {filepath}")
