#!/usr/bin/env python3
"""
LCM UDP Relay - Forwards LCM messages from multicast to unicast.
Run this on the Raspberry Pi to relay messages directly to the Mac's IP.
"""

import lcm
import socket
import sys

def relay_lcm_multicast_to_unicast(target_ip, target_port=7667):
    """
    Relay LCM multicast messages to a specific IP via unicast UDP.
    
    Args:
        target_ip: IP address of the receiving computer (Mac)
        target_port: Port to send to (default 7667)
    """
    print(f"LCM Multicast to Unicast Relay")
    print(f"=" * 60)
    print(f"Receiving from: udpm://239.255.76.67:7667")
    print(f"Forwarding to: {target_ip}:{target_port}")
    print(f"Press Ctrl+C to stop")
    print(f"=" * 60)
    
    # Create receiving LCM (multicast)
    lc_recv = lcm.LCM("udpm://239.255.76.67:7667?ttl=0")
    
    # Create UDP socket for unicast forwarding
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    
    message_count = 0
    
    def forward_handler(channel, data):
        nonlocal message_count
        message_count += 1
        
        # Forward the raw LCM message to target IP
        try:
            # LCM message format: channel name + data
            # We need to send the raw LCM packet
            sock.sendto(data, (target_ip, target_port))
            if message_count % 100 == 0:
                print(f"Forwarded {message_count} messages...")
        except Exception as e:
            print(f"Error forwarding message: {e}")
    
    # Subscribe to all channels
    lc_recv.subscribe(".*", forward_handler)
    
    try:
        while True:
            lc_recv.handle()
    except KeyboardInterrupt:
        print(f"\n\nForwarded {message_count} messages total")
        sock.close()

if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python lcm_relay.py <target_ip>")
        print("Example: python lcm_relay.py 192.168.0.100")
        sys.exit(1)
    
    target_ip = sys.argv[1]
    relay_lcm_multicast_to_unicast(target_ip)
