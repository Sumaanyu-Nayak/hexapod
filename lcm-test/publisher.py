import lcm
from exlcm import example_t
import time

lc = lcm.LCM("udpm://239.255.76.67:7667?ttl=255")
while True: 
	msg = example_t()
	msg.timestamp = int(time.time())
	msg.position = (1, 2, 3)
	msg.orientation = (1, 0, 0, 0)
	msg.ranges = range(15)
	msg.num_ranges = len(msg.ranges)
	msg.name = "example string"
	msg.enabled = True
	print("publishing data")
	lc.publish("/cmd/lidar", msg.encode())
	time.sleep(3)
