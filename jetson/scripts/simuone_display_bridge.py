import serial
import time
import subprocess
from datetime import datetime

PORT = "/dev/ttyACM0"
BAUD = 115200


def run(cmd):
    try:
        return subprocess.check_output(cmd, shell=True, text=True).strip()
    except Exception:
        return ""


def get_ssid():
    ssid = run("nmcli -t -f active,ssid dev wifi | grep '^yes' | cut -d: -f2")
    return ssid if ssid else "UNKNOWN"


def get_ip():
    ip = run("ip -4 addr show enP8p1s0 | grep -oP '(?<=inet\\s)\\d+(\\.\\d+){3}'")
    return ip if ip else "0.0.0.0"

ser = serial.Serial(PORT, BAUD, timeout=1)

print("=" * 45)
print("      SIMU-ONE DISPLAY BRIDGE")
print("=" * 45)
print(f"Port : {PORT}")
print("Connecting to Pico...")
time.sleep(2)
print("Connected.\n")

last = {}

while True:
    now = datetime.now()

    current = {
        "TIME": f"TIME {now.hour} {now.minute}",
        "WIFI": f"WIFI {get_ssid()}",
        "IP": f"IP {get_ip()}",
        "JETSON": "JETSON CONNECTED",
        "USB": "USB READY",
    }

    for key, value in current.items():
        if last.get(key) != value:
            ser.write((value + "\n").encode())
            ser.flush()
            print(value)
            last[key] = value

    time.sleep(1)
