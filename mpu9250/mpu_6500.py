from smbus2 import SMBus
import time
import math

MPU_ADDR = 0x68

# Registers
PWR_MGMT_1   = 0x6B
ACCEL_XOUT_H = 0x3B
GYRO_XOUT_H  = 0x43
WHO_AM_I    = 0x75

bus = SMBus(1)

def write(reg, val):
    bus.write_byte_data(MPU_ADDR, reg, val)

def read(reg, length):
    return bus.read_i2c_block_data(MPU_ADDR, reg, length)

def twos(val):
    return val - 65536 if val > 32767 else val

# ---- Initialize MPU6500 ----
who = bus.read_byte_data(MPU_ADDR, WHO_AM_I)
print(f"WHO_AM_I = 0x{who:02X}")

if who != 0x70:
    print("Not MPU6500!")
    exit(1)

write(PWR_MGMT_1, 0x00)  # Wake up
time.sleep(0.1)

print("MPU6500 initialized")

# ---- Read functions ----
def read_accel():
    data = read(ACCEL_XOUT_H, 6)
    ax = twos(data[0]<<8 | data[1]) / 16384.0
    ay = twos(data[2]<<8 | data[3]) / 16384.0
    az = twos(data[4]<<8 | data[5]) / 16384.0
    return ax, ay, az

def read_gyro():
    data = read(GYRO_XOUT_H, 6)
    gx = twos(data[0]<<8 | data[1]) / 131.0
    gy = twos(data[2]<<8 | data[3]) / 131.0
    gz = twos(data[4]<<8 | data[5]) / 131.0
    return gx, gy, gz

# ---- Main Loop ----
while True:
    ax, ay, az = read_accel()
    gx, gy, gz = read_gyro()

    print(f"A: {ax:+.3f} {ay:+.3f} {az:+.3f}  |  "
          f"G: {gx:+.2f} {gy:+.2f} {gz:+.2f}")

    time.sleep(0.1)
