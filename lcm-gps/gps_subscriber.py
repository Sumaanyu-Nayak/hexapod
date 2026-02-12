#!/usr/bin/env python3
"""
GPS LCM Subscriber - Monitor GPS data.

Usage:
    python3 gps_subscriber.py
"""

import lcm
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from gps.gps_fix_t import gps_fix_t
from gps.satellite_info_t import satellite_info_t


def gps_fix_handler(channel, data):
    """Handle GPS fix messages."""
    msg = gps_fix_t.decode(data)
    
    print(f"\n{'='*70}")
    print(f"GPS FIX - {msg.sentence_type}")
    print(f"{'='*70}")
    print(f"Position:  {msg.latitude_deg:.6f}°N, {msg.longitude_deg:.6f}°E")
    print(f"Altitude:  {msg.altitude_m:.1f} m")
    print(f"Speed:     {msg.speed_kmh:.1f} km/h ({msg.speed_knots:.1f} knots)")
    print(f"Track:     {msg.track_deg:.1f}°")
    print(f"Satellites: {msg.satellites_used}")
    print(f"Fix Quality: {msg.fix_quality}")
    print(f"HDOP:      {msg.hdop:.2f}")
    print(f"Timestamp: {msg.timestamp_us}")


def satellite_info_handler(channel, data):
    """Handle satellite info messages."""
    msg = satellite_info_t.decode(data)
    
    print(f"\n{'='*70}")
    print(f"SATELLITE INFO")
    print(f"{'='*70}")
    print(f"GPS Satellites:     {msg.gps_satellites_in_view}")
    print(f"GLONASS Satellites: {msg.glonass_satellites_in_view}")
    print(f"Total Tracked:      {msg.num_satellites}")
    print(f"\nSatellite Details:")
    print(f"  PRN  Elev  Azim  SNR")
    print(f"  ---  ----  ----  ---")
    
    for i in range(msg.num_satellites):
        sat = msg.satellites[i]
        if sat.prn > 0:
            print(f"  {sat.prn:3d}  {sat.elevation:3d}°  {sat.azimuth:3d}°  {sat.snr:3d}")


def main():
    print("=" * 70)
    print("GPS LCM Subscriber")
    print("=" * 70)
    print("Listening for GPS_FIX and GPS_SATELLITES messages...")
    print("Press Ctrl+C to exit\n")
    
    lc = lcm.LCM("udpm://239.255.76.67:7667?ttl=2")
    
    lc.subscribe("GPS_FIX", gps_fix_handler)
    lc.subscribe("GPS_SATELLITES", satellite_info_handler)
    
    try:
        while True:
            lc.handle()
    except KeyboardInterrupt:
        print("\n\nStopped")


if __name__ == '__main__':
    main()
