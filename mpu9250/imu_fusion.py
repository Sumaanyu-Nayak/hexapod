from smbus2 import SMBus
from ahrs.filters import Madgwick
import numpy as np
import time
import math

bus = SMBus(1)

MPU = 0x68
QMC = 0x0D

# MPU registers
PWR = 0x6B
ACC = 0x3B
GYR = 0x43

bus.write_byte_data(MPU, PWR, 0x00)
time.sleep(0.1)

# QMC setup
bus.write_byte_data(QMC, 0x0A, 0x80)
time.sleep(0.1)
bus.write_byte_data(QMC, 0x09, 0b11011101)

def twos(v): return v-65536 if v>32767 else v

def read_mpu():
    a = bus.read_i2c_block_data(MPU, ACC, 6)
    g = bus.read_i2c_block_data(MPU, GYR, 6)

    ax = twos(a[0]<<8|a[1])/16384
    ay = twos(a[2]<<8|a[3])/16384
    az = twos(a[4]<<8|a[5])/16384

    gx = twos(g[0]<<8|g[1])*math.pi/180/131
    gy = twos(g[2]<<8|g[3])*math.pi/180/131
    gz = twos(g[4]<<8|g[5])*math.pi/180/131

    return np.array([ax,ay,az]), np.array([gx,gy,gz])

def read_mag():
    d = bus.read_i2c_block_data(QMC, 0x00, 6)
    mx = twos(d[1]<<8|d[0])
    my = twos(d[3]<<8|d[2])
    mz = twos(d[5]<<8|d[4])
    return np.array([mx,my,mz])

filt = Madgwick()
q = np.array([1.0,0,0,0])

while True:
    acc, gyro = read_mpu()
    mag = read_mag()

    q = filt.updateMARG(q, gyr=gyro, acc=acc, mag=mag)

    w,x,y,z = q
    roll = math.degrees(math.atan2(2*(w*x+y*z), 1-2*(x*x+y*y)))
    pitch = math.degrees(math.asin(2*(w*y - z*x)))
    yaw = math.degrees(math.atan2(2*(w*z+x*y), 1-2*(y*y+z*z)))

    print(f"Roll:{roll:6.1f}  Pitch:{pitch:6.1f}  Yaw:{yaw:6.1f}")
    time.sleep(0.05)
