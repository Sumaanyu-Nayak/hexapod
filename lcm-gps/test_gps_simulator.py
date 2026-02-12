#!/usr/bin/env python3
"""
Test GPS publisher with simulated NMEA data.
Use this to test without actual GPS hardware.

Usage:
    python3 test_gps_simulator.py
"""

import lcm
import time
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from gps.gps_fix_t import gps_fix_t
from gps.satellite_info_t import satellite_info_t
from gps.satellite_t import satellite_t


def create_test_fix(scan_num):
    """Create a test GPS fix message."""
    msg = gps_fix_t()
    
    # Simulate movement in a small area
    msg.timestamp_us = int(time.time() * 1e6)
    msg.gps_time_us = int((time.time() % 86400) * 1e6)  # Time since midnight
    
    # Hong Kong coordinates from the NMEA example
    # 22°37.56240'N, 114°01.59614'E
    base_lat = 22.626040
    base_lon = 114.026602
    
    # Add some variation to simulate movement
    offset = scan_num * 0.00001
    msg.latitude_deg = base_lat + offset
    msg.longitude_deg = base_lon + offset
    
    msg.altitude_m = 112.9 + (scan_num % 10) * 0.1
    msg.geoid_separation_m = -2.5
    
    msg.fix_quality = 1  # GPS fix
    msg.fix_mode = ord('A')  # Autonomous
    msg.satellites_used = 12
    msg.hdop = 0.78
    
    msg.speed_knots = 1.329
    msg.speed_kmh = 2.462
    msg.track_deg = 21.11
    msg.magnetic_variation = 0.0
    
    msg.date = 20916  # 02/09/2016 from example
    msg.sentence_type = "GGA"
    msg.nmea_sentence = ""
    
    return msg


def create_test_satellites():
    """Create test satellite info message."""
    msg = satellite_info_t()
    
    msg.timestamp_us = int(time.time() * 1e6)
    msg.gps_satellites_in_view = 13
    msg.glonass_satellites_in_view = 8
    msg.num_satellites = 21
    
    # Add some GPS satellites
    gps_sats = [
        (2, 46, 340, 36),
        (5, 52, 254, 37),
        (6, 42, 41, 41),
        (9, 22, 53, 40),
        (12, 32, 282, 35),
        (13, 13, 185, 33),
        (17, 36, 131, 37),
        (19, 57, 119, 44),
        (20, 3, 237, 0),
        (25, 9, 311, 19),
        (42, 51, 128, 32),
        (50, 46, 123, 33),
    ]
    
    # Add some GLONASS satellites
    glonass_sats = [
        (68, 25, 27, 39),
        (69, 78, 11, 36),
        (70, 40, 213, 43),
        (74, 0, 259, 0),
        (82, 6, 124, 36),
        (83, 46, 85, 44),
        (84, 44, 358, 41),
        (85, 5, 324, 14),
    ]
    
    idx = 0
    for prn, elev, azim, snr in gps_sats:
        if idx < 32:
            msg.satellites[idx].prn = prn
            msg.satellites[idx].elevation = elev
            msg.satellites[idx].azimuth = azim
            msg.satellites[idx].snr = snr
            idx += 1
    
    for prn, elev, azim, snr in glonass_sats:
        if idx < 32:
            msg.satellites[idx].prn = prn
            msg.satellites[idx].elevation = elev
            msg.satellites[idx].azimuth = azim
            msg.satellites[idx].snr = snr
            idx += 1
    
    return msg


def main():
    print("=" * 70)
    print("GPS Simulator - Test Publisher")
    print("=" * 70)
    print("Publishing simulated GPS data...")
    print("Press Ctrl+C to stop\n")
    
    lc = lcm.LCM("udpm://239.255.76.67:7667?ttl=2")
    
    try:
        scan_num = 0
        while True:
            # Publish GPS fix
            fix_msg = create_test_fix(scan_num)
            lc.publish("GPS_FIX", fix_msg.encode())
            
            print(f"[{scan_num:4d}] GPS Fix: {fix_msg.latitude_deg:.6f}°N, "
                  f"{fix_msg.longitude_deg:.6f}°E, "
                  f"alt={fix_msg.altitude_m:.1f}m, "
                  f"sats={fix_msg.satellites_used}, "
                  f"speed={fix_msg.speed_kmh:.1f}km/h")
            
            # Publish satellite info every 10 fixes
            if scan_num % 10 == 0:
                sat_msg = create_test_satellites()
                lc.publish("GPS_SATELLITES", sat_msg.encode())
                print(f"     Satellites: GPS={sat_msg.gps_satellites_in_view}, "
                      f"GLONASS={sat_msg.glonass_satellites_in_view}")
            
            scan_num += 1
            time.sleep(1.0)  # 1 Hz
    
    except KeyboardInterrupt:
        print(f"\n\nStopped. Published {scan_num} GPS fixes")


if __name__ == '__main__':
    main()
