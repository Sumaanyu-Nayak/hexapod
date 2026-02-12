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

