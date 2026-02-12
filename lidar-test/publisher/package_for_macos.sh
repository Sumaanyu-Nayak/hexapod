#!/bin/bash
# Package LiDAR receiver for MacBook
# This creates a standalone package with all dependencies

PACKAGE_DIR="lidar-receiver-macos"
TARBALL="lidar-receiver-macos.tar.gz"

echo "Creating package for MacBook..."

# Create directory structure
rm -rf "$PACKAGE_DIR" "$TARBALL"
mkdir -p "$PACKAGE_DIR"

# Copy LCM schema (for reference)
cp lidar_frame.lcm "$PACKAGE_DIR/"

# Copy generated LCM types
cp -r lidar "$PACKAGE_DIR/"

# Copy receiver script
cp test_receiver_macos.py "$PACKAGE_DIR/"

# Copy direct UDP test
cp test_direct_udp.py "$PACKAGE_DIR/"

# Create README
cat > "$PACKAGE_DIR/README.txt" << 'EOF'
LiDAR Receiver for MacBook
===========================

Setup:
------
1. Install LCM:
   pip3 install python-lcm

2. Run receiver:
   python3 test_receiver_macos.py

If multicast doesn't work:
---------------------------
1. On MacBook:
   python3 test_direct_udp.py --mode receive

2. On Publisher (replace with MacBook IP):
   python3 test_direct_udp.py --mode send --target-ip 192.168.0.XXX

Files:
------
- test_receiver_macos.py : Main receiver (uses multicast)
- test_direct_udp.py     : Direct UDP test (no multicast)
- lidar/                 : LCM-generated Python types
- lidar_frame.lcm        : Schema definition (reference)

EOF

# Create tarball
tar -czf "$TARBALL" "$PACKAGE_DIR"

echo ""
echo "✓ Package created: $TARBALL"
echo ""
echo "Transfer to MacBook:"
echo "  scp $TARBALL youruser@<macbook-ip>:~/"
echo ""
echo "On MacBook:"
echo "  tar -xzf $TARBALL"
echo "  cd $PACKAGE_DIR"
echo "  pip3 install python-lcm"
echo "  python3 test_receiver_macos.py"
echo ""

ls -lh "$TARBALL"
