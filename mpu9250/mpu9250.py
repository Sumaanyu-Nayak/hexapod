from smbus2 import SMBus
import time
import math

MPU_ADDR = 0x68
MAG_ADDR = 0x0C

# MPU registers
PWR_MGMT_1 = 0x6B
INT_PIN_CFG = 0x37
ACCEL_XOUT_H = 0x3B
GYRO_XOUT_H = 0x43

# Magnetometer registers
AK8963_CNTL1 = 0x0A
AK8963_XOUT_L = 0x03

bus = SMBus(1)

def write(reg, val):
    bus.write_byte_data(MPU_ADDR, reg, val)

def read(reg, length=1):
    return bus.read_i2c_block_data(MPU_ADDR, reg, length)

def twos_complement(val):
    return val - 65536 if val > 32767 else val

# ---- INIT MPU ----
write(PWR_MGMT_1, 0x00)
time.sleep(0.1)

# Enable I2C bypass to access magnetometer
# write(INT_PIN_CFG, 0x02)
# time.sleep(0.1)
# Disable MPU9250 I2C master
write(0x6A, 0x00)
time.sleep(0.05)

# Enable I2C bypass mode
write(0x37, 0x02)
time.sleep(0.05)


# Init magnetometer (AK8963)
bus.write_byte_data(MAG_ADDR, AK8963_CNTL1, 0x16)  # Continuous mode 2 (100Hz, 16-bit)
time.sleep(0.1)

print("MPU9250 Initialized")

def read_accel():
    data = read(ACCEL_XOUT_H, 6)
    ax = twos_complement(data[0] << 8 | data[1]) / 16384.0
    ay = twos_complement(data[2] << 8 | data[3]) / 16384.0
    az = twos_complement(data[4] << 8 | data[5]) / 16384.0
    return ax, ay, az

def read_gyro():
    data = read(GYRO_XOUT_H, 6)
    gx = twos_complement(data[0] << 8 | data[1]) / 131.0
    gy = twos_complement(data[2] << 8 | data[3]) / 131.0
    gz = twos_complement(data[4] << 8 | data[5]) / 131.0
    return gx, gy, gz

def read_mag():
    data = bus.read_i2c_block_data(MAG_ADDR, AK8963_XOUT_L, 6)
    mx = twos_complement(data[1] << 8 | data[0]) * 0.15
    my = twos_complement(data[3] << 8 | data[2]) * 0.15
    mz = twos_complement(data[5] << 8 | data[4]) * 0.15
    return mx, my, mz

# ---- MAIN LOOP ----
while True:
    ax, ay, az = read_accel()
    gx, gy, gz = read_gyro()
    mx, my, mz = read_mag()

    print(f"A: {ax:.2f} {ay:.2f} {az:.2f} | "
          f"G: {gx:.2f} {gy:.2f} {gz:.2f} | "
          f"M: {mx:.1f} {my:.1f} {mz:.1f}")

    time.sleep(0.1)
