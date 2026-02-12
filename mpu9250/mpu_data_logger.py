from smbus2 import SMBus
import time
import csv
from datetime import datetime

MPU_ADDR = 0x68

# Registers
PWR_MGMT_1   = 0x6B
ACCEL_XOUT_H = 0x3B
GYRO_XOUT_H  = 0x43
TEMP_OUT_H   = 0x41
WHO_AM_I     = 0x75

bus = SMBus(1)

def write(reg, val):
    bus.write_byte_data(MPU_ADDR, reg, val)

def read(reg, length):
    return bus.read_i2c_block_data(MPU_ADDR, reg, length)

def twos(val):
    return val - 65536 if val > 32767 else val

# ---- Initialize MPU6500 ----
print("Initializing MPU6500...")
try:
    who = bus.read_byte_data(MPU_ADDR, WHO_AM_I)
    print(f"WHO_AM_I = 0x{who:02X}")
    
    if who == 0x70:
        print("MPU6500 detected")
    elif who == 0x71:
        print("MPU9250 detected")
    else:
        print(f"Warning: Unexpected device ID 0x{who:02X}")
    
    write(PWR_MGMT_1, 0x00)  # Wake up
    time.sleep(0.1)
    print("Device initialized successfully\n")
except Exception as e:
    print(f"Error initializing device: {e}")
    exit(1)

# ---- Read functions ----
def read_accel():
    """Read accelerometer data in g's"""
    data = read(ACCEL_XOUT_H, 6)
    ax = twos(data[0]<<8 | data[1]) / 16384.0
    ay = twos(data[2]<<8 | data[3]) / 16384.0
    az = twos(data[4]<<8 | data[5]) / 16384.0
    return ax, ay, az

def read_gyro():
    """Read gyroscope data in degrees/second"""
    data = read(GYRO_XOUT_H, 6)
    gx = twos(data[0]<<8 | data[1]) / 131.0
    gy = twos(data[2]<<8 | data[3]) / 131.0
    gz = twos(data[4]<<8 | data[5]) / 131.0
    return gx, gy, gz

def read_temp():
    """Read temperature in Celsius"""
    data = read(TEMP_OUT_H, 2)
    temp_raw = twos(data[0]<<8 | data[1])
    temp_c = (temp_raw / 326.8) + 25.0
    return temp_c

# ---- Data logging setup ----
DURATION = 15 * 60  # 15 minutes in seconds
SAMPLE_RATE = 10    # Hz (10 samples per second)
SAMPLE_INTERVAL = 1.0 / SAMPLE_RATE

# Create CSV filename with timestamp
csv_filename = f"mpu6500_data_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"

print(f"Starting data logging to: {csv_filename}")
print(f"Duration: {DURATION/60:.0f} minutes")
print(f"Sample rate: {SAMPLE_RATE} Hz")
print(f"Expected samples: ~{DURATION * SAMPLE_RATE}")
print("-" * 60)

# Create CSV file and write header
with open(csv_filename, 'w', newline='') as csvfile:
    writer = csv.writer(csvfile)
    writer.writerow(['timestamp', 'time_seconds', 
                     'accel_x_g', 'accel_y_g', 'accel_z_g',
                     'gyro_x_dps', 'gyro_y_dps', 'gyro_z_dps',
                     'temp_c'])
    
    start_time = time.time()
    sample_count = 0
    
    try:
        while True:
            current_time = time.time()
            elapsed = current_time - start_time
            
            # Check if duration exceeded
            if elapsed >= DURATION:
                break
            
            # Read sensor data
            ax, ay, az = read_accel()
            gx, gy, gz = read_gyro()
            temp = read_temp()
            
            # Get timestamp
            timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S.%f')[:-3]
            
            # Write to CSV
            writer.writerow([timestamp, f"{elapsed:.3f}",
                           f"{ax:.6f}", f"{ay:.6f}", f"{az:.6f}",
                           f"{gx:.3f}", f"{gy:.3f}", f"{gz:.3f}",
                           f"{temp:.2f}"])
            
            sample_count += 1
            
            # Print progress every 100 samples
            if sample_count % 100 == 0:
                progress = (elapsed / DURATION) * 100
                print(f"Progress: {progress:.1f}% | Samples: {sample_count} | "
                      f"Time: {elapsed/60:.1f}/{DURATION/60:.0f} min")
            
            # Sleep to maintain sample rate
            next_sample_time = start_time + (sample_count * SAMPLE_INTERVAL)
            sleep_time = next_sample_time - time.time()
            if sleep_time > 0:
                time.sleep(sleep_time)
    
    except KeyboardInterrupt:
        print("\n\nLogging stopped by user")
    
    except Exception as e:
        print(f"\n\nError during logging: {e}")
    
    finally:
        end_time = time.time()
        total_time = end_time - start_time
        
        print("\n" + "=" * 60)
        print("Data logging completed!")
        print(f"File: {csv_filename}")
        print(f"Total samples: {sample_count}")
        print(f"Duration: {total_time/60:.2f} minutes")
        print(f"Actual sample rate: {sample_count/total_time:.2f} Hz")
        print("=" * 60)
