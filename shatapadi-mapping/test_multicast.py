#!/usr/bin/env python3
"""Diagnostic tool to test LCM multicast setup."""

import socket
import struct

def test_multicast():
    MCAST_GRP = '239.255.76.67'
    MCAST_PORT = 7667
    
    print("Testing multicast reception...")
    print(f"Group: {MCAST_GRP}:{MCAST_PORT}")
    
    # Create UDP socket
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM, socket.IPPROTO_UDP)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    
    # Bind to the port
    sock.bind(('', MCAST_PORT))
    
    # Join multicast group
    mreq = struct.pack("4sl", socket.inet_aton(MCAST_GRP), socket.INADDR_ANY)
    sock.setsockopt(socket.IPPROTO_IP, socket.IP_ADD_MEMBERSHIP, mreq)
    
    # Set timeout
    sock.settimeout(5.0)
    
    print("Listening for multicast packets...")
    print("Waiting up to 5 seconds...")
    
    try:
        data, addr = sock.recvfrom(10240)
        print(f"\n✅ SUCCESS! Received {len(data)} bytes from {addr}")
        return True
    except socket.timeout:
        print("\n❌ TIMEOUT - No multicast packets received")
        print("\nPossible issues:")
        print("1. Raspberry Pi publisher not running")
        print("2. Different network/VLAN")
        print("3. Router blocking multicast")
        print("4. Firewall blocking port 7667")
        return False
    except Exception as e:
        print(f"\n❌ ERROR: {e}")
        return False
    finally:
        sock.close()

if __name__ == "__main__":
    test_multicast()
