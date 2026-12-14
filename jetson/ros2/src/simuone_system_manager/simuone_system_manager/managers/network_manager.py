from __future__ import annotations

import socket
import subprocess
import time

from simuone_system_manager.models.robot_state import RobotState


class NetworkManager:
    def __init__(self, state: RobotState) -> None:
        self.state = state

    def update(self) -> None:
        wifi_ssid = self._get_wifi_ssid()
        ip_address = self._get_ip_address()

        with self.state.lock():
            self.state.network.wifi_connected = (
                wifi_ssid != "DISCONNECTED"
            )
            self.state.network.wifi_ssid = wifi_ssid
            self.state.network.ip_address = ip_address
            self.state.network.jetson_connected = True
            self.state.network.usb_ready = True

    def get_time(self) -> tuple[int, int]:
        current_time = time.localtime()
        return current_time.tm_hour, current_time.tm_min

    def _get_wifi_ssid(self) -> str:
        try:
            result = subprocess.run(
                [
                    "nmcli",
                    "-t",
                    "-f",
                    "ACTIVE,SSID",
                    "dev",
                    "wifi",
                ],
                capture_output=True,
                text=True,
                timeout=3,
                check=False,
            )

            for line in result.stdout.splitlines():
                if line.startswith("yes:"):
                    ssid = line.split(":", 1)[1].strip()
                    return ssid or "CONNECTED"

        except Exception:
            pass

        return "DISCONNECTED"

    def _get_ip_address(self) -> str:
        try:
            result = subprocess.run(
                ["hostname", "-I"],
                capture_output=True,
                text=True,
                timeout=3,
                check=False,
            )

            addresses = result.stdout.strip().split()

            for address in addresses:
                if not address.startswith("127."):
                    return address

        except Exception:
            pass

        try:
            hostname = socket.gethostname()
            addresses = socket.gethostbyname_ex(hostname)[2]

            for address in addresses:
                if not address.startswith("127."):
                    return address

        except Exception:
            pass

        return "NO_IP"
