from __future__ import annotations

import time

from rclpy.node import Node
from std_msgs.msg import String

from simuone_system_manager.managers.display_manager import DisplayManager
from simuone_system_manager.models.robot_state import RobotState


class VisionManager:
    def __init__(
        self,
        node: Node,
        state: RobotState,
        display: DisplayManager,
        database_count: int = 27,
    ) -> None:
        self.node = node
        self.state = state
        self.display = display

        self.last_message_time = 0.0
        self.last_identity = ""
        self.greeting_active = False

        with self.state.lock():
            self.state.vision.database_count = database_count

        self.identity_subscription = self.node.create_subscription(
            String,
            "/simuone/guest_identity",
            self.identity_callback,
            10,
        )

        self.greeting_done_subscription = self.node.create_subscription(
            String,
            "/simuone/greeting_done",
            self.greeting_done_callback,
            10,
        )

        # Motion publisher
        self.motion_publisher = self.node.create_publisher(
            String,
            "/simuone/motion/command",
            10,
        )

        self.health_timer = self.node.create_timer(
            2.0,
            self.health_check,
        )

        self.node.get_logger().info(
            "Vision Manager started"
        )

    def identity_callback(self, msg: String) -> None:
        identity = msg.data.strip()

        if not identity:
            return

        self.last_message_time = time.monotonic()

        with self.state.lock():
            self.state.vision.camera_connected = True
            self.state.vision.frames_active = True
            self.state.vision.recognition_ready = True

        if identity in (
            "Camera Offline",
            "Camera Read Failed",
        ):
            with self.state.lock():
                self.state.vision.camera_connected = False
                self.state.vision.frames_active = False
                self.state.vision.recognition_ready = False
                self.state.vision.face_detected = False

            return

        if identity == "No Face":
            with self.state.lock():
                self.state.vision.face_detected = False

            if not self.greeting_active:
                self.last_identity = ""

            return

        with self.state.lock():
            self.state.vision.face_detected = True

        # ------------------------------
        # Known employee
        # ------------------------------
        if identity.startswith("Welcome "):
            name = identity[len("Welcome "):].strip()

            if not name:
                return

            with self.state.lock():
                self.state.vision.last_guest = name

            if (
                not self.greeting_active
                and identity != self.last_identity
            ):
                if self.display.show_known_guest(name):

                    motion = String()
                    motion.data = "hii"
                    self.motion_publisher.publish(motion)

                    self.last_identity = identity
                    self.greeting_active = True

                    with self.state.lock():
                        self.state.greeting.active = True
                        self.state.greeting.identity = identity
                        self.state.greeting.greeting = "Welcome"
                        self.state.greeting.name = name

                    self.node.get_logger().info(
                        f"Guest screen opened for {name}"
                    )

            return

        # ------------------------------
        # Unknown guest
        # ------------------------------
        if identity.startswith("Unknown"):
            with self.state.lock():
                self.state.vision.last_guest = "UNKNOWN"

            if (
                not self.greeting_active
                and identity != self.last_identity
            ):
                if self.display.show_unknown_guest():

                    motion = String()
                    motion.data = "namaste"
                    self.motion_publisher.publish(motion)

                    self.last_identity = identity
                    self.greeting_active = True

                    with self.state.lock():
                        self.state.greeting.active = True
                        self.state.greeting.identity = identity
                        self.state.greeting.greeting = "Namaste"
                        self.state.greeting.name = ""

                    self.node.get_logger().info(
                        "Unknown guest screen opened"
                    )

    def greeting_done_callback(self, msg: String) -> None:
        event = msg.data.strip().lower()

        valid_events = {
            "done",
            "complete",
            "completed",
            "greeting_done",
        }

        if event not in valid_events:
            return

        if not self.greeting_active:
            return

        if self.display.complete_greeting():
            self.greeting_active = False

            with self.state.lock():
                self.state.greeting.active = False
                self.state.greeting.identity = ""
                self.state.greeting.greeting = ""
                self.state.greeting.name = ""

            self.node.get_logger().info(
                "Greeting completed and display returned home"
            )

    def health_check(self) -> None:
        if self.last_message_time == 0.0:
            return

        message_age = (
            time.monotonic() - self.last_message_time
        )

        if message_age <= 8.0:
            return

        with self.state.lock():
            self.state.vision.frames_active = False
            self.state.vision.recognition_ready = False
            self.state.vision.face_detected = False
