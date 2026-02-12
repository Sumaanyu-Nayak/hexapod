import serial
import pynmea2
import time

# -------- CONFIG --------
GPS_PORT = "/dev/ttyAMA0"
GPS_BAUD = 9600

LORA_PORT = "/dev/ttyUSB0"
LORA_BAUD = 9600     # change to 115200 if Reyax still default

DEST_ADDR = 2        # LoRa receiver address
SEND_INTERVAL = 2    # seconds

# -------- OPEN SERIAL PORTS --------
gps = serial.Serial(GPS_PORT, GPS_BAUD, timeout=1)
lora = serial.Serial(LORA_PORT, LORA_BAUD, timeout=1)

time.sleep(1)

print("📡 GPS → LoRa transmitter started")

# -------- HELPERS --------
def send_lora(payload: str):
    cmd = f"AT+SEND={DEST_ADDR},{len(payload)},{payload}\r\n"
    lora.write(cmd.encode())
    print("➡️ LoRa TX:", payload)

def nmea_to_decimal(coord, direction):
    if not coord:
        return None
    degrees = int(coord[:2])
    minutes = float(coord[2:])
    value = degrees + minutes / 60
    if direction in ("S", "W"):
        value *= -1
    return round(value, 6)

# -------- MAIN LOOP --------
last_sent = 0

while True:
    try:
        line = gps.readline().decode(errors="ignore").strip()

        if line.startswith("$GNRMC"):
            msg = pynmea2.parse(line)

            lat = nmea_to_decimal(msg.lat, msg.lat_dir)
            lon = nmea_to_decimal(msg.lon, msg.lon_dir)
            # alt = msg.altitude
            print(f"📍 GPS: lat={lat}, lon={lon},")

            if lat and lon and (time.time() - last_sent > SEND_INTERVAL):
                payload = f"{lat},{lon}"
                send_lora(payload)
                last_sent = time.time()

    except pynmea2.ParseError:
        continue
    except Exception as e:
        print("Error:", e)
        time.sleep(1)


