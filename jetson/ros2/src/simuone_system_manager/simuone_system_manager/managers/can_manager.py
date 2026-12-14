from __future__ import annotations

import time

from rclpy.node import Node
from std_msgs.msg import String

from simuone_system_manager.models.robot_state import RobotState


class CanManager:
    def __init__(self, node: Node, state: RobotState) -> None:
        self.node = node
        self.state = state
        self.last_message_time = 0.0

        self.subscription = self.node.create_subscription(
            String,
            "/simuone/can_status",
            self.status_callback,
            10,
        )

        self.timer = self.node.create_timer(
            2.0,
            self.health_check,
        )

        self.node.get_logger().info("CAN Manager started")

    def status_callback(self, msg: String) -> None:
        message = msg.data.strip()

        if not message:
            return

        self.last_message_time = time.monotonic()

        parts = message.split(" ", 1)
        key = parts[0].upper()
        value = parts[1].strip() if len(parts) > 1 else ""

        with self.state.lock():
            self.state.can.connected = True

            if key == "INTERFACE":
                self.state.can.interface_name = value or "can0"

            elif key == "STATE":
                self.state.can.bus_state = value or "UNKNOWN"
                self.state.can.interface_up = (
                    value.upper() in {"UP", "ACTIVE", "READY"}
                )

            elif key == "BITRATE":
                try:
                    self.state.can.bitrate = int(value)
                except ValueError:
                    pass

            elif key == "RX":
                try:
                    self.state.can.rx_count = int(value)
                except ValueError:
                    pass

            elif key == "TX":
                try:
                    self.state.can.tx_count = int(value)
                except ValueError:
                    pass

            elif key == "ERRORS":
                try:
                    self.state.can.error_count = int(value)
                except ValueError:
                    pass

            elif key == "LAST":
                self.state.can.last_message = value or "NONE"

            elif key == "ERROR":
                self.state.can.last_error = value or "UNKNOWN"

    def health_check(self) -> None:
        if self.last_message_time == 0.0:
            return

        if time.monotonic() - self.last_message_time <= 5.0:
            return

        with self.state.lock():
            self.state.can.connected = False
            self.state.can.interface_up = False
            self.state.can.bus_state = "OFFLINE"
