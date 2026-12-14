import rclpy
from rclpy.node import Node
from std_msgs.msg import String
import tkinter as tk
from threading import Thread


class GuestDisplayNode(Node):
    def __init__(self):
        super().__init__('simuone_guest_display')

        self.subscription = self.create_subscription(
            String,
            '/simuone/guest_identity',
            self.identity_callback,
            10
        )

        self.root = tk.Tk()
        self.root.title("Simu-One Guest Display")
        self.root.geometry("800x480")
        self.root.configure(bg="#050505")

        self.title_label = tk.Label(
            self.root,
            text="Simu-One",
            font=("Arial", 46, "bold"),
            fg="#00E5FF",
            bg="#050505"
        )
        self.title_label.pack(expand=True)

        self.name_label = tk.Label(
            self.root,
            text="Vision Ready",
            font=("Arial", 34, "bold"),
            fg="white",
            bg="#050505"
        )
        self.name_label.pack(pady=40)

        self.get_logger().info("Simu-One Guest Display Started")

    def identity_callback(self, msg):
        data = msg.data.strip()

        if data in ["No Face", "No Guest"]:
            self.update_display("Simu-One", "Looking for visitor")
            return

        if data in ["Camera Offline", "Camera Read Failed"]:
            self.update_display("Camera Error", data)
            return

        if data.startswith("Welcome "):
            name = data.replace("Welcome ", "").strip()
            self.update_display("Welcome", name)
            return

        if data.startswith("Unknown"):
            self.update_display("Namaste", "")
            return

        self.update_display("Namaste", "")

    def update_display(self, title, name):
        self.root.after(0, lambda: self.title_label.config(text=title))
        self.root.after(0, lambda: self.name_label.config(text=name))

    def run_gui(self):
        self.root.mainloop()


def ros_spin(node):
    rclpy.spin(node)


def main(args=None):
    rclpy.init(args=args)

    node = GuestDisplayNode()

    ros_thread = Thread(target=ros_spin, args=(node,), daemon=True)
    ros_thread.start()

    node.run_gui()

    node.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()
