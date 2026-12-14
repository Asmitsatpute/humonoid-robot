import json
from getpass import getpass
from http.cookiejar import CookieJar
from urllib.parse import urlencode
from urllib.request import Request, build_opener, HTTPCookieProcessor

BASE = "http://127.0.0.1:5000"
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

print("\nSIMU ONE CONNECTED")
print("1 = CLAP 1 (OPEN)")
print("2 = CLAP 2 (CLOSE)")
print("q = QUIT")

commands = {
    "1": "batch 3 57 12 80",
    "2": "batch 3 15 12 102",
}

while True:
    choice = input("\nEnter 1, 2 or q: ").strip().lower()

    if choice == "q":
        break

    if choice not in commands:
        print("Invalid choice")
        continue

    req = Request(
        BASE + "/cmd",
        data=json.dumps({"cmd": commands[choice]}).encode(),
        headers={"Content-Type": "application/json"},
        method="POST"
    )

    try:
        with client.open(req, timeout=10) as response:
            result = json.load(response)
        print(result.get("reply", result))
    except Exception as error:
        print("ERROR:", error)
