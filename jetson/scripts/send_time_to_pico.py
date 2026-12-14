import serial
import time
from datetime import datetime

PORT = "/dev/ttyACM0"
BAUD = 115200

ser = serial.Serial(PORT, BAUD, timeout=1)
time.sleep(2)

while True:
    now = datetime.now()
    msg = f"TIME {now.hour} {now.minute}\n"
    ser.write(msg.encode())
    print(msg.strip())
    time.sleep(1)
