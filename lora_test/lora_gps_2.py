import serial
import time

# -------- CONFIG --------
GPS_PORT = "/dev/ttyAMA0"
GPS_BAUD = 9600

LORA_PORT = "/dev/ttyUSB0"
LORA_BAUD = 9600      # must match Reyax baud

DEST_ADDR = 2
SEND_INTERVAL = 2     # seconds

# -------- SERIAL --------
gps = serial.Serial(GPS_PORT, GPS_BAUD, timeout=1)
lora = serial.Serial(LORA_PORT, LORA_BAUD, timeout=1)

time.sleep(1)
print("📡 GPS → LoRa (raw NMEA parsing) started")

# -------- HELPERS --------
def nmea_to_decimal(coord, direction):
    if not coord:
        return None

    if direction in ("N", "S"):
        deg = int(coord[:2])
        minutes = float(coord[2:])
    else:  # E or W
        deg = int(coord[:3])
        minutes = float(coord[3:])

    value = deg + minutes / 60
    if direction in ("S", "W"):
        value *= -1

    return round(value, 6)

def send_lora(payload):
    cmd = f"AT+SEND={DEST_ADDR},{len(payload)},{payload}\r\n"
    lora.write(cmd.encode())
    print("➡️ LoRa TX:", payload)

# -------- MAIN LOOP --------
last_sent = 0

while True:
    try:
        line = gps.readline().decode(errors="ignore").strip()

        # Use GNRMC for lat/lon
        if line.startswith("$GNRMC"):
            parts = line.split(",")

            status = parts[2]  # A = valid, V = invalid
            if status != "A":
                continue

            raw_lat = parts[3]
            lat_dir = parts[4]
            raw_lon = parts[5]
            lon_dir = parts[6]

            lat = nmea_to_decimal(raw_lat, lat_dir)
            lon = nmea_to_decimal(raw_lon, lon_dir)

            if lat and lon:
                print(f"📍 GPS: lat={lat}, lon={lon}")

                if time.time() - last_sent >= SEND_INTERVAL:
                    payload = f"{lat},{lon}"
                    send_lora(payload)
                    last_sent = time.time()

    except Exception as e:
        print("Error:", e)
        time.sleep(1)
