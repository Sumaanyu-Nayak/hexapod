"""
GPS Statistics Widget - displays GPS fix and satellite information.
"""

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGroupBox, QLabel,
    QTableWidget, QTableWidgetItem, QHeaderView
)
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QColor
from typing import Optional
import time

from gps_listener import GPSData, SatelliteData


class GPSStatsWidget(QWidget):
    """
    Widget displaying GPS fix and satellite statistics.
    """
    
    def __init__(self, parent=None):
        """Initialize GPS statistics widget."""
        super().__init__(parent)
        
        # Data references
        self.gps_data: Optional[GPSData] = None
        self.satellite_data: Optional[SatelliteData] = None
        
        # Create UI
        self._create_ui()
        
        # Update timer
        self.update_timer = QTimer()
        self.update_timer.timeout.connect(self._update_display)
        self.update_timer.start(500)  # Update every 500ms
    
    def _create_ui(self):
        """Create UI components."""
        layout = QVBoxLayout(self)
        
        # === Publisher Status ===
        publisher_group = QGroupBox("Publisher Status")
        publisher_layout = QHBoxLayout()
        
        publisher_layout.addWidget(QLabel("Publisher:"))
        self.publisher_status_label = QLabel("⚫ Offline")
        self.publisher_status_label.setStyleSheet("font-weight: bold; font-size: 14px; color: gray;")
        publisher_layout.addWidget(self.publisher_status_label)
        
        self.publisher_time_label = QLabel("")
        self.publisher_time_label.setStyleSheet("color: gray; font-size: 10px;")
        publisher_layout.addWidget(self.publisher_time_label)
        publisher_layout.addStretch()
        
        publisher_group.setLayout(publisher_layout)
        layout.addWidget(publisher_group)
        
        # === GPS Fix Information ===
        fix_group = QGroupBox("GPS Fix")
        fix_layout = QVBoxLayout()
        
        # Status row
        status_row = QHBoxLayout()
        status_row.addWidget(QLabel("Status:"))
        self.status_label = QLabel("No Data")
        self.status_label.setStyleSheet("font-weight: bold; font-size: 14px;")
        status_row.addWidget(self.status_label)
        status_row.addStretch()
        fix_layout.addLayout(status_row)
        
        # Position info
        pos_layout = QHBoxLayout()
        
        # Left column
        left_col = QVBoxLayout()
        self.lat_label = QLabel("Latitude: --")
        self.lon_label = QLabel("Longitude: --")
        self.alt_label = QLabel("Altitude: --")
        left_col.addWidget(self.lat_label)
        left_col.addWidget(self.lon_label)
        left_col.addWidget(self.alt_label)
        pos_layout.addLayout(left_col)
        
        # Right column
        right_col = QVBoxLayout()
        self.satellites_label = QLabel("Satellites: --")
        self.hdop_label = QLabel("HDOP: --")
        self.speed_label = QLabel("Speed: --")
        right_col.addWidget(self.satellites_label)
        right_col.addWidget(self.hdop_label)
        right_col.addWidget(self.speed_label)
        pos_layout.addLayout(right_col)
        
        fix_layout.addLayout(pos_layout)
        
        # Track/heading
        self.track_label = QLabel("Track: --")
        fix_layout.addWidget(self.track_label)
        
        # Last update time
        self.last_update_label = QLabel("Last Update: --")
        self.last_update_label.setStyleSheet("color: gray; font-size: 10px;")
        fix_layout.addWidget(self.last_update_label)
        
        fix_group.setLayout(fix_layout)
        layout.addWidget(fix_group)
        
        # === Satellite Information ===
        sat_group = QGroupBox("Satellites in View")
        sat_layout = QVBoxLayout()
        
        # Summary
        summary_row = QHBoxLayout()
        self.gps_sat_label = QLabel("GPS: --")
        self.glonass_sat_label = QLabel("GLONASS: --")
        self.total_sat_label = QLabel("Total: --")
        self.total_sat_label.setStyleSheet("font-weight: bold;")
        summary_row.addWidget(self.gps_sat_label)
        summary_row.addWidget(self.glonass_sat_label)
        summary_row.addWidget(self.total_sat_label)
        summary_row.addStretch()
        sat_layout.addLayout(summary_row)
        
        # Satellite table
        self.sat_table = QTableWidget()
        self.sat_table.setColumnCount(4)
        self.sat_table.setHorizontalHeaderLabels(['PRN', 'Elevation', 'Azimuth', 'SNR'])
        self.sat_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.sat_table.setMaximumHeight(200)
        self.sat_table.setAlternatingRowColors(True)
        sat_layout.addWidget(self.sat_table)
        
        sat_group.setLayout(sat_layout)
        layout.addWidget(sat_group)
        
        # === Statistics ===
        stats_group = QGroupBox("Statistics")
        stats_layout = QVBoxLayout()
        
        self.gps_frames_label = QLabel("GPS Frames: 0")
        self.sat_frames_label = QLabel("Satellite Frames: 0")
        self.dropped_label = QLabel("Dropped: 0")
        
        stats_layout.addWidget(self.gps_frames_label)
        stats_layout.addWidget(self.sat_frames_label)
        stats_layout.addWidget(self.dropped_label)
        
        stats_group.setLayout(stats_layout)
        layout.addWidget(stats_group)
        
        # Spacer
        layout.addStretch()
    
    def update_gps_data(self, gps_data: Optional[GPSData]):
        """Update with new GPS fix data."""
        self.gps_data = gps_data
    
    def update_satellite_data(self, satellite_data: Optional[SatelliteData]):
        """Update with new satellite data."""
        self.satellite_data = satellite_data
    
    def update_statistics(self, stats: dict):
        """Update statistics display."""
        self.gps_frames_label.setText(f"GPS Frames: {stats.get('gps_frames_received', 0)}")
        self.sat_frames_label.setText(f"Satellite Frames: {stats.get('satellite_frames_received', 0)}")
        
        gps_dropped = stats.get('gps_frames_dropped', 0)
        sat_dropped = stats.get('satellite_frames_dropped', 0)
        total_dropped = gps_dropped + sat_dropped
        self.dropped_label.setText(f"Dropped: {total_dropped}")
        
        # Update publisher status
        is_publishing = stats.get('is_publishing', False)
        is_gps = stats.get('is_gps_publishing', False)
        is_sat = stats.get('is_satellite_publishing', False)
        
        if is_publishing:
            # Show which streams are active
            streams = []
            if is_gps:
                streams.append('GPS')
            if is_sat:
                streams.append('SAT')
            stream_text = '+'.join(streams)
            
            self.publisher_status_label.setText(f"🟢 Online ({stream_text})")
            self.publisher_status_label.setStyleSheet("font-weight: bold; font-size: 14px; color: green;")
            
            # Show time since last message
            time_gps = stats.get('time_since_gps', float('inf'))
            time_sat = stats.get('time_since_satellite', float('inf'))
            time_recent = min(time_gps, time_sat)
            if time_recent < float('inf'):
                self.publisher_time_label.setText(f"Last message: {time_recent:.1f}s ago")
            else:
                self.publisher_time_label.setText("")
        else:
            self.publisher_status_label.setText("🔴 Offline")
            self.publisher_status_label.setStyleSheet("font-weight: bold; font-size: 14px; color: red;")
            
            # Show how long since last message
            time_gps = stats.get('time_since_gps', float('inf'))
            time_sat = stats.get('time_since_satellite', float('inf'))
            time_recent = min(time_gps, time_sat)
            if time_recent < float('inf'):
                self.publisher_time_label.setText(f"Inactive for {time_recent:.0f}s")
            else:
                self.publisher_time_label.setText("No messages received")
    
    def _update_display(self):
        """Update display with current data."""
        # Update GPS fix display
        if self.gps_data:
            # Status
            if self.gps_data.has_fix:
                self.status_label.setText(f"✓ {self.gps_data.fix_type_str}")
                self.status_label.setStyleSheet(
                    "font-weight: bold; font-size: 14px; color: green;"
                )
            else:
                self.status_label.setText("✗ No Fix")
                self.status_label.setStyleSheet(
                    "font-weight: bold; font-size: 14px; color: red;"
                )
            
            # Position
            self.lat_label.setText(f"Latitude: {self.gps_data.latitude_deg:.6f}°")
            self.lon_label.setText(f"Longitude: {self.gps_data.longitude_deg:.6f}°")
            self.alt_label.setText(f"Altitude: {self.gps_data.altitude_m:.1f} m")
            
            # Quality
            self.satellites_label.setText(f"Satellites: {self.gps_data.satellites_used}")
            self.hdop_label.setText(f"HDOP: {self.gps_data.hdop:.1f}")
            
            # Velocity
            self.speed_label.setText(f"Speed: {self.gps_data.speed_kmh:.1f} km/h")
            self.track_label.setText(f"Track: {self.gps_data.track_deg:.1f}°")
            
            # Timestamp
            elapsed = (time.time() * 1e6 - self.gps_data.timestamp_us) / 1e6
            self.last_update_label.setText(f"Last Update: {elapsed:.1f}s ago")
            
        else:
            self.status_label.setText("No Data")
            self.status_label.setStyleSheet("font-weight: bold; font-size: 14px; color: gray;")
            self.lat_label.setText("Latitude: --")
            self.lon_label.setText("Longitude: --")
            self.alt_label.setText("Altitude: --")
            self.satellites_label.setText("Satellites: --")
            self.hdop_label.setText("HDOP: --")
            self.speed_label.setText("Speed: --")
            self.track_label.setText("Track: --")
            self.last_update_label.setText("Last Update: --")
        
        # Update satellite display
        if self.satellite_data:
            self.gps_sat_label.setText(f"GPS: {self.satellite_data.gps_satellites}")
            self.glonass_sat_label.setText(f"GLONASS: {self.satellite_data.glonass_satellites}")
            self.total_sat_label.setText(f"Total: {self.satellite_data.total_satellites}")
            
            # Update table
            self.sat_table.setRowCount(self.satellite_data.num_satellites)
            for i, sat in enumerate(self.satellite_data.satellites):
                self.sat_table.setItem(i, 0, QTableWidgetItem(str(sat['prn'])))
                self.sat_table.setItem(i, 1, QTableWidgetItem(f"{sat['elevation']}°"))
                self.sat_table.setItem(i, 2, QTableWidgetItem(f"{sat['azimuth']}°"))
                
                # Color-code SNR
                snr_item = QTableWidgetItem(str(sat['snr']))
                if sat['snr'] > 30:
                    snr_item.setBackground(QColor(144, 238, 144))  # Light green
                elif sat['snr'] > 20:
                    snr_item.setBackground(QColor(255, 255, 144))  # Light yellow
                elif sat['snr'] > 0:
                    snr_item.setBackground(QColor(255, 182, 193))  # Light red
                self.sat_table.setItem(i, 3, snr_item)
        else:
            self.gps_sat_label.setText("GPS: --")
            self.glonass_sat_label.setText("GLONASS: --")
            self.total_sat_label.setText("Total: --")
            self.sat_table.setRowCount(0)
