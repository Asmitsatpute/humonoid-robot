import glob
import threading
import time
from typing import Callable, Optional

import serial
from serial import SerialException


class PicoSerialManager:
    def __init__(
        self,
        baud_rate: int = 115200,
        logger: Optional[Callable[[str], None]] = None,
    ) -> None:
        self.baud_rate = baud_rate
        self.logger = logger

        self.connection: Optional[serial.Serial] = None
        self.port_name: Optional[str] = None

        self._lock = threading.Lock()

    def _log(self, message: str) -> None:
        if self.logger is not None:
            self.logger(message)

    def find_port(self) -> Optional[str]:
        ports = sorted(glob.glob("/dev/ttyACM*"))

        if not ports:
            return None

        return ports[0]

    def connect(self) -> bool:
        port = self.find_port()

        if port is None:
            self._log("Pico serial port not found")
            return False

        try:
            with self._lock:
                self._close_without_lock()

                self.connection = serial.Serial(
                    port=port,
                    baudrate=self.baud_rate,
                    timeout=0,
                    write_timeout=1,
                )

                self.port_name = port

            time.sleep(1)

            self._log(f"Connected to Pico on {port}")
            return True

        except (SerialException, OSError) as error:
            self.connection = None
            self.port_name = None

            self._log(
                f"Could not open Pico serial port: {error}"
            )

            return False

    def ensure_connection(self) -> bool:
        current_port = self.find_port()

        if current_port is None:
            if self.connection is not None:
                self._log("Pico disconnected")
                self.close()

            return False

        if self.connection is None:
            return self.connect()

        if not self.connection.is_open:
            return self.connect()

        if current_port != self.port_name:
            return self.connect()

        return True

    def send(self, command: str) -> bool:
        command = command.strip()

        if not command:
            return False

        if not self.ensure_connection():
            return False

        try:
            with self._lock:
                if self.connection is None:
                    return False

                self.connection.write(
                    f"{command}\n".encode("utf-8")
                )

                self.connection.flush()

            return True

        except (SerialException, OSError) as error:
            self._log(f"Serial write failed: {error}")
            self.close()
            return False

    def read_available(self) -> list[str]:
        responses: list[str] = []

        connection = self.connection

        if connection is None or not connection.is_open:
            return responses

        try:
            with self._lock:
                while connection.in_waiting > 0:
                    response = connection.readline().decode(
                        "utf-8",
                        errors="ignore",
                    ).strip()

                    if response:
                        responses.append(response)

        except (SerialException, OSError) as error:
            self._log(f"Serial read failed: {error}")
            self.close()

        return responses

    def _close_without_lock(self) -> None:
        if self.connection is not None:
            try:
                self.connection.close()
            except Exception:
                pass

        self.connection = None
        self.port_name = None

    def close(self) -> None:
        with self._lock:
            self._close_without_lock()

    @property
    def connected(self) -> bool:
        return (
            self.connection is not None
            and self.connection.is_open
        )
