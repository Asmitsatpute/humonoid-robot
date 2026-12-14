import json
import time
from pathlib import Path
from getpass import getpass
from http.cookiejar import CookieJar
from urllib.parse import urlencode
from urllib.request import Request, build_opener, HTTPCookieProcessor

BASE = "http://127.0.0.1:5000"
FOLDER = Path.home() / "simuone_ai_ws"
DELAY = 2.0

# Load your saved poses
with open(FOLDER / "clap1.json") as f:
    clap1 = json.load(f)["clap1"]

with open(FOLDER / "clap2.json") as f:
    clap2 = json.load(f)["clap2"]

# Only the two recorded elbow channels are changed.
assert set(clap1) == set(clap2) == {str(i) for i in range(16)}
assert {
    int(ch) for ch in clap1
    if clap1[ch]["target"] != clap2[ch]["target"]
} == {3, 12}, "Unexpected servo differences"

def command_for(pose):
    values = [int(pose[str(ch)]["target"]) for ch in (3, 12)]
    if not all(0 <= angle <= 180 for angle in values):
        raise ValueError("Invalid servo angle")
    return f"batch 3 {values[0]} 12 {values[1]}"

OPEN = command_for(clap1)
CLOSE = command_for(clap2)

client = build_opener(HTTPCookieProcessor(CookieJar()))

username = input("Dashboard username: ")
password = getpass("Dashboard password: ")

login = Request(
    BASE + "/",
    data=urlencode({
        "username": username,
        "password": password
    }).encode()
)

with client.open(login, timeout=10) as response:
    if not response.geturl().rstrip("/").endswith("/motion"):
        raise SystemExit("Dashboard login failed")

def move(command):
    req = Request(
        BASE + "/cmd",
        data=json.dumps({"cmd": command}).encode(),
        headers={"Content-Type": "application/json"},
        method="POST"
    )

    with client.open(req, timeout=10) as response:
        result = json.load(response)

    reply = str(result.get("reply", ""))
    print(reply)

    if "OK batch 2 servos" not in reply:
        raise RuntimeError("Pico did not confirm the movement")

count = input("How many claps? [3]: ").strip()
count = int(count) if count else 3

if not 1 <= count <= 10:
    raise SystemExit("Choose between 1 and 10 claps")

print("\nSIMU ONE CLAPPING")
print("OPEN :", OPEN)
print("CLOSE:", CLOSE)
print("Keep the dashboard STOP button accessible.")
print("Starting in 3 seconds...")
time.sleep(3)

try:
    # Begin at Clap 1
    print("\nMoving to CLAP 1")
    move(OPEN)
    time.sleep(DELAY)

    for i in range(count):
        print(f"\nCLAP {i + 1}/{count}")

        print("Closing hands...")
        move(CLOSE)
        time.sleep(DELAY)

        print("Opening hands...")
        move(OPEN)
        time.sleep(DELAY)

    print("\nCLAPPING COMPLETED!")

except KeyboardInterrupt:
    print("\nLoop interrupted. No further commands will be sent.")
    print("Use dashboard STOP if a movement is still running.")

except Exception as error:
    print("\nClapping halted:", error)
    print("Use dashboard STOP if necessary.")
