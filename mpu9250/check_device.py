from smbus2 import SMBus
import time

def scan_i2c():
    """Scan for all I2C devices on bus 1"""
    bus = SMBus(1)
    devices = []
    print("Scanning I2C bus 1...")
    print("-" * 40)
    
    for addr in range(0x03, 0x78):
        try:
            bus.read_byte(addr)
            devices.append(addr)
            print(f"Found device at address: 0x{addr:02X}")
        except:
            pass
    
    print("-" * 40)
    if devices:
        print(f"Found {len(devices)} device(s)")
    else:
        print("No I2C devices found!")
    
    return devices

def check_mpu(addr):
    """Check which MPU device is at the specified address"""
    bus = SMBus(1)
    WHO_AM_I = 0x75
    
    print(f"\nChecking address 0x{addr:02X}...")
    print("-" * 40)
    
    try:
        who = bus.read_byte_data(addr, WHO_AM_I)
        print(f"WHO_AM_I register: 0x{who:02X}")
        
        if who == 0x71:
            print("✓ MPU9250 detected (9-axis: accel + gyro + mag)!")
            return "MPU9250"
        elif who == 0x70:
            print("✓ MPU6500 detected (6-axis: accel + gyro)!")
            return "MPU6500"
        elif who == 0x68:
            print("✓ MPU6050 detected (6-axis: accel + gyro)!")
            return "MPU6050"
        elif who == 0x73:
            print("✓ MPU9255 detected (9-axis: accel + gyro + mag)!")
            return "MPU9255"
        else:
            print(f"⚠ Unknown device (WHO_AM_I = 0x{who:02X})")
            return None
    except Exception as e:
        print(f"✗ Error reading from address 0x{addr:02X}: {e}")
        return None

def check_magnetometer(mpu_addr):
    """Check if magnetometer (AK8963) is accessible via MPU9250"""
    bus = SMBus(1)
    
    print(f"\nChecking for magnetometer (AK8963)...")
    print("-" * 40)
    
    try:
        # Enable I2C master mode and set up bypass
        bus.write_byte_data(mpu_addr, 0x6A, 0x00)  # Disable I2C master
        time.sleep(0.01)
        bus.write_byte_data(mpu_addr, 0x37, 0x02)  # Enable bypass mode
        time.sleep(0.01)
        
        # Try to read magnetometer WHO_AM_I at address 0x0C
        mag_who = bus.read_byte_data(0x0C, 0x00)
        print(f"Magnetometer WHO_AM_I: 0x{mag_who:02X}")
        
        if mag_who == 0x48:
            print("✓ AK8963 magnetometer detected!")
            return True
        else:
            print(f"⚠ Unknown magnetometer (expected 0x48)")
            return False
            
    except Exception as e:
        print(f"✗ Could not detect magnetometer: {e}")
        print("  (This is normal for MPU6500/MPU6050)")
        return False

if __name__ == "__main__":
    # Scan for all devices
    devices = scan_i2c()
    
    # Check specific addresses for MPU
    print("\n" + "=" * 40)
    device_0x68 = check_mpu(0x68)
    
    print("\n" + "=" * 40)
    device_0x69 = check_mpu(0x69)
    
    # Check for magnetometer if MPU9250/MPU9255 detected
    print("\n" + "=" * 40)
    if device_0x68 in ["MPU9250", "MPU9255"]:
        check_magnetometer(0x68)
    elif device_0x69 in ["MPU9250", "MPU9255"]:
        check_magnetometer(0x69)
