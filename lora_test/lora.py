import serial
import threading
import sys
import time

# 🔧 Change this if needed
SERIAL_PORT = "/dev/ttyUSB0"   # USB-to-UART Reyax
BAUD_RATE = 9600               # Must match Reyax baud

def read_from_lora(ser):
    while True:
        try:
            if ser.in_waiting:
                data = ser.readline().decode(errors="ignore")
                print(data, end="")
        except Exception as e:
            print("Read error:", e)
            break

def write_to_lora(ser):
    while True:
        try:
            cmd = sys.stdin.readline().strip()
            if cmd:
                ser.write((cmd + "\r\n").encode())
        except Exception as e:
            print("Write error:", e)
            break


def main():
    print("🔧 Reyax LoRa USB-UART Serial Bridge")
    print("Type AT commands and press Enter\n")

    ser = serial.Serial(
        SERIAL_PORT,
        BAUD_RATE,
        timeout=0.1
    )

    time.sleep(1)

    # Start threads
    threading.Thread(target=read_from_lora, args=(ser,), daemon=True).start()
    threading.Thread(target=write_to_lora, args=(ser,), daemon=True).start()

    # Keep alive
    while True:
        time.sleep(1)

if __name__ == "__main__":
    main()
