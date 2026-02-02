"""
3D renderer using OpenGL for point cloud visualization.
Supports rotation, pan, and zoom with mouse.
"""

import numpy as np
from OpenGL.GL import *
from OpenGL.GLU import *
from PySide6.QtOpenGLWidgets import QOpenGLWidget
from PySide6.QtCore import Qt, QPoint
from typing import Optional


class Renderer3D(QOpenGLWidget):
    """
    OpenGL-based 3D point cloud viewer.
    Supports mouse-controlled rotation, pan, and zoom.
    """
    
    def __init__(self, parent=None):
        """
        Args:
            parent: Parent widget (optional)
        """
        super().__init__(parent)
        
        # Point cloud data
        self.points: Optional[np.ndarray] = None
        self.point_colors: Optional[np.ndarray] = None
        
        # Camera parameters - start closer for better initial view
        self.camera_distance = 15.0
        self.camera_rotation_x = 45.0
        self.camera_rotation_z = 45.0
        self.camera_pan_x = 0.0
        self.camera_pan_y = 0.0
        
        # Mouse interaction state
        self.last_mouse_pos: Optional[QPoint] = None
        self.mouse_button = None
        
        # Rendering options - increased point size for better visibility
        self.point_size = 3.0
        self.show_grid = True
        self.show_axes = True
        
        # VBO for efficient rendering
        self.vbo_id = None
        self.color_vbo_id = None
        self.num_points = 0
        
    def initializeGL(self):
        """Initialize OpenGL context."""
        # Set clear color (background)
        glClearColor(0.1, 0.1, 0.1, 1.0)
        
        # Enable depth testing
        glEnable(GL_DEPTH_TEST)
        glDepthFunc(GL_LESS)
        
        # Enable point smoothing
        glEnable(GL_POINT_SMOOTH)
        glHint(GL_POINT_SMOOTH_HINT, GL_NICEST)
        
        # Enable blending for transparency
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
        
        # Set point size
        glPointSize(self.point_size)
        
        print("OpenGL initialized.")
        print(f"OpenGL Version: {glGetString(GL_VERSION).decode()}")
        print(f"Renderer: {glGetString(GL_RENDERER).decode()}")
    
    def resizeGL(self, w: int, h: int):
        """Handle window resize."""
        glViewport(0, 0, w, h)
        
        # Set up projection matrix
        glMatrixMode(GL_PROJECTION)
        glLoadIdentity()
        
        aspect = w / h if h > 0 else 1.0
        gluPerspective(45.0, aspect, 0.1, 1000.0)
        
        glMatrixMode(GL_MODELVIEW)
    
    def paintGL(self):
        """Render the scene."""
        # Clear buffers
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
        
        # Reset modelview matrix
        glMatrixMode(GL_MODELVIEW)
        glLoadIdentity()
        
        # Set up camera
        glTranslatef(self.camera_pan_x, self.camera_pan_y, -self.camera_distance)
        glRotatef(self.camera_rotation_x, 1, 0, 0)
        glRotatef(self.camera_rotation_z, 0, 0, 1)
        
        # Draw coordinate axes
        if self.show_axes:
            self._draw_axes()
        
        # Draw grid
        if self.show_grid:
            self._draw_grid()
        
        # Draw point cloud
        if self.points is not None and self.num_points > 0:
            self._draw_points()
    
    def update_points(self, points: np.ndarray, colors: Optional[np.ndarray] = None):
        """
        Update point cloud data.
        
        Args:
            points: Nx3 array of (x, y, z) points
            colors: Optional Nx3 array of RGB colors (0-1 range)
        """
        if points.shape[0] == 0:
            self.points = None
            self.num_points = 0
            self.update()
            return
        
        # Ensure 3D points
        if points.shape[1] == 2:
            # Add z=0 for 2D points
            points_3d = np.column_stack((points, np.zeros(points.shape[0])))
        else:
            points_3d = points
        
        self.points = points_3d.astype(np.float32)
        self.num_points = points_3d.shape[0]
        
        # Set colors
        if colors is not None:
            self.point_colors = colors.astype(np.float32)
        else:
            # Default: white points
            self.point_colors = np.ones((self.num_points, 3), dtype=np.float32)
        
        # Update VBO
        self._update_vbo()
        
        # Trigger redraw
        self.update()
    
    def clear(self):
        """Clear point cloud."""
        self.points = None
        self.point_colors = None
        self.num_points = 0
        self.update()
    
    def reset_camera(self):
        """Reset camera to default position."""
        self.camera_distance = 15.0
        self.camera_rotation_x = 45.0
        self.camera_rotation_z = 45.0
        self.camera_pan_x = 0.0
        self.camera_pan_y = 0.0
        self.update()
    
    def mousePressEvent(self, event):
        """Handle mouse press."""
        self.last_mouse_pos = event.pos()
        self.mouse_button = event.button()
    
    def mouseMoveEvent(self, event):
        """Handle mouse move (rotate or pan)."""
        if self.last_mouse_pos is None:
            return
        
        dx = event.pos().x() - self.last_mouse_pos.x()
        dy = event.pos().y() - self.last_mouse_pos.y()
        
        if self.mouse_button == Qt.MouseButton.LeftButton:
            # Rotate
            self.camera_rotation_z += dx * 0.5
            self.camera_rotation_x += dy * 0.5
            
            # Clamp rotation_x
            self.camera_rotation_x = max(-89, min(89, self.camera_rotation_x))
            
        elif self.mouse_button == Qt.MouseButton.RightButton:
            # Pan
            self.camera_pan_x += dx * 0.05
            self.camera_pan_y -= dy * 0.05
        
        self.last_mouse_pos = event.pos()
        self.update()
    
    def mouseReleaseEvent(self, event):
        """Handle mouse release."""
        self.last_mouse_pos = None
        self.mouse_button = None
    
    def wheelEvent(self, event):
        """Handle mouse wheel (zoom)."""
        delta = event.angleDelta().y()
        
        # Zoom in/out - increased sensitivity for faster zooming
        zoom_factor = 1.2 if delta > 0 else 0.83
        self.camera_distance *= zoom_factor
        
        # Clamp distance - allow much closer zoom (0.5m minimum)
        self.camera_distance = max(0.5, min(200, self.camera_distance))
        
        self.update()
    
    def _draw_points(self):
        """Draw point cloud using VBO."""
        if self.points is None or self.num_points == 0:
            return
        
        glPointSize(self.point_size)
        
        # Draw points
        glEnableClientState(GL_VERTEX_ARRAY)
        glEnableClientState(GL_COLOR_ARRAY)
        
        glVertexPointer(3, GL_FLOAT, 0, self.points)
        glColorPointer(3, GL_FLOAT, 0, self.point_colors)
        
        glDrawArrays(GL_POINTS, 0, self.num_points)
        
        glDisableClientState(GL_COLOR_ARRAY)
        glDisableClientState(GL_VERTEX_ARRAY)
    
    def _draw_axes(self):
        """Draw XYZ coordinate axes."""
        glLineWidth(2.0)
        glBegin(GL_LINES)
        
        # X axis (red)
        glColor3f(1.0, 0.0, 0.0)
        glVertex3f(0, 0, 0)
        glVertex3f(5, 0, 0)
        
        # Y axis (green)
        glColor3f(0.0, 1.0, 0.0)
        glVertex3f(0, 0, 0)
        glVertex3f(0, 5, 0)
        
        # Z axis (blue)
        glColor3f(0.0, 0.0, 1.0)
        glVertex3f(0, 0, 0)
        glVertex3f(0, 0, 5)
        
        glEnd()
        glLineWidth(1.0)
    
    def _draw_grid(self):
        """Draw ground grid."""
        grid_size = 50
        grid_spacing = 5
        
        glColor3f(0.3, 0.3, 0.3)
        glLineWidth(1.0)
        glBegin(GL_LINES)
        
        # Grid lines
        for i in range(-grid_size, grid_size + 1, grid_spacing):
            # Lines parallel to X axis
            glVertex3f(-grid_size, i, 0)
            glVertex3f(grid_size, i, 0)
            
            # Lines parallel to Y axis
            glVertex3f(i, -grid_size, 0)
            glVertex3f(i, grid_size, 0)
        
        glEnd()
    
    def _update_vbo(self):
        """Update vertex buffer object (for future optimization)."""
        # VBO implementation can be added here for better performance
        # For now, using direct rendering
        pass
    
    def set_point_size(self, size: float):
        """
        Set point rendering size.
        
        Args:
            size: Point size in pixels
        """
        self.point_size = size
        self.update()
    
    def toggle_grid(self):
        """Toggle grid visibility."""
        self.show_grid = not self.show_grid
        self.update()
    
    def toggle_axes(self):
        """Toggle axes visibility."""
        self.show_axes = not self.show_axes
        self.update()
    
    def get_camera_info(self) -> dict:
        """Get current camera parameters."""
        return {
            'distance': self.camera_distance,
            'rotation_x': self.camera_rotation_x,
            'rotation_z': self.camera_rotation_z,
            'pan_x': self.camera_pan_x,
            'pan_y': self.camera_pan_y
        }
