import serial
ser = serial.Serial('/dev/ttyAMA0', 9600, timeout=1)
# ser.write(b'hello\n')
while True:
    print(ser.readline())
ser.close()
