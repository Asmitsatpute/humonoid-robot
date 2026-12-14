import glob
import time

import rclpy
from rclpy.node import Node
from std_msgs.msg import String

import serial
from serial import SerialException


BAUD_RATE = 115200


class GuestDisplayBridgeNode(Node):

    def __init__(self):
        super().__init__("simuone_guest_display_bridge")

        self.serial_connection = None
        self.serial_port_name = None

        self.last_identity = ""
        self.greeting_active = False

        self.identity_subscription = self.create_subscription(
            String,
            "/simuone/guest_identity",
            self.identity_callback,
            10
        )

        self.greeting_done_subscription = self.create_subscription(
            String,
            "/simuone/greeting_done",
            self.greeting_done_callback,
            10
        )

        self.reconnect_timer = self.create_timer(
            2.0,
            self.ensure_serial_connection
        )

        self.status_timer = self.create_timer(
            10.0,
            self.send_status_information
        )

        self.connect_to_pico()

        self.get_logger().info(
            "Real-time guest display bridge started"
        )

    def find_pico_port(self):
        ports = sorted(glob.glob("/dev/ttyACM*"))

        if not ports:
            return None

        return ports[0]

    def connect_to_pico(self):
        port = self.find_pico_port()

        if port is None:
            self.get_logger().warning(
                "Pico serial port not found"
            )
            return False

        try:
            if self.serial_connection is not None:
                try:
                    self.serial_connection.close()
                except Exception:
                    pass

            self.serial_connection = serial.Serial(
                port=port,
                baudrate=BAUD_RATE,
                timeout=1,
                write_timeout=1
            )

            self.serial_port_name = port

            time.sleep(1)

            self.get_logger().info(
                f"Connected to Pico on {port}"
            )

            return True

        except SerialException as error:
            self.serial_connection = None
            self.serial_port_name = None

            self.get_logger().error(
                f"Could not open Pico serial port: {error}"
            )

            return False

    def ensure_serial_connection(self):
        current_port = self.find_pico_port()

        if current_port is None:
            return

        if self.serial_connection is None:
            self.connect_to_pico()
            return

        if not self.serial_connection.is_open:
            self.connect_to_pico()
            return

        if current_port != self.serial_port_name:
            self.connect_to_pico()

    def send_command(self, command):
        if self.serial_connection is None:
            if not self.connect_to_pico():
                return False

        try:
            self.serial_connection.write(
                f"{command}\n".encode("utf-8")
            )

            self.serial_connection.flush()

            self.get_logger().info(
                f"Pico command: {command}"
            )

            return True

        except (SerialException, OSError) as error:
            self.get_logger().error(
                f"Serial write failed: {error}"
            )

            try:
                self.serial_connection.close()
            except Exception:
                pass

            self.serial_connection = None
            self.serial_port_name = None

            return False

    def identity_callback(self, msg):
        identity = msg.data.strip()

        if identity in (
            "Camera Offline",
            "Camera Read Failed"
        ):
            return

        if identity == "No Face":
            # Allows the same person to trigger a new greeting
            # after leaving and later returning.
            if not self.greeting_active:
                self.last_identity = ""

            return

        if self.greeting_active:
            return

        if identity == self.last_identity:
            return

        if identity.startswith("Welcome "):
            name = identity[len("Welcome "):].strip()

            if not name:
                return

            if self.send_command(
                f"GUEST Welcome|{name}"
            ):
                self.last_identity = identity
                self.greeting_active = True

            return

        if identity.startswith("Unknown"):
            if self.send_command("GUEST Namaste|"):
                self.last_identity = identity
                self.greeting_active = True

    def greeting_done_callback(self, msg):
        event = msg.data.strip().lower()

        if event not in (
            "done",
            "complete",
            "completed",
            "greeting_done"
        ):
            return

        if self.send_command("GREETING_DONE"):
            self.greeting_active = False

            self.get_logger().info(
                "Greeting complete; display returned home"
            )

    def send_status_information(self):
        current_time = time.localtime()

        self.send_command(
            f"TIME {current_time.tm_hour} "
            f"{current_time.tm_min}"
        )

    def destroy_node(self):
        if self.serial_connection is not None:
            try:
                self.serial_connection.close()
            except Exception:
                pass

        super().destroy_node()


def main(args=None):
    rclpy.init(args=args)

    node = GuestDisplayBridgeNode()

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
