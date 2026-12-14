import tkinter as tk
from tkinter import ttk, messagebox
import serial
import time
import subprocess
import threading

PORT = "/dev/ttyACM0"
BAUD = 115200
PIN = "8520"

BRIDGE_CMD = "sudo python3 /home/vivek/simuone_ws/simuone_display_bridge.py"


def run(cmd):
    subprocess.run(cmd, shell=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


class MotionStudio:
    def __init__(self, root):
        self.root = root
        self.root.title("Simu-One Motion Studio")
        self.root.geometry("720x520")
        self.ser = None
        self.sliders = []

        self.login_screen()

    def login_screen(self):
        self.clear()

        tk.Label(self.root, text="SIMU-ONE MOTION STUDIO", font=("Arial", 22, "bold")).pack(pady=40)
        tk.Label(self.root, text="Authorized Access Only", font=("Arial", 14)).pack(pady=10)

        self.pin_entry = tk.Entry(self.root, show="*", font=("Arial", 16), justify="center")
        self.pin_entry.pack(pady=20)
        self.pin_entry.focus()

        tk.Button(self.root, text="Login", font=("Arial", 14), command=self.check_pin).pack(pady=10)

    def check_pin(self):
        if self.pin_entry.get() == PIN:
            self.start_motion_studio()
        else:
            messagebox.showerror("Access Denied", "Wrong PIN")

    def start_motion_studio(self):
        run("sudo pkill -f simuone_display_bridge.py")
        time.sleep(1)

        try:
            self.ser = serial.Serial(PORT, BAUD, timeout=0.5)
            time.sleep(2)
        except Exception as e:
            messagebox.showerror("Serial Error", f"Cannot open {PORT}\n{e}")
            return

        self.main_screen()

    def send_cmd(self, cmd):
        if not self.ser:
            return

        try:
            self.ser.write((cmd + "\n").encode())
            self.ser.flush()
            self.log(f"> {cmd}")
            time.sleep(0.1)

            while self.ser.in_waiting:
                line = self.ser.readline().decode(errors="ignore").strip()
                if line:
                    self.log(line)

        except Exception as e:
            self.log(f"ERROR: {e}")

    def main_screen(self):
        self.clear()

        title = tk.Label(self.root, text="SIMU-ONE MOTION STUDIO", font=("Arial", 18, "bold"))
        title.pack(pady=8)

        frame = tk.Frame(self.root)
        frame.pack(fill="both", expand=True)

        servo_frame = tk.LabelFrame(frame, text="Servo Control", padx=10, pady=10)
        servo_frame.pack(side="left", fill="both", expand=True, padx=10, pady=5)

        for ch in range(16):
            row = tk.Frame(servo_frame)
            row.pack(fill="x", pady=2)

            tk.Label(row, text=f"CH{ch:02d}", width=5).pack(side="left")

            slider = tk.Scale(row, from_=0, to=180, orient="horizontal", length=260)
            slider.set(90)
            slider.pack(side="left")

            btn = tk.Button(row, text="Move", command=lambda c=ch, s=slider: self.move_servo(c, s.get()))
            btn.pack(side="left", padx=5)

            self.sliders.append(slider)

        control_frame = tk.LabelFrame(frame, text="Pose / Sequence", padx=10, pady=10)
        control_frame.pack(side="right", fill="y", padx=10, pady=5)

        self.pose_name = ttk.Combobox(control_frame, values=[
            "home", "namaste", "namaste_mid", "hii1", "hii2", "bye1", "bye2"
        ])
        self.pose_name.set("home")
        self.pose_name.pack(pady=5)

        tk.Button(control_frame, text="Save Pose", width=18, command=self.save_pose).pack(pady=4)
        tk.Button(control_frame, text="Play Pose", width=18, command=self.play_pose).pack(pady=4)
        tk.Button(control_frame, text="Show Poses", width=18, command=lambda: self.send_cmd("poses")).pack(pady=4)
        tk.Button(control_frame, text="Where", width=18, command=lambda: self.send_cmd("where")).pack(pady=4)

        ttk.Separator(control_frame).pack(fill="x", pady=10)

        tk.Button(control_frame, text="Seq Hii", width=18, command=lambda: self.send_cmd("seq hii")).pack(pady=4)
        tk.Button(control_frame, text="Seq Bye", width=18, command=lambda: self.send_cmd("seq bye")).pack(pady=4)
        tk.Button(control_frame, text="Seq Namaste", width=18, command=lambda: self.send_cmd("seq namaste_motion")).pack(pady=4)

        ttk.Separator(control_frame).pack(fill="x", pady=10)

        tk.Button(control_frame, text="All 90°", width=18, command=self.all_90).pack(pady=4)
        tk.Button(control_frame, text="Close Studio", width=18, command=self.close_studio).pack(pady=15)

        log_frame = tk.LabelFrame(self.root, text="Console")
        log_frame.pack(fill="both", expand=False, padx=10, pady=5)

        self.console = tk.Text(log_frame, height=7)
        self.console.pack(fill="both", expand=True)

        self.log("Motion Studio Ready")
        self.log("Display bridge stopped while studio is active.")

    def move_servo(self, ch, angle):
        self.send_cmd(f"m {ch} {angle}")

    def save_pose(self):
        pose = self.pose_name.get()
        self.send_cmd(f"save {pose}")

    def play_pose(self):
        pose = self.pose_name.get()
        self.send_cmd(f"play {pose}")

    def all_90(self):
        for ch, slider in enumerate(self.sliders):
            slider.set(90)
            self.send_cmd(f"m {ch} 90")

    def log(self, text):
        self.console.insert("end", text + "\n")
        self.console.see("end")

    def clear(self):
        for widget in self.root.winfo_children():
            widget.destroy()

    def close_studio(self):
        if self.ser:
            self.ser.close()

        self.root.destroy()

        subprocess.Popen(
            BRIDGE_CMD,
            shell=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL
        )

    def on_close(self):
        self.close_studio()


if __name__ == "__main__":
    root = tk.Tk()
    app = MotionStudio(root)
    root.protocol("WM_DELETE_WINDOW", app.on_close)
    root.mainloop()
