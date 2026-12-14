#!/usr/bin/env python3

import time

import rclpy
from rclpy.node import Node
from std_msgs.msg import String


class GreetingManagerNode(Node):

    def __init__(self):
        super().__init__("simuone_greeting_manager")

        self.identity_subscription = self.create_subscription(
            String,
            "/simuone/guest_identity",
            self.guest_callback,
            10,
        )

        self.motion_status_subscription = self.create_subscription(
            String,
            "/simuone/motion/status",
            self.motion_status_callback,
            10,
        )

        self.motion_publisher = self.create_publisher(
            String,
            "/simuone/motion/command",
            10,
        )

        self.speech_publisher = self.create_publisher(
            String,
            "/simuone/speech/say",
            10,
        )

        self.greeting_done_publisher = self.create_publisher(
            String,
            "/simuone/greeting_done",
            10,
        )

        self.greeting_active = False
        self.motion_started = False
        self.waiting_for_face_to_leave = False
        self.current_identity = ""

        self.greeting_timeout_seconds = 45.0
        self.greeting_deadline = 0.0

        self.timeout_timer = self.create_timer(
            0.5,
            self.timeout_callback,
        )

        self.get_logger().info(
            "Camera, speech and motion integration started"
        )

    def guest_callback(self, message: String) -> None:
        identity = message.data.strip()

        if identity == "No Face":
            if not self.greeting_active:
                self.waiting_for_face_to_leave = False
                self.current_identity = ""

            return

        is_known_guest = identity.startswith("Welcome ")
        is_unknown_guest = identity.startswith("Unknown")

        if not is_known_guest and not is_unknown_guest:
            return

        if self.greeting_active:
            return

        if self.waiting_for_face_to_leave:
            return

        if is_known_guest:
            name = identity[len("Welcome "):].strip()

            if not name:
                return

            speech_text = (
                f"Namaste {name}, "
                "welcome to Simusoft Technologies."
            )
        else:
            speech_text = (
                "Welcome to Simusoft Technologies. Namaste."
            )

        self.greeting_active = True
        self.motion_started = False
        self.current_identity = identity
        self.greeting_deadline = (
            time.monotonic()
            + self.greeting_timeout_seconds
        )

        speech_message = String()
        speech_message.data = speech_text
        self.speech_publisher.publish(speech_message)

        motion_message = String()
        motion_message.data = "namaste_motion"
        self.motion_publisher.publish(motion_message)

        self.get_logger().info(
            f"Greeting started for [{identity}]"
        )

    def motion_status_callback(self, message: String) -> None:
        if not self.greeting_active:
            return

        status = message.data.strip()
        status_upper = status.upper()

        if (
            status_upper.startswith("RUNNING")
            and "NAMASTE_MOTION" in status_upper
        ):
            self.motion_started = True

            self.get_logger().info(
                "Namaste motion started"
            )
            return

        if self.motion_started and status_upper == "READY":
            self.finish_greeting("motion completed")
            return

        if (
            "FAULT" in status_upper
            or "FAILED" in status_upper
            or "ERROR" in status_upper
            or status_upper == "OFFLINE"
        ):
            self.finish_greeting(
                f"motion ended with status: {status}"
            )

    def timeout_callback(self) -> None:
        if not self.greeting_active:
            return

        if time.monotonic() >= self.greeting_deadline:
            self.get_logger().warning(
                "Greeting timeout reached"
            )

            self.finish_greeting("timeout")

    def finish_greeting(self, reason: str) -> None:
        if not self.greeting_active:
            return

        done_message = String()
        done_message.data = "greeting_done"
        self.greeting_done_publisher.publish(done_message)

        self.get_logger().info(
            f"Greeting finished ({reason})"
        )

        self.greeting_active = False
        self.motion_started = False
        self.waiting_for_face_to_leave = True
        self.greeting_deadline = 0.0


def main(args=None):
    rclpy.init(args=args)

    node = GreetingManagerNode()

    try:
        rclpy.spin(node)

    except KeyboardInterrupt:
        pass

    finally:
        node.destroy_node()

        if rclpy.ok():
            rclpy.shutdown()


if __name__ == "__main__":
    main()
