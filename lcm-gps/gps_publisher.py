#!/usr/bin/env python3
"""
GPS LCM Publisher for BN-880 GPS module.
Reads NMEA sentences from serial port and publishes GPS data via LCM.

Usage:
    python3 gps_publisher.py --port /dev/ttyUSB0 --baud 9600
    python3 gps_publisher.py --port /dev/ttyAMA0 --baud 9600  # Raspberry Pi
"""

import lcm
import serial
import time
import argparse
import sys
from datetime import datetime, timezone
from pathlib import Path

# Add generated LCM types to path
sys.path.insert(0, str(Path(__file__).parent))

from gps.gps_fix_t import gps_fix_t
from gps.satellite_info_t import satellite_info_t
from gps.satellite_t import satellite_t


class NMEAParser:
    """Parse NMEA sentences from BN-880 GPS module."""
    
    def __init__(self):
        self.last_gga = {}
        self.last_rmc = {}
        self.last_vtg = {}
        self.satellites = []
        
    def parse_time(self, time_str):
        """Parse NMEA time string HHMMSS.ss to microseconds since midnight."""
        if not time_str or len(time_str) < 6:
            return 0
        
        try:
            hours = int(time_str[0:2])
            minutes = int(time_str[2:4])
            seconds = float(time_str[4:])
            
            total_seconds = hours * 3600 + minutes * 60 + seconds
            return int(total_seconds * 1e6)
        except:
            return 0
    
    def parse_latitude(self, lat_str, direction):
        """Parse NMEA latitude DDMM.MMMM to decimal degrees."""
        if not lat_str or not direction:
            return 0.0
        
        try:
            degrees = int(float(lat_str) / 100)
            minutes = float(lat_str) - (degrees * 100)
            decimal = degrees + (minutes / 60.0)
            
            if direction == 'S':
                decimal = -decimal
            
            return decimal
        except:
            return 0.0
    
    def parse_longitude(self, lon_str, direction):
        """Parse NMEA longitude DDDMM.MMMM to decimal degrees."""
        if not lon_str or not direction:
            return 0.0
        
        try:
            degrees = int(float(lon_str) / 100)
            minutes = float(lon_str) - (degrees * 100)
            decimal = degrees + (minutes / 60.0)
            
            if direction == 'W':
                decimal = -decimal
            
            return decimal
        except:
            return 0.0
    
    def parse_gga(self, fields):
        """Parse GNGGA sentence."""
        if len(fields) < 15:
            return
        
        self.last_gga = {
            'time': fields[1],
            'latitude': self.parse_latitude(fields[2], fields[3]),
            'longitude': self.parse_longitude(fields[4], fields[5]),
            'fix_quality': int(fields[6]) if fields[6] else 0,
            'satellites': int(fields[7]) if fields[7] else 0,
            'hdop': float(fields[8]) if fields[8] else 0.0,
            'altitude': float(fields[9]) if fields[9] else 0.0,
            'geoid_sep': float(fields[11]) if fields[11] else 0.0,
        }
    
    def parse_rmc(self, fields):
        """Parse GNRMC sentence."""
        if len(fields) < 12:
            return
        
        self.last_rmc = {
            'time': fields[1],
            'status': fields[2],
            'latitude': self.parse_latitude(fields[3], fields[4]),
            'longitude': self.parse_longitude(fields[5], fields[6]),
            'speed_knots': float(fields[7]) if fields[7] else 0.0,
            'track': float(fields[8]) if fields[8] else 0.0,
            'date': int(fields[9]) if fields[9] else 0,
        }
    
    def parse_vtg(self, fields):
        """Parse GNVTG sentence."""
        if len(fields) < 9:
            return
        
        self.last_vtg = {
            'track_true': float(fields[1]) if fields[1] else 0.0,
            'speed_knots': float(fields[5]) if fields[5] else 0.0,
            'speed_kmh': float(fields[7]) if fields[7] else 0.0,
        }
    
    def parse_gsv(self, fields, is_glonass=False):
        """Parse GPGSV/GLGSV sentence."""
        if len(fields) < 4:
            return
        
        # Extract satellite info (4 fields per satellite)
        num_sats = (len(fields) - 4) // 4
        for i in range(num_sats):
            base_idx = 4 + (i * 4)
            if base_idx + 3 < len(fields):
                try:
                    sat = {
                        'prn': int(fields[base_idx]) if fields[base_idx] else 0,
                        'elevation': int(fields[base_idx + 1]) if fields[base_idx + 1] else 0,
                        'azimuth': int(fields[base_idx + 2]) if fields[base_idx + 2] else 0,
                        'snr': int(fields[base_idx + 3]) if fields[base_idx + 3] else 0,
                        'is_glonass': is_glonass
                    }
                    self.satellites.append(sat)
                except:
                    pass
    
    def parse_sentence(self, sentence):
        """Parse a single NMEA sentence."""
        sentence = sentence.strip()
        
        # Verify checksum
        if '*' in sentence:
            data, checksum = sentence.rsplit('*', 1)
            # Calculate checksum (XOR of all characters between $ and *)
            calc_checksum = 0
            for char in data[1:]:  # Skip the $
                calc_checksum ^= ord(char)
            
            if f"{calc_checksum:02X}" != checksum.upper():
                return None  # Invalid checksum
        
        # Split sentence
        parts = sentence.split('*')[0].split(',')
        sentence_type = parts[0]
        
        # Parse based on type
        if sentence_type in ['$GNGGA', '$GPGGA']:
            self.parse_gga(parts)
            return 'GGA'
        elif sentence_type in ['$GNRMC', '$GPRMC']:
            self.parse_rmc(parts)
            return 'RMC'
        elif sentence_type in ['$GNVTG', '$GPVTG']:
            self.parse_vtg(parts)
            return 'VTG'
        elif sentence_type == '$GPGSV':
            self.parse_gsv(parts, is_glonass=False)
            return 'GPGSV'
        elif sentence_type == '$GLGSV':
            self.parse_gsv(parts, is_glonass=True)
            return 'GLGSV'
        
        return None
    
    def get_gps_fix(self):
        """Create gps_fix_t message from parsed data."""
        msg = gps_fix_t()
        
        # Timestamp
        msg.timestamp_us = int(time.time() * 1e6)
        
        # Use GGA data if available, otherwise RMC
        if self.last_gga:
            msg.gps_time_us = self.parse_time(self.last_gga.get('time', ''))
            msg.latitude_deg = self.last_gga.get('latitude', 0.0)
            msg.longitude_deg = self.last_gga.get('longitude', 0.0)
            msg.altitude_m = self.last_gga.get('altitude', 0.0)
            msg.geoid_separation_m = self.last_gga.get('geoid_sep', 0.0)
            msg.fix_quality = self.last_gga.get('fix_quality', 0)
            msg.satellites_used = self.last_gga.get('satellites', 0)
            msg.hdop = self.last_gga.get('hdop', 0.0)
            msg.sentence_type = 'GGA'
        elif self.last_rmc:
            msg.gps_time_us = self.parse_time(self.last_rmc.get('time', ''))
            msg.latitude_deg = self.last_rmc.get('latitude', 0.0)
            msg.longitude_deg = self.last_rmc.get('longitude', 0.0)
            msg.fix_mode = ord(self.last_rmc.get('status', 'V')[0])
            msg.date = self.last_rmc.get('date', 0)
            msg.sentence_type = 'RMC'
        
        # Velocity from VTG or RMC
        if self.last_vtg:
            msg.speed_knots = self.last_vtg.get('speed_knots', 0.0)
            msg.speed_kmh = self.last_vtg.get('speed_kmh', 0.0)
            msg.track_deg = self.last_vtg.get('track_true', 0.0)
        elif self.last_rmc:
            msg.speed_knots = self.last_rmc.get('speed_knots', 0.0)
            msg.track_deg = self.last_rmc.get('track', 0.0)
            msg.speed_kmh = msg.speed_knots * 1.852  # Convert knots to km/h
        
        msg.magnetic_variation = 0.0  # Not provided in these sentences
        msg.nmea_sentence = ""
        
        return msg
    
    def get_satellite_info(self):
        """Create satellite_info_t message from parsed data."""
        msg = satellite_info_t()
        msg.timestamp_us = int(time.time() * 1e6)
        
        # Count satellites by type
        gps_count = sum(1 for s in self.satellites if not s.get('is_glonass', False))
        glonass_count = sum(1 for s in self.satellites if s.get('is_glonass', False))
        
        msg.gps_satellites_in_view = gps_count
        msg.glonass_satellites_in_view = glonass_count
        
        # Populate satellite array (max 32)
        msg.num_satellites = min(len(self.satellites), 32)
        for i in range(msg.num_satellites):
            sat = self.satellites[i]
            msg.satellites[i].prn = sat.get('prn', 0)
            msg.satellites[i].elevation = sat.get('elevation', 0)
            msg.satellites[i].azimuth = sat.get('azimuth', 0)
            msg.satellites[i].snr = sat.get('snr', 0)
        
        # Clear satellites list
        self.satellites = []
        
        return msg


class GPSPublisher:
    """GPS LCM Publisher."""
    
    def __init__(self, port, baudrate, lcm_url="udpm://239.255.76.67:7667?ttl=2"):
        self.port = port
        self.baudrate = baudrate
        self.lcm_url = lcm_url
        
        # Initialize LCM
        self.lc = lcm.LCM(lcm_url)
        print(f"LCM initialized: {lcm_url}")
        
        # Initialize parser
        self.parser = NMEAParser()
        
        # Statistics
        self.sentences_received = 0
        self.sentences_published = 0
        self.last_stats_time = time.time()
        
    def connect_serial(self):
        """Connect to GPS serial port."""
        try:
            self.ser = serial.Serial(
                port=self.port,
                baudrate=self.baudrate,
                timeout=1.0,
                bytesize=serial.EIGHTBITS,
                parity=serial.PARITY_NONE,
                stopbits=serial.STOPBITS_ONE
            )
            print(f"Connected to GPS on {self.port} at {self.baudrate} baud")
            return True
        except Exception as e:
            print(f"Failed to connect to {self.port}: {e}")
            return False
    
    def run(self):
        """Main publisher loop."""
        if not self.connect_serial():
            return
        
        print("Publishing GPS data...")
        print("Press Ctrl+C to stop\n")
        
        try:
            sentence_count = 0
            
            while True:
                try:
                    # Read line from serial
                    line = self.ser.readline().decode('ascii', errors='ignore').strip()
                    
                    if not line or not line.startswith('$'):
                        continue
                    
                    self.sentences_received += 1
                    
                    # Parse sentence
                    sentence_type = self.parser.parse_sentence(line)
                    
                    if sentence_type:
                        sentence_count += 1
                        
                        # Publish GPS fix after every GGA or RMC
                        if sentence_type in ['GGA', 'RMC']:
                            fix_msg = self.parser.get_gps_fix()
                            self.lc.publish("/shatapadi/gps_fix", fix_msg.encode())
                            self.sentences_published += 1
                            
                            if self.sentences_published % 10 == 0:
                                print(f"GPS Fix: {fix_msg.latitude_deg:.6f}°N, "
                                      f"{fix_msg.longitude_deg:.6f}°E, "
                                      f"alt={fix_msg.altitude_m:.1f}m, "
                                      f"sats={fix_msg.satellites_used}, "
                                      f"speed={fix_msg.speed_kmh:.1f}km/h")
                        
                        # Publish satellite info after GLGSV (last satellite sentence)
                        elif sentence_type == 'GLGSV' and len(self.parser.satellites) > 0:
                            sat_msg = self.parser.get_satellite_info()
                            self.lc.publish("/shatapadi/gps_satellites", sat_msg.encode())
                            print(f"Satellites: GPS={sat_msg.gps_satellites_in_view}, "
                                  f"GLONASS={sat_msg.glonass_satellites_in_view}, "
                                  f"total={sat_msg.num_satellites}")
                    
                    # Print statistics every 10 seconds
                    now = time.time()
                    if now - self.last_stats_time >= 10.0:
                        rate = self.sentences_received / (now - self.last_stats_time)
                        print(f"\n--- Stats: {self.sentences_received} sentences, "
                              f"{self.sentences_published} published, {rate:.1f} Hz ---\n")
                        self.sentences_received = 0
                        self.last_stats_time = now
                    
                except UnicodeDecodeError:
                    continue
                except Exception as e:
                    print(f"Error processing sentence: {e}")
                    continue
        
        except KeyboardInterrupt:
            print("\n\nStopping GPS publisher...")
        finally:
            self.ser.close()
            print(f"Total published: {self.sentences_published} messages")


def main():
    parser = argparse.ArgumentParser(description='GPS LCM Publisher for BN-880')
    parser.add_argument('--port', default='/dev/ttyUSB0',
                       help='Serial port (default: /dev/ttyUSB0)')
    parser.add_argument('--baud', type=int, default=9600,
                       help='Baud rate (default: 9600)')
    parser.add_argument('--lcm-url', default='udpm://239.255.76.67:7667?ttl=2',
                       help='LCM URL (default: udpm://239.255.76.67:7667?ttl=2)')
    
    args = parser.parse_args()
    
    publisher = GPSPublisher(args.port, args.baud, args.lcm_url)
    publisher.run()


if __name__ == '__main__':
    main()
