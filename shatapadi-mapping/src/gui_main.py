"""
Main GUI application using PySide6.
Provides controls, status display, and visualization panels.
"""

from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QLabel, QGroupBox, QSpinBox, QDoubleSpinBox,
    QTabWidget, QStatusBar, QFileDialog, QMessageBox
)
from PySide6.QtCore import QTimer, Qt
from typing import Optional, Callable
import numpy as np


class MainGUI(QMainWindow):
    """
    Main application window with controls and visualization.
    """
    
    def __init__(
        self,
        renderer_2d,
        renderer_3d,
        gps_widget=None,
        update_callback: Optional[Callable] = None
    ):
        """
        Args:
            renderer_2d: 2D renderer instance
            renderer_3d: 3D renderer instance
            gps_widget: GPS statistics widget
            update_callback: Callback for periodic updates
        """
        super().__init__()
        
        self.renderer_2d = renderer_2d
        self.renderer_3d = renderer_3d
        self.gps_widget = gps_widget
        self.update_callback = update_callback
        
        # Application state
        self.is_live = True
        self.is_replay = False
        
        # Initialize UI
        self.setWindowTitle("Shatapadi Stats")
        self.setGeometry(100, 100, 1400, 900)
        
        self._create_ui()
        self._setup_update_timer()
        
    def _create_ui(self):
        """Create UI components."""
        # Central widget
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # Main layout
        main_layout = QHBoxLayout(central_widget)
        
        # Left panel: Controls
        control_panel = self._create_control_panel()
        main_layout.addWidget(control_panel, stretch=0)
        
        # Right panel: Visualization tabs
        viz_tabs = self._create_visualization_tabs()
        main_layout.addWidget(viz_tabs, stretch=1)
        
        # Status bar
        self._create_status_bar()
    
    def _create_control_panel(self) -> QWidget:
        """Create control panel with buttons and settings."""
        panel = QWidget()
        panel.setMaximumWidth(300)
        layout = QVBoxLayout(panel)
        
        # === Playback Controls ===
        playback_group = QGroupBox("Playback Controls")
        playback_layout = QVBoxLayout()
        
        self.live_button = QPushButton("⏸ Pause")
        self.live_button.clicked.connect(self._toggle_live)
        playback_layout.addWidget(self.live_button)
        
        self.replay_button = QPushButton("📼 Enable Replay")
        self.replay_button.clicked.connect(self._toggle_replay)
        playback_layout.addWidget(self.replay_button)
        
        # Replay step buttons
        replay_controls = QHBoxLayout()
        self.step_back_button = QPushButton("◀ Back")
        self.step_back_button.clicked.connect(self._step_backward)
        self.step_back_button.setEnabled(False)
        replay_controls.addWidget(self.step_back_button)
        
        self.step_forward_button = QPushButton("Forward ▶")
        self.step_forward_button.clicked.connect(self._step_forward)
        self.step_forward_button.setEnabled(False)
        replay_controls.addWidget(self.step_forward_button)
        playback_layout.addLayout(replay_controls)
        
        self.replay_label = QLabel("Replay: 0 / 0")
        playback_layout.addWidget(self.replay_label)
        
        playback_group.setLayout(playback_layout)
        layout.addWidget(playback_group)
        
        # === Map Controls ===
        map_group = QGroupBox("Map Controls")
        map_layout = QVBoxLayout()
        
        self.clear_button = QPushButton("🗑 Clear Map")
        self.clear_button.clicked.connect(self._clear_map)
        map_layout.addWidget(self.clear_button)
        
        self.export_button = QPushButton("💾 Export PLY")
        self.export_button.clicked.connect(self._export_map)
        map_layout.addWidget(self.export_button)
        
        self.reset_view_button = QPushButton("🔄 Reset View")
        self.reset_view_button.clicked.connect(self._reset_view)
        map_layout.addWidget(self.reset_view_button)
        
        # Zoom controls
        zoom_layout = QHBoxLayout()
        self.zoom_in_button = QPushButton("🔍+ Zoom In")
        self.zoom_in_button.clicked.connect(self._zoom_in)
        zoom_layout.addWidget(self.zoom_in_button)
        
        self.zoom_out_button = QPushButton("🔍- Zoom Out")
        self.zoom_out_button.clicked.connect(self._zoom_out)
        zoom_layout.addWidget(self.zoom_out_button)
        map_layout.addLayout(zoom_layout)
        
        map_group.setLayout(map_layout)
        layout.addWidget(map_group)
        
        # === Transform Settings ===
        transform_group = QGroupBox("Scan Transform")
        transform_layout = QVBoxLayout()
        
        # X offset
        x_layout = QHBoxLayout()
        x_layout.addWidget(QLabel("X (m):"))
        self.transform_x_spin = QDoubleSpinBox()
        self.transform_x_spin.setRange(-50, 50)
        self.transform_x_spin.setSingleStep(0.1)
        self.transform_x_spin.setValue(0.0)
        self.transform_x_spin.valueChanged.connect(self._transform_changed)
        x_layout.addWidget(self.transform_x_spin)
        transform_layout.addLayout(x_layout)
        
        # Y offset
        y_layout = QHBoxLayout()
        y_layout.addWidget(QLabel("Y (m):"))
        self.transform_y_spin = QDoubleSpinBox()
        self.transform_y_spin.setRange(-50, 50)
        self.transform_y_spin.setSingleStep(0.1)
        self.transform_y_spin.setValue(0.0)
        self.transform_y_spin.valueChanged.connect(self._transform_changed)
        y_layout.addWidget(self.transform_y_spin)
        transform_layout.addLayout(y_layout)
        
        # Theta (rotation)
        theta_layout = QHBoxLayout()
        theta_layout.addWidget(QLabel("θ (deg):"))
        self.transform_theta_spin = QDoubleSpinBox()
        self.transform_theta_spin.setRange(-180, 180)
        self.transform_theta_spin.setSingleStep(1.0)
        self.transform_theta_spin.setValue(0.0)
        self.transform_theta_spin.valueChanged.connect(self._transform_changed)
        theta_layout.addWidget(self.transform_theta_spin)
        transform_layout.addLayout(theta_layout)
        
        transform_group.setLayout(transform_layout)
        layout.addWidget(transform_group)
        
        # === Display Settings ===
        display_group = QGroupBox("Display Settings")
        display_layout = QVBoxLayout()
        
        # Point size
        size_layout = QHBoxLayout()
        size_layout.addWidget(QLabel("Point Size:"))
        self.point_size_spin = QSpinBox()
        self.point_size_spin.setRange(1, 10)
        self.point_size_spin.setValue(3)
        self.point_size_spin.valueChanged.connect(self._point_size_changed)
        size_layout.addWidget(self.point_size_spin)
        display_layout.addLayout(size_layout)
        
        display_group.setLayout(display_layout)
        layout.addWidget(display_group)
        
        # === Statistics ===
        stats_group = QGroupBox("Statistics")
        stats_layout = QVBoxLayout()
        
        self.frame_count_label = QLabel("Frames: 0")
        stats_layout.addWidget(self.frame_count_label)
        
        self.point_count_label = QLabel("Points: 0")
        stats_layout.addWidget(self.point_count_label)
        
        self.fps_label = QLabel("FPS: 0.0")
        stats_layout.addWidget(self.fps_label)
        
        stats_group.setLayout(stats_layout)
        layout.addWidget(stats_group)
        
        # Spacer
        layout.addStretch()
        
        return panel
    
    def _create_visualization_tabs(self) -> QTabWidget:
        """Create tabbed visualization panel."""
        tabs = QTabWidget()
        
        # 2D view tab
        tabs.addTab(self.renderer_2d.get_widget(), "2D View")
        
        # 3D view tab
        tabs.addTab(self.renderer_3d, "3D View")
        
        # GPS statistics tab
        if self.gps_widget:
            tabs.addTab(self.gps_widget, "GPS Stats")
        
        return tabs
    
    def _create_status_bar(self):
        """Create status bar."""
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("Ready")
    
    def _setup_update_timer(self):
        """Set up periodic update timer."""
        self.update_timer = QTimer()
        self.update_timer.timeout.connect(self._on_timer_update)
        self.update_timer.start(33)  # ~30 Hz
    
    def _on_timer_update(self):
        """Called periodically to update GUI."""
        if self.update_callback:
            self.update_callback()
    
    def _toggle_live(self):
        """Toggle live/pause mode."""
        self.is_live = not self.is_live
        
        if self.is_live:
            self.live_button.setText("⏸ Pause")
            self.status_bar.showMessage("Live mode")
        else:
            self.live_button.setText("▶ Live")
            self.status_bar.showMessage("Paused")
        
        # Notify via callback if needed
        if hasattr(self, 'on_live_toggled'):
            self.on_live_toggled(self.is_live)
    
    def _toggle_replay(self):
        """Toggle replay mode."""
        self.is_replay = not self.is_replay
        
        if self.is_replay:
            self.replay_button.setText("📼 Disable Replay")
            self.step_back_button.setEnabled(True)
            self.step_forward_button.setEnabled(True)
            self.status_bar.showMessage("Replay mode enabled")
        else:
            self.replay_button.setText("📼 Enable Replay")
            self.step_back_button.setEnabled(False)
            self.step_forward_button.setEnabled(False)
            self.status_bar.showMessage("Replay mode disabled")
        
        if hasattr(self, 'on_replay_toggled'):
            self.on_replay_toggled(self.is_replay)
    
    def _step_forward(self):
        """Step forward in replay."""
        if hasattr(self, 'on_replay_step'):
            self.on_replay_step(1)
    
    def _step_backward(self):
        """Step backward in replay."""
        if hasattr(self, 'on_replay_step'):
            self.on_replay_step(-1)
    
    def _clear_map(self):
        """Clear accumulated map."""
        reply = QMessageBox.question(
            self,
            "Clear Map",
            "Are you sure you want to clear the map?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            if hasattr(self, 'on_clear_map'):
                self.on_clear_map()
            self.status_bar.showMessage("Map cleared")
    
    def _export_map(self):
        """Export map to PLY file."""
        filename, _ = QFileDialog.getSaveFileName(
            self,
            "Export Map",
            "map_export.ply",
            "PLY Files (*.ply);;All Files (*)"
        )
        
        if filename:
            if hasattr(self, 'on_export_map'):
                success = self.on_export_map(filename)
                if success:
                    self.status_bar.showMessage(f"Exported to {filename}")
                    QMessageBox.information(
                        self,
                        "Export Successful",
                        f"Map exported to:\n{filename}"
                    )
                else:
                    QMessageBox.warning(
                        self,
                        "Export Failed",
                        "Failed to export map. Check console for errors."
                    )
    
    def _reset_view(self):
        """Reset camera/view to defaults."""
        self.renderer_2d.reset_view()
        self.renderer_3d.reset_camera()
        self.status_bar.showMessage("View reset")
    
    def _zoom_in(self):
        """Zoom in on the current view."""
        # For 3D view
        self.renderer_3d.camera_distance *= 0.8
        self.renderer_3d.camera_distance = max(0.5, self.renderer_3d.camera_distance)
        self.renderer_3d.update()
        
        # For 2D view - zoom in by 20%
        view = self.renderer_2d.plot_widget.getViewBox()
        view.scaleBy((0.8, 0.8))
        
        self.status_bar.showMessage("Zoomed in", 1000)
    
    def _zoom_out(self):
        """Zoom out on the current view."""
        # For 3D view
        self.renderer_3d.camera_distance *= 1.25
        self.renderer_3d.camera_distance = min(200, self.renderer_3d.camera_distance)
        self.renderer_3d.update()
        
        # For 2D view - zoom out by 20%
        view = self.renderer_2d.plot_widget.getViewBox()
        view.scaleBy((1.25, 1.25))
        
        self.status_bar.showMessage("Zoomed out", 1000)
    
    def _transform_changed(self):
        """Handle transform parameter change."""
        if hasattr(self, 'on_transform_changed'):
            x = self.transform_x_spin.value()
            y = self.transform_y_spin.value()
            theta_deg = self.transform_theta_spin.value()
            theta_rad = np.deg2rad(theta_deg)
            self.on_transform_changed(x, y, theta_rad)
    
    def _point_size_changed(self, value: int):
        """Handle point size change."""
        self.renderer_2d.set_point_size(value)
        self.renderer_3d.set_point_size(float(value))
    
    def update_stats(
        self,
        frame_count: int,
        point_count: int,
        fps: float,
        replay_pos: Optional[tuple] = None
    ):
        """
        Update statistics display.
        
        Args:
            frame_count: Total frames processed
            point_count: Total points in map
            fps: Current frames per second
            replay_pos: Optional (current, total) for replay
        """
        self.frame_count_label.setText(f"Frames: {frame_count}")
        self.point_count_label.setText(f"Points: {point_count:,}")
        self.fps_label.setText(f"FPS: {fps:.1f}")
        
        if replay_pos:
            current, total = replay_pos
            self.replay_label.setText(f"Replay: {current} / {total}")
    
    def keyPressEvent(self, event):
        """Handle keyboard shortcuts."""
        key = event.key()
        
        if key == Qt.Key.Key_Space:
            self._toggle_live()
        elif key == Qt.Key.Key_R:
            self._toggle_replay()
        elif key == Qt.Key.Key_C:
            self._clear_map()
        elif key == Qt.Key.Key_Q:
            self.close()
        elif key == Qt.Key.Key_Plus or key == Qt.Key.Key_Equal:
            # Zoom in (+ or =)
            self._zoom_in()
        elif key == Qt.Key.Key_Minus or key == Qt.Key.Key_Underscore:
            # Zoom out (- or _)
            self._zoom_out()
        elif key == Qt.Key.Key_0:
            # Reset zoom
            self._reset_view()
        elif key == Qt.Key.Key_1:
            # Switch to 2D view
            tabs = self.centralWidget().findChild(QTabWidget)
            if tabs:
                tabs.setCurrentIndex(0)
        elif key == Qt.Key.Key_2:
            # Switch to 3D view
            tabs = self.centralWidget().findChild(QTabWidget)
            if tabs:
                tabs.setCurrentIndex(1)
        elif key == Qt.Key.Key_3:
            # Switch to GPS stats view
            tabs = self.centralWidget().findChild(QTabWidget)
            if tabs and self.gps_widget:
                tabs.setCurrentIndex(2)
    
    def show_message(self, message: str, timeout: int = 3000):
        """
        Show message in status bar.
        
        Args:
            message: Message text
            timeout: Display duration in milliseconds
        """
        self.status_bar.showMessage(message, timeout)
    
    def closeEvent(self, event):
        """Handle window close."""
        reply = QMessageBox.question(
            self,
            "Quit",
            "Are you sure you want to quit?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            if hasattr(self, 'on_close'):
                self.on_close()
            event.accept()
        else:
            event.ignore()
