#!/usr/bin/env python3

from __future__ import annotations

import subprocess
import time
import threading
import rclpy
from rclpy.node import Node
from std_msgs.msg import String

from simuone_system_manager.managers.battery_manager import BatteryManager
from simuone_system_manager.managers.can_manager import CanManager
from simuone_system_manager.managers.display_manager import DisplayManager
from simuone_system_manager.managers.motion_manager import MotionManager
from simuone_system_manager.managers.network_manager import NetworkManager
from simuone_system_manager.managers.pico_serial import PicoSerialManager
from simuone_system_manager.managers.stm32_manager import Stm32Manager
from simuone_system_manager.managers.vision_manager import VisionManager
from simuone_system_manager.models.robot_state import RobotState


class SimuoneSystemManager(Node):
    """Central coordination node for Simu-One."""

    def __init__(self) -> None:
        super().__init__("simuone_system_manager")

        self.get_logger().info(
            "Starting Simu-One System Manager"
        )

        self.state = RobotState()

        # Only this manager is allowed to access /dev/ttyACM*.
        self.pico = PicoSerialManager(
            logger=self.get_logger().info
        )

        self.display = DisplayManager(
            state=self.state,
            pico=self.pico,
        )

        self.motion = MotionManager(
            node=self,
            pico=self.pico,
            pose_file=(
                "/home/vivek/simuone_ws/"
                "config/poses.json"
            ),
        )

        self.network = NetworkManager(
            state=self.state
        )

        # VisionManager greeting handling is disabled.
        # Employee Recognition publishes directly to
        # /simuone/guest_identity, and this System Manager
        # is now the single greeting coordinator.
        self.vision = None


        self.battery = BatteryManager(
            node=self,
            state=self.state,
        )

        self.can = CanManager(
            node=self,
            state=self.state,
        )

        self.stm32 = Stm32Manager(
            node=self,
            state=self.state,
        )

        # Guest display state.
        self.last_identity = ""
        self.greeting_active = False
        self.last_greeting_time = 0.0
        self.greeting_cooldown_sec = 12.0


        self.identity_subscription = self.create_subscription(
            String,
            "/simuone/guest_identity",
            self.identity_callback,
            10,
        )

        self.greeting_done_subscription = self.create_subscription(
            String,
            "/simuone/greeting_done",
            self.greeting_done_callback,
            10,
        )

        # System Manager is the only greeting coordinator.
        self.speech_publisher = self.create_publisher(
            String,
            "/simuone/speech/say",
            10,
        )

        self.greeting_motion_publisher = self.create_publisher(
            String,
            "/simuone/motion/command",
            10,
        )

        self.greeting_timer = None
        self.greeting_duration_seconds = 10.0

        self.initialize_pico()

        self.display_timer = self.create_timer(
            0.5,
            self.display_update_callback,
        )

        self.network_timer = self.create_timer(
            10.0,
            self.network_update_callback,
        )

        self.pico_connection_timer = self.create_timer(
            2.0,
            self.pico_connection_callback,
        )

        self.pico_response_timer = self.create_timer(
            0.1,
            self.pico_response_callback,
        )

        self.get_logger().info(
            "Simu-One System Manager started"
        )

    def send_pico_command(self, command: str) -> bool:
        """Send a command through the single shared Pico connection."""

        if not self.pico.connected:
            if not self.pico.ensure_connection():
                self.get_logger().warning(
                    f"Cannot send Pico command while offline: {command}"
                )
                return False

        try:
            self.pico.send(command)

            self.get_logger().info(
                f"Pico command: {command}"
            )

            return True

        except Exception as error:
            self.get_logger().error(
                f"Pico command failed [{command}]: {error}"
            )
            return False

    def publish_speech(self, text: str) -> None:
        """Send text to the ROS speech node."""

        message = String()
        message.data = text
        self.speech_publisher.publish(message)

        self.get_logger().info(
            f"Greeting speech queued: {text}"
        )

    def publish_greeting_motion(self, command: str) -> None:
        """Send a normalized command to MotionManager."""

        message = String()
        message.data = command
        self.greeting_motion_publisher.publish(message)

        self.get_logger().info(
            f"Greeting motion queued: {command}"
        )

    def schedule_greeting_completion(self) -> None:
        """Return the display home after the greeting sequence."""

        if self.greeting_timer is not None:
            self.greeting_timer.cancel()
            self.destroy_timer(self.greeting_timer)
            self.greeting_timer = None

        self.greeting_timer = self.create_timer(
            self.greeting_duration_seconds,
            self.complete_greeting_callback,
        )

    def complete_greeting_callback(self) -> None:
        """Complete one active greeting and unlock recognition."""

        if self.greeting_timer is not None:
            self.greeting_timer.cancel()
            self.destroy_timer(self.greeting_timer)
            self.greeting_timer = None

        if not self.greeting_active:
            return

        if self.display.complete_greeting():
            self.get_logger().info(
                "Greeting completed; display returned home"
            )
        else:
            self.get_logger().warning(
                "Greeting completion display command failed"
            )

        self.greeting_active = False

    def start_known_guest_greeting(
        self,
        identity: str,
        name: str,
    ) -> None:
        """Run the complete greeting for a known employee."""

        if not self.display.show_known_guest(name):
            self.get_logger().warning(
                f"Could not show known guest: {name}"
            )
            return

        self.last_identity = identity
        self.greeting_active = True

        custom_audio = {
            "dalavi": (
                "/home/vivek/simuone_ws/audio/"
                "new_employee_20261027.wav"
            ),
            "Vidya": (
                "/home/vivek/simuone_ws/audio/"
                "Vidya.wav"
            ),
            "Sunil Sir": (
                "/home/vivek/simuone_ws/audio/"
                "sunil_sir.wav"
            ),
            "Prasanna Pahade": (
                 "/home/vivek/simuone_ws/audio/"
                 "prasanna_pahade.wav"
            ),
            "Varun": (
                "/home/vivek/simuone_ws/audio/"
                "varun.wav"
            ),
            "gajanan_patil_sir": (
                "/home/vivek/simuone_ws/audio/"
                "gajanan_patil_sir.wav"
            ),
        }

        audio_file = custom_audio.get(name)

        if audio_file:
            try:
                subprocess.Popen(
                    [
                        "aplay",
                        "-D",
                        "plughw:0,0",
                        audio_file,
                    ],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )

                self.get_logger().info(
                    f"Custom greeting audio started: {audio_file}"
                )

            except Exception as error:
                self.get_logger().error(
                    f"Custom greeting audio failed: {error}"
                )

        else:
            self.get_logger().warning(
                f"No custom greeting audio assigned for: {name}"
            )

        self.publish_greeting_motion("hii")

        self.schedule_greeting_completion()

        self.get_logger().info(
            f"Known guest greeting started: {name}"
        )

    def start_unknown_guest_greeting(
        self,
        identity: str,
    ) -> None:
        """Run the complete greeting for an unknown guest."""

        if not self.display.show_unknown_guest():
            self.get_logger().warning(
                "Could not show unknown guest screen"
            )
            return

        self.last_identity = identity
        self.greeting_active = True

        unknown_audio = (
            "/home/vivek/simuone_ws/audio/"
            "unknown_guest.wav"
        )

        try:
            subprocess.Popen(
                [
                    "aplay",
                    "-D",
                    "plughw:0,0",
                    unknown_audio,
                ],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )

            self.get_logger().info(
                f"Unknown guest audio started: {unknown_audio}"
            )

        except Exception as error:
            self.get_logger().error(
                f"Unknown guest audio failed: {error}"
            )

        self.publish_greeting_motion("namaste")

        self.schedule_greeting_completion()

        self.get_logger().info(
            "Unknown guest greeting started"
        )

    def identity_callback(self, message: String) -> None:
        """Coordinate display, motion and speech for recognition."""

        identity = message.data.strip()

        ignored_values = {
            "",
            "Camera Offline",
            "Camera Read Failed",
        }

        if identity in ignored_values:
            return

        if identity == "No Face":
            if not self.greeting_active:
                self.last_identity = ""

            return

        if self.greeting_active:
            self.get_logger().debug(
                f"Ignoring identity during active greeting: {identity}"
            )
            return

        now = time.monotonic()

        if (
            identity == self.last_identity
            and now - self.last_greeting_time < self.greeting_cooldown_sec
           ):
            return

        self.last_identity = identity
        self.last_greeting_time = now

        if identity.startswith("Welcome "):
            name = identity[len("Welcome "):].strip()

            if name:
                self.start_known_guest_greeting(
                    identity,
                    name,
                )

            return

        if identity.startswith("Unknown"):
            self.start_unknown_guest_greeting(identity)

    def greeting_done_callback(self, message: String) -> None:
        """Allow manual or external greeting completion."""

        event = message.data.strip().lower()

        valid_events = {
            "done",
            "complete",
            "completed",
            "greeting_done",
        }

        if event not in valid_events:
            return

        self.get_logger().info(
            f"Greeting completion received: {message.data}"
        )

        self.complete_greeting_callback()

    def initialize_pico(self) -> None:
        """Connect to Pico and initialize runtime managers."""

        if not self.pico.connect():
            with self.state.lock():
                self.state.network.usb_ready = False
                self.state.health.pico_connected = False

            self.get_logger().warning(
                "Pico not connected at startup"
            )

            self.motion.publish_status("OFFLINE")
            return

        with self.state.lock():
            self.state.network.usb_ready = True
            self.state.health.pico_connected = True

        self.get_logger().info(
            f"Pico connected on {self.pico.port_name}"
        )

        self.network.update()
        self.send_current_time()
        self.display.force_full_refresh()

        # Upload poses and move to HOME.
        self.motion.on_pico_connected()

    def send_current_time(self) -> None:
        """Send Jetson local time only while motion is idle."""

        motion_state = str(
            getattr(self.motion, "state", "")
        )

        active_motion = getattr(
            self.motion,
            "active_motion",
            None,
        )

        if (
            active_motion is not None
            or motion_state.startswith("RUNNING")
            or motion_state.startswith("HOMING")
            or motion_state.startswith("INITIALIZING")
        ):
            return

        hour, minute = self.network.get_time()

        self.send_pico_command(
            f"TIME {hour} {minute}"
        )

    def display_update_callback(self) -> None:
        try:
            self.display.update()

        except Exception as error:
            self.get_logger().error(
                f"Display update failed: {error}"
            )

            with self.state.lock():
                self.state.health.last_error = (
                    f"DISPLAY: {error}"
                )

    def network_update_callback(self) -> None:
        try:
            self.network.update()

            with self.state.lock():
                self.state.network.usb_ready = (
                    self.pico.connected
                )

            self.send_current_time()

        except Exception as error:
            self.get_logger().error(
                f"Network update failed: {error}"
            )

            with self.state.lock():
                self.state.health.last_error = (
                    f"NETWORK: {error}"
                )

    def pico_connection_callback(self) -> None:
        """Maintain Pico connection after USB changes."""

        was_connected = self.pico.connected

        if not self.pico.ensure_connection():
            with self.state.lock():
                self.state.network.usb_ready = False
                self.state.health.pico_connected = False

            self.motion.publish_status("OFFLINE")
            return

        with self.state.lock():
            self.state.network.usb_ready = True
            self.state.health.pico_connected = True

        if not was_connected:
            self.get_logger().info(
                f"Pico reconnected on {self.pico.port_name}"
            )

            self.network.update()
            self.send_current_time()
            self.display.force_full_refresh()

            # Restore poses and HOME after reconnection.
            self.motion.on_pico_connected()

    def pico_response_callback(self) -> None:
        """Read Pico responses and route them to managers."""

        try:
            for response in self.pico.read_available():
                self.motion.handle_pico_response(
                    response
                )

                if response.startswith("ERR"):
                    self.get_logger().warning(
                        f"Pico: {response}"
                    )
                else:
                    self.get_logger().debug(
                        f"Pico: {response}"
                    )

        except Exception as error:
            self.get_logger().error(
                f"Pico response read failed: {error}"
            )

    def destroy_node(self) -> None:
        self.get_logger().info(
            "Stopping Simu-One System Manager"
        )

        try:
            self.motion.shutdown()
        except Exception as error:
            self.get_logger().warning(
                f"Motion shutdown warning: {error}"
            )

        try:
            self.pico.close()
        except Exception as error:
            self.get_logger().warning(
                f"Pico shutdown warning: {error}"
            )

        super().destroy_node()


def main(args=None) -> None:
    rclpy.init(args=args)

    node = SimuoneSystemManager()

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
