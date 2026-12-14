from __future__ import annotations

import time

from rclpy.node import Node
from std_msgs.msg import Bool, Float32, String, UInt8

from simuone_system_manager.models.robot_state import RobotState


class BatteryManager:
    def __init__(
        self,
        node: Node,
        state: RobotState,
        timeout_seconds: float = 10.0,
    ) -> None:
        self.node = node
        self.state = state
        self.timeout_seconds = timeout_seconds
        self.last_message_time = 0.0

        self.percent_subscription = self.node.create_subscription(
            UInt8,
            "/simuone/battery/percent",
            self.percent_callback,
            10,
        )

        self.voltage_subscription = self.node.create_subscription(
            Float32,
            "/simuone/battery/voltage",
            self.voltage_callback,
            10,
        )

        self.current_subscription = self.node.create_subscription(
            Float32,
            "/simuone/battery/current",
            self.current_callback,
            10,
        )

        self.temperature_subscription = self.node.create_subscription(
            Float32,
            "/simuone/battery/temperature",
            self.temperature_callback,
            10,
        )

        self.charging_subscription = self.node.create_subscription(
            Bool,
            "/simuone/battery/charging",
            self.charging_callback,
            10,
        )

        self.status_subscription = self.node.create_subscription(
            String,
            "/simuone/battery/status",
            self.status_callback,
            10,
        )

        self.health_timer = self.node.create_timer(
            2.0,
            self.health_check,
        )

        self.node.get_logger().info("Battery Manager started")

    def mark_connected(self) -> None:
        self.last_message_time = time.monotonic()

        with self.state.lock():
            self.state.battery.connected = True

    def percent_callback(self, msg: UInt8) -> None:
        self.mark_connected()

        percent = max(0, min(100, int(msg.data)))

        self.node.get_logger().info(
            f"Battery percentage updated: {percent}%"
        )

        with self.state.lock():
            self.state.battery.percent = percent

            if percent <= 10:
                self.state.battery.last_error = "CRITICAL_BATTERY"
            elif percent <= 20:
                self.state.battery.last_error = "LOW_BATTERY"
            elif self.state.battery.last_error in {
                "LOW_BATTERY",
                "CRITICAL_BATTERY",
            }:
                self.state.battery.last_error = "NONE"

    def voltage_callback(self, msg: Float32) -> None:
        self.mark_connected()

        with self.state.lock():
            self.state.battery.voltage = max(
                0.0,
                float(msg.data),
            )

    def current_callback(self, msg: Float32) -> None:
        self.mark_connected()

        with self.state.lock():
            self.state.battery.current = float(msg.data)

    def temperature_callback(self, msg: Float32) -> None:
        self.mark_connected()

        temperature = float(msg.data)

        with self.state.lock():
            self.state.battery.temperature = temperature

            if temperature >= 60.0:
                self.state.battery.last_error = (
                    "CRITICAL_TEMPERATURE"
                )
            elif temperature >= 50.0:
                self.state.battery.last_error = (
                    "HIGH_TEMPERATURE"
                )

    def charging_callback(self, msg: Bool) -> None:
        self.mark_connected()

        with self.state.lock():
            self.state.battery.charging = bool(msg.data)

    def status_callback(self, msg: String) -> None:
        self.mark_connected()

        status = msg.data.strip()

        if not status:
            return

        parts = status.split(" ", 1)
        key = parts[0].upper()
        value = parts[1].strip() if len(parts) > 1 else ""

        with self.state.lock():
            if key == "ERROR":
                self.state.battery.last_error = (
                    value or "UNKNOWN"
                )

            elif key == "CLEAR_ERROR":
                self.state.battery.last_error = "NONE"

            elif key == "DISCONNECTED":
                self.state.battery.connected = False

    def health_check(self) -> None:
        if self.last_message_time == 0.0:
            return

        message_age = (
            time.monotonic() - self.last_message_time
        )

        if message_age <= self.timeout_seconds:
            return

        with self.state.lock():
            self.state.battery.connected = False
            self.state.battery.charging = False
