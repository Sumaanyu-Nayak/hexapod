from smbus2 import SMBus
import time
import math

ADDR = 0x0D
bus = SMBus(1)

# QMC5883 Registers
CTRL1 = 0x09
CTRL2 = 0x0A
DATA = 0x00

# Reset
bus.write_byte_data(ADDR, CTRL2, 0x80)
time.sleep(0.1)

# Continuous mode, 200Hz, 2G, OSR=512
bus.write_byte_data(ADDR, CTRL1, 0b11011101)

def twos(val):
    return val - 65536 if val > 32767 else val

def read_compass():
    data = bus.read_i2c_block_data(ADDR, DATA, 6)
    x = twos(data[1]<<8 | data[0])
    y = twos(data[3]<<8 | data[2])
    z = twos(data[5]<<8 | data[4])
    return x, y, z

while True:
    x,y,z = read_compass()
    heading = math.degrees(math.atan2(y, x))
    if heading < 0: heading += 360
    print(f"Mag: {x:6d} {y:6d} {z:6d}  Heading: {heading:6.1f}°")
    time.sleep(0.1)
