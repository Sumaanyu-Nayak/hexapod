#!/bin/bash
# Network diagnostics for LCM multicast issues

echo "========================================================================"
echo "LCM Network Diagnostics"
echo "========================================================================"
echo ""

echo "1. Network Interfaces:"
echo "---"
ip addr show | grep -E "^[0-9]|inet " | grep -v "127.0.0.1" | grep -v "::1"
echo ""

echo "2. Default Route:"
echo "---"
ip route | grep default
echo ""

echo "3. Multicast Routes:"
echo "---"
ip route show table local | grep "^local 239"
echo ""

echo "4. Active Network Connections:"
echo "---"
netstat -tupn 2>/dev/null | grep 7667 || echo "No connections on port 7667"
echo ""

echo "5. Firewall Status (ufw):"
echo "---"
sudo ufw status 2>/dev/null || echo "ufw not installed or not available"
echo ""

echo "6. Test Multicast Send:"
echo "---"
echo "Sending 5 test multicast packets to 239.255.76.67:7667..."
for i in {1..5}; do
    echo "Test packet $i" | nc -u 239.255.76.67 7667 2>/dev/null || echo "nc command failed"
    sleep 0.2
done
echo ""

echo "7. Publisher Process:"
echo "---"
ps aux | grep "[p]ython.*main.py" || echo "No publisher running"
echo ""

echo "========================================================================"
echo "Diagnostics Complete"
echo "========================================================================"
echo ""
echo "INSTRUCTIONS:"
echo ""
echo "On MacBook, run these commands:"
echo ""
echo "  # Check IP address"
echo "  ifconfig | grep 'inet '"
echo ""
echo "  # Monitor for incoming multicast packets"
echo "  sudo tcpdump -i any -n udp port 7667"
echo ""
echo "  # If multicast doesn't work, use direct UDP:"
echo "  python3 test_direct_udp.py --mode receive"
echo ""
echo "Then on Publisher:"
echo "  python3 test_direct_udp.py --mode send --target-ip <macbook-ip>"
echo ""
