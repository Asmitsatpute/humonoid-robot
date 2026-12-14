from __future__ import annotations

import time

from rclpy.node import Node
from std_msgs.msg import String

from simuone_system_manager.models.robot_state import RobotState


class Stm32Manager:
    def __init__(self, node: Node, state: RobotState) -> None:
        self.node = node
        self.state = state
        self.last_message_time = 0.0

        self.subscription = self.node.create_subscription(
            String,
            "/simuone/stm32_status",
            self.status_callback,
            10,
        )

        self.health_timer = self.node.create_timer(
            2.0,
            self.health_check,
        )

        self.node.get_logger().info("STM32 Manager started")

    def status_callback(self, msg: String) -> None:
        message = msg.data.strip()

        if not message:
            return

        self.last_message_time = time.monotonic()

        parts = message.split(" ", 1)
        key = parts[0].upper()
        value = parts[1].strip() if len(parts) > 1 else ""

        with self.state.lock():
            self.state.stm32.connected = True
            self.state.stm32.communication = "ONLINE"
            self.state.stm32.heartbeat_active = True

            if key == "CONTROLLER":
                self.state.stm32.controller_id = value or "UNKNOWN"

            elif key == "FIRMWARE":
                self.state.stm32.firmware_version = value or "UNKNOWN"

            elif key == "COMMUNICATION":
                communication = value.upper() or "UNKNOWN"
                self.state.stm32.communication = communication
                self.state.stm32.connected = communication in {
                    "ONLINE",
                    "CONNECTED",
                    "READY",
                }

            elif key == "HEARTBEAT":
                self.state.stm32.heartbeat_active = (
                    value.upper() in {"ACTIVE", "OK", "READY"}
                )

            elif key == "MOTOR_POWER":
                self.state.stm32.motor_power_enabled = (
                    value.upper() in {"ENABLED", "ON"}
                )

            elif key == "ESTOP":
                self.state.stm32.emergency_stop = (
                    value.upper() in {"ACTIVE", "PRESSED", "ON"}
                )

            elif key == "LAST":
                self.state.stm32.last_message = value or "NONE"

            elif key == "ERROR":
                self.state.stm32.last_error = value or "UNKNOWN"

    def health_check(self) -> None:
        if self.last_message_time == 0.0:
            return

        if time.monotonic() - self.last_message_time <= 5.0:
            return

        with self.state.lock():
            self.state.stm32.connected = False
            self.state.stm32.communication = "OFFLINE"
            self.state.stm32.heartbeat_active = False
            self.state.stm32.motor_power_enabled = False
