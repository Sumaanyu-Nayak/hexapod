"""
Utility functions for LiDAR publisher.
Time helpers, config loading, logging setup.
"""

import time
import logging
import toml
from pathlib import Path
from typing import Dict, Any, Optional
from datetime import datetime


def get_timestamp_us() -> int:
    """
    Get current timestamp in microseconds since epoch.
    
    Returns:
        Timestamp in microseconds
    """
    return int(time.time() * 1_000_000)


def timestamp_us_to_datetime(timestamp_us: int) -> datetime:
    """
    Convert microsecond timestamp to datetime object.
    
    Args:
        timestamp_us: Timestamp in microseconds
        
    Returns:
        datetime object
    """
    return datetime.fromtimestamp(timestamp_us / 1_000_000)


def format_timestamp(timestamp_us: int) -> str:
    """
    Format timestamp for logging.
    
    Args:
        timestamp_us: Timestamp in microseconds
        
    Returns:
        Formatted timestamp string
    """
    dt = timestamp_us_to_datetime(timestamp_us)
    return dt.strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]


def load_config(config_path: Optional[str] = None) -> Dict[str, Any]:
    """
    Load configuration from TOML file.
    Falls back to default config if file doesn't exist.
    
    Args:
        config_path: Path to config file (None for default)
        
    Returns:
        Configuration dictionary
    """
    # Default configuration
    default_config = {
        'device': {
            'port': '/dev/ttyUSB0',
            'baudrate': 115200,
            'device_id': 'rplidar_01',
            'auto_detect': True
        },
        'scanning': {
            'scan_rate_hz': 10.0,
            'decimation': 1,
            'min_distance_m': 0.15,
            'max_distance_m': 12.0
        },
        'processing': {
            'calibration_offset_x': 0.0,
            'calibration_offset_y': 0.0,
            'calibration_rotation_deg': 0.0,
            'downsample_factor': 1
        },
        'publishing': {
            'lcm_channel': 'LIDAR_FRAME',
            'publish_rate_hz': 10.0,
            'compress': False,
            'compression_level': 6
        },
        'queue': {
            'max_size': 10,
            'overflow_policy': 'drop_oldest'
        },
        'network': {
            'lcm_url': ''
        },
        'health': {
            'enable_http': False,
            'http_port': 8080,
            'http_host': '0.0.0.0'
        },
        'logging': {
            'level': 'INFO',
            'log_file': '',
            'log_scan_stats_interval': 10
        }
    }
    
    if config_path is None:
        return default_config
    
    config_file = Path(config_path)
    if not config_file.exists():
        logging.warning(f"Config file {config_path} not found, using defaults")
        return default_config
    
    try:
        loaded_config = toml.load(config_file)
        # Merge with defaults (loaded config overrides defaults)
        merged_config = deep_merge(default_config, loaded_config)
        return merged_config
    except Exception as e:
        logging.error(f"Failed to load config from {config_path}: {e}")
        return default_config


def deep_merge(base: Dict, override: Dict) -> Dict:
    """
    Deep merge two dictionaries.
    
    Args:
        base: Base dictionary
        override: Override dictionary
        
    Returns:
        Merged dictionary
    """
    result = base.copy()
    for key, value in override.items():
        if key in result and isinstance(result[key], dict) and isinstance(value, dict):
            result[key] = deep_merge(result[key], value)
        else:
            result[key] = value
    return result


def setup_logging(level: str = "INFO", log_file: Optional[str] = None) -> logging.Logger:
    """
    Setup logging configuration.
    
    Args:
        level: Logging level (DEBUG, INFO, WARNING, ERROR)
        log_file: Optional log file path
        
    Returns:
        Configured logger
    """
    # Convert string level to logging constant
    numeric_level = getattr(logging, level.upper(), logging.INFO)
    
    # Create formatter
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    
    # Setup handlers
    handlers = []
    
    # Console handler
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    handlers.append(console_handler)
    
    # File handler (if specified)
    if log_file:
        file_handler = logging.FileHandler(log_file)
        file_handler.setFormatter(formatter)
        handlers.append(file_handler)
    
    # Configure root logger
    logging.basicConfig(
        level=numeric_level,
        handlers=handlers
    )
    
    return logging.getLogger(__name__)


class RateLimit:
    """Simple rate limiter."""
    
    def __init__(self, max_rate_hz: float):
        """
        Args:
            max_rate_hz: Maximum rate in Hz
        """
        self.min_interval = 1.0 / max_rate_hz if max_rate_hz > 0 else 0.0
        self.last_time = 0.0
    
    def should_allow(self) -> bool:
        """
        Check if action should be allowed based on rate limit.
        
        Returns:
            True if allowed, False if rate-limited
        """
        current_time = time.time()
        elapsed = current_time - self.last_time
        
        if elapsed >= self.min_interval:
            self.last_time = current_time
            return True
        return False
    
    def wait_if_needed(self):
        """Block until rate limit allows action."""
        while not self.should_allow():
            time.sleep(0.001)  # Sleep 1ms


class Statistics:
    """Simple statistics tracker."""
    
    def __init__(self, window_size: int = 100):
        """
        Args:
            window_size: Number of samples to track
        """
        self.window_size = window_size
        self.values = []
        self.count = 0
    
    def add(self, value: float):
        """Add a value to statistics."""
        self.values.append(value)
        if len(self.values) > self.window_size:
            self.values.pop(0)
        self.count += 1
    
    def get_average(self) -> float:
        """Get average of values in window."""
        if not self.values:
            return 0.0
        return sum(self.values) / len(self.values)
    
    def get_rate(self) -> float:
        """
        Get rate (Hz) based on timestamps.
        Assumes values are timestamps in seconds.
        """
        if len(self.values) < 2:
            return 0.0
        time_span = self.values[-1] - self.values[0]
        if time_span <= 0:
            return 0.0
        return len(self.values) / time_span
    
    def get_count(self) -> int:
        """Get total count."""
        return self.count
    
    def reset(self):
        """Reset statistics."""
        self.values.clear()
        self.count = 0


def export_scan_to_ply(points: 'np.ndarray', filepath: str) -> bool:
    """
    Export scan to PLY file for visualization.
    
    Args:
        points: Nx2 or Nx3 numpy array (x, y) or (x, y, intensity)
        filepath: Output file path
        
    Returns:
        True if successful
    """
    import numpy as np
    
    try:
        with open(filepath, 'w') as f:
            # Write PLY header
            f.write("ply\n")
            f.write("format ascii 1.0\n")
            f.write(f"element vertex {len(points)}\n")
            f.write("property float x\n")
            f.write("property float y\n")
            f.write("property float z\n")
            
            if points.shape[1] >= 3:
                f.write("property uchar red\n")
                f.write("property uchar green\n")
                f.write("property uchar blue\n")
            
            f.write("end_header\n")
            
            # Write points
            for point in points:
                x, y = point[0], point[1]
                z = 0.0
                
                if points.shape[1] >= 3:
                    # Use intensity for color
                    intensity = int(point[2])
                    f.write(f"{x} {y} {z} {intensity} {intensity} {intensity}\n")
                else:
                    f.write(f"{x} {y} {z}\n")
        
        return True
    except Exception as e:
        logging.error(f"Failed to export PLY: {e}")
        return False
