from flask import (
    Flask,
    render_template,
    request,
    redirect,
    session,
    jsonify,
)
import serial
import time
import subprocess
import json
import os
import re
import threading


# =========================================================
# Flask application
# =========================================================

app = Flask(__name__)
app.secret_key = "simuone_secret_key"


# =========================================================
# Configuration
# =========================================================

PORT = "/dev/ttyACM0"
BAUD = 115200

USERNAME = "admin"
PASSWORD = "1234"

POSE_FILE = "/home/vivek/simuone_ws/config/poses.json"

POSE_NAMES = [
    "home",
    "namaste",
    "namaste_mid",
    "hii1",
    "hii2",
    "bye1",
    "bye2",
]

ACTIVE_MOTOR_CHANNELS = {
    0,
    1,
    2,
    3,
    4,
    11,
    12,
    13,
    14,
    15,
}


# =========================================================
# Global serial state
# =========================================================

ser = None
serial_lock = threading.Lock()


# =========================================================
# Joint definitions
# =========================================================

JOINTS = [
    {
        "name": "Shoulder Pitch",
        "channel": 0,
        "group": "right",
    },
    {
        "name": "Shoulder Roll",
        "channel": 1,
        "group": "right",
    },
    {
        "name": "Elbow Yaw",
        "channel": 2,
        "group": "right",
    },
    {
        "name": "Elbow Roll",
        "channel": 3,
        "group": "right",
    },
    {
        "name": "Wrist Yaw",
        "channel": 4,
        "group": "right",
    },

    {
        "name": "Shoulder Pitch",
        "channel": 15,
        "group": "left",
    },
    {
        "name": "Shoulder Roll",
        "channel": 14,
        "group": "left",
    },
    {
        "name": "Elbow Yaw",
        "channel": 13,
        "group": "left",
    },
    {
        "name": "Elbow Roll",
        "channel": 12,
        "group": "left",
    },
    {
        "name": "Wrist Yaw",
        "channel": 11,
        "group": "left",
    },

    {
        "name": "Free Channel",
        "channel": 5,
        "group": "free",
    },
    {
        "name": "Free Channel",
        "channel": 6,
        "group": "free",
    },
    {
        "name": "Free Channel",
        "channel": 7,
        "group": "free",
    },
    {
        "name": "Free Channel",
        "channel": 8,
        "group": "free",
    },
    {
        "name": "Free Channel",
        "channel": 9,
        "group": "free",
    },
    {
        "name": "Free Channel",
        "channel": 10,
        "group": "free",
    },
]


# =========================================================
# Browser cache handling
# =========================================================

@app.after_request
def add_no_cache_headers(response):
    response.headers["Cache-Control"] = (
        "no-store, no-cache, must-revalidate, max-age=0"
    )
    response.headers["Pragma"] = "no-cache"
    response.headers["Expires"] = "0"

    return response


# =========================================================
# Display bridge
# =========================================================

def stop_display_bridge():
    try:
        subprocess.run(
            "sudo pkill -f simuone_display_bridge.py",
            shell=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=3,
        )

    except Exception as error:
        print(f"Display bridge warning: {error}")


# =========================================================
# Pose file handling
# =========================================================

def default_poses():
    return {
        "home": {},
        "namaste": {},
        "namaste_mid": {},
        "hii1": {},
        "hii2": {},
        "bye1": {},
        "bye2": {},
    }


def load_poses():
    if not os.path.exists(POSE_FILE):
        return default_poses()

    try:
        with open(
            POSE_FILE,
            "r",
            encoding="utf-8",
        ) as file:
            poses = json.load(file)

        if not isinstance(poses, dict):
            raise ValueError(
                "poses.json must contain a JSON object"
            )

        return poses

    except Exception as error:
        print(f"ERROR loading poses.json: {error}")
        return {}


def save_poses(data):
    temporary_file = POSE_FILE + ".tmp"

    try:
        with open(
            temporary_file,
            "w",
            encoding="utf-8",
        ) as file:
            json.dump(
                data,
                file,
                indent=4,
            )

        os.replace(
            temporary_file,
            POSE_FILE,
        )

    except Exception:
        if os.path.exists(temporary_file):
            os.remove(temporary_file)

        raise


def get_pose_angle(
    pose,
    channel,
    default_angle=90,
):
    """
    Read an angle from a saved pose.

    Supported formats:

    "0": {
        "current": 10,
        "target": 8
    }

    or:

    "0": 8
    """

    channel_data = pose.get(
        str(channel),
        default_angle,
    )

    if isinstance(channel_data, dict):
        return int(
            channel_data.get(
                "target",
                channel_data.get(
                    "current",
                    default_angle,
                ),
            )
        )

    return int(channel_data)


# =========================================================
# Pico serial handling
# =========================================================

def close_pico():
    global ser

    try:
        if ser is not None and ser.is_open:
            ser.close()

    except Exception:
        pass

    ser = None


def connect_pico():
    global ser

    if ser is not None and ser.is_open:
        return True

    try:
        print(
            f"Connecting to Pico on {PORT}..."
        )

        ser = serial.Serial(
            port=PORT,
            baudrate=BAUD,
            timeout=0.5,
            write_timeout=2.0,
        )

        # Opening USB serial can reset the Pico.
        time.sleep(2.0)

        ser.reset_input_buffer()
        ser.reset_output_buffer()

        print("Pico connected")

        return True

    except Exception as error:
        print(
            f"ERROR connecting to Pico: {error}"
        )

        ser = None

        return False


def connect_pico_with_retry(
    attempts=10,
    delay_seconds=1.0,
):
    for attempt in range(
        1,
        attempts + 1,
    ):
        if connect_pico():
            return True

        print(
            f"Pico connection attempt "
            f"{attempt}/{attempts} failed"
        )

        time.sleep(delay_seconds)

    return False


def command_timeout(command):
    command = command.strip().lower()

    if command.startswith("seq "):
        return 30.0

    if command.startswith("loadpose "):
        return 3.0

    if command == "where":
        return 3.0

    return 2.0


def response_is_complete(
    command,
    lines,
):
    if not lines:
        return False

    last_line = lines[-1].strip()
    lower_line = last_line.lower()

    if command.strip().lower() == "where":
        # The status command may produce multiple channel lines.
        # Allow the receive loop to continue until timeout.
        return False

    return (
        last_line == "OK"
        or last_line.startswith("OK ")
        or last_line.startswith("ERR ")
        or last_line.startswith("ERROR")
        or "sequence completed" in lower_line
        or "sequence failed" in lower_line
    )


def send_pico(command):
    global ser

    command = str(command).strip()

    if not command:
        return "ERROR: Empty command"

    with serial_lock:
        if not connect_pico():
            return "ERROR: Pico not connected"

        try:
            ser.reset_input_buffer()

            ser.write(
                (command + "\n").encode(
                    "utf-8"
                )
            )

            ser.flush()

            timeout_seconds = command_timeout(
                command
            )

            start_time = time.time()
            lines = []

            while (
                time.time() - start_time
                < timeout_seconds
            ):
                while ser.in_waiting > 0:
                    line = (
                        ser.readline()
                        .decode(
                            "utf-8",
                            errors="ignore",
                        )
                        .strip()
                    )

                    if line:
                        lines.append(line)

                if response_is_complete(
                    command,
                    lines,
                ):
                    break

                time.sleep(0.03)

            if lines:
                return "\n".join(lines)

            return "OK"

        except Exception as error:
            print(
                f"ERROR sending '{command}': "
                f"{error}"
            )

            close_pico()

            return f"ERROR: {error}"


# =========================================================
# Pico status
# =========================================================

def get_where():
    reply = send_pico("where")
    angles = {}

    for line in reply.splitlines():
        match = re.search(
            r"CH(\d+)\s+"
            r"current:\s*(-?\d+)\s+"
            r"target:\s*(-?\d+)",
            line,
        )

        if not match:
            continue

        channel = int(
            match.group(1)
        )

        angles[str(channel)] = {
            "current": int(
                match.group(2)
            ),
            "target": int(
                match.group(3)
            ),
        }

    return angles, reply


# =========================================================
# Upload Jetson poses into Pico RAM
# =========================================================

def upload_pose_to_pico(
    pose_name,
    pose,
):
    """
    Load one complete pose into Pico RAM without moving it.

    Pico command format:

    loadpose <name> a0 a1 a2 ... a15
    """

    if not pose:
        return (
            False,
            f"ERROR: Pose {pose_name} is empty",
        )

    angles = []

    for channel in range(16):
        angle = get_pose_angle(
            pose,
            channel,
            default_angle=90,
        )

        if angle < 0:
            angle = 0

        if angle > 180:
            angle = 180

        angles.append(angle)

    command = (
        f"loadpose {pose_name} "
        + " ".join(
            str(angle)
            for angle in angles
        )
    )

    reply = send_pico(command)

    success = not (
        reply.startswith("ERR")
        or reply.startswith("ERROR")
    )

    return success, reply


def upload_all_poses_to_pico():
    """
    Restore the Pico pose library from permanent Jetson storage.

    This function does not move any motors.
    """

    poses = load_poses()

    if not poses:
        print(
            "ERROR: No poses were loaded "
            "from poses.json"
        )

        return False

    print()
    print("----------------------------------------")
    print("Uploading Jetson poses to Pico RAM")
    print("----------------------------------------")

    uploaded_count = 0

    for pose_name in POSE_NAMES:
        pose = poses.get(pose_name)

        if not pose:
            print(
                f"{pose_name}: ERROR pose is empty"
            )

            return False

        success, reply = upload_pose_to_pico(
            pose_name,
            pose,
        )

        print(
            f"{pose_name}: {reply}"
        )

        if not success:
            print(
                f"ERROR uploading pose: "
                f"{pose_name}"
            )

            return False

        uploaded_count += 1

    print("----------------------------------------")
    print(
        f"Uploaded {uploaded_count} poses"
    )
    print("----------------------------------------")
    print()

    return True


def initialize_robot():
    """
    Startup sequence:

    1. Connect to Pico.
    2. Upload seven poses from poses.json.
    3. Ask Pico to play HOME.
    4. Leave Pico holding HOME.
    5. Start the dashboard.
    """

    print()
    print("========================================")
    print("SIMU-ONE STARTUP")
    print("========================================")

    if not connect_pico_with_retry(
        attempts=10,
        delay_seconds=1.0,
    ):
        print(
            "ERROR: Pico could not be connected"
        )
        print(
            "Dashboard will start without motion"
        )
        print("========================================")
        print()

        return False

    if not upload_all_poses_to_pico():
        print(
            "ERROR: Pose upload failed"
        )
        print(
            "Dashboard will start without "
            "automatic HOME"
        )
        print("========================================")
        print()

        return False

    print(
        "Moving robot to saved HOME position..."
    )

    reply = send_pico("play home")

    print(reply)

    if (
        reply.startswith("ERR")
        or reply.startswith("ERROR")
    ):
        print(
            "ERROR: Pico rejected HOME pose"
        )
        print("========================================")
        print()

        return False

    # The original Pico motion manager moves every
    # target joint together after play home.
    time.sleep(2.0)

    print("HOME position commanded")
    print("Robot ready")
    print("========================================")
    print()

    return True


# =========================================================
# Flask routes
# =========================================================

@app.route(
    "/",
    methods=[
        "GET",
        "POST",
    ],
)
def login():
    if request.method == "POST":
        submitted_username = (
            request.form.get(
                "username",
                "",
            )
        )

        submitted_password = (
            request.form.get(
                "password",
                "",
            )
        )

        if (
            submitted_username == USERNAME
            and submitted_password == PASSWORD
        ):
            session["logged_in"] = True

            # Old direct-serial display bridge control disabled.
            return redirect("/motion")

        return render_template(
            "login.html",
            error="Invalid login",
        )

    return render_template(
        "login.html"
    )


@app.route("/motion")
def motion():
    if not session.get("logged_in"):
        return redirect("/")

    return render_template(
        "motion.html",
        joints=JOINTS,
    )


@app.route(
    "/cmd",
    methods=["POST"],
)
def cmd():
    if not session.get("logged_in"):
        return jsonify({
            "reply": "Unauthorized"
        }), 403

    payload = (
        request.get_json(
            silent=True
        )
        or {}
    )

    command = str(
        payload.get(
            "cmd",
            "",
        )
    ).strip()

    if not command:
        return jsonify({
            "reply": "ERROR: Empty command"
        })

    # Keep original behavior:
    # seq hii, seq bye and seq namaste_motion
    # are executed by the Pico.
    reply = send_pico(command)

    return jsonify({
        "reply": reply
    })


@app.route("/status")
def status():
    if not session.get("logged_in"):
        return jsonify({
            "error": "Unauthorized"
        }), 403

    angles, raw = get_where()

    return jsonify({
        "angles": angles,
        "raw": raw,
        "pico_connected": bool(
            ser is not None
            and ser.is_open
        ),
    })


@app.route(
    "/save_pose",
    methods=["POST"],
)
def save_pose_route():
    if not session.get("logged_in"):
        return jsonify({
            "reply": "Unauthorized"
        }), 403

    payload = (
        request.get_json(
            silent=True
        )
        or {}
    )

    pose_name = str(
        payload.get(
            "pose",
            "",
        )
    ).strip()

    if not pose_name:
        return jsonify({
            "reply": "ERROR: No pose name"
        })

    angles, raw = get_where()

    if not angles:
        return jsonify({
            "reply": (
                "ERROR: No servo positions "
                "received from Pico\n"
                + raw
            )
        })

    poses = load_poses()

    poses[pose_name] = angles

    try:
        save_poses(poses)

    except Exception as error:
        return jsonify({
            "reply": (
                f"ERROR saving poses.json: "
                f"{error}"
            )
        })

    # Immediately update Pico RAM with this saved pose.
    success, pico_reply = upload_pose_to_pico(
        pose_name,
        angles,
    )

    if not success:
        return jsonify({
            "reply": (
                f"Saved {pose_name} to "
                f"Jetson poses.json\n"
                f"But Pico upload failed:\n"
                f"{pico_reply}"
            )
        })

    return jsonify({
        "reply": (
            f"Saved pose {pose_name} "
            f"to Jetson poses.json\n"
            f"{pico_reply}"
        )
    })


@app.route(
    "/play_pose",
    methods=["POST"],
)
def play_pose_route():
    if not session.get("logged_in"):
        return jsonify({
            "reply": "Unauthorized"
        }), 403

    payload = (
        request.get_json(
            silent=True
        )
        or {}
    )

    pose_name = str(
        payload.get(
            "pose",
            "",
        )
    ).strip()

    poses = load_poses()

    if (
        pose_name not in poses
        or not poses[pose_name]
    ):
        return jsonify({
            "reply": (
                f"Pose {pose_name} not found"
            )
        })

    # Ensure Pico RAM has the latest Jetson pose.
    success, load_reply = upload_pose_to_pico(
        pose_name,
        poses[pose_name],
    )

    if not success:
        return jsonify({
            "reply": load_reply
        })

    # Let the original Pico pose player move all joints together.
    play_reply = send_pico(
        f"play {pose_name}"
    )

    return jsonify({
        "reply": (
            f"{load_reply}\n"
            f"{play_reply}"
        )
    })


@app.route("/poses")
def poses_route():
    if not session.get("logged_in"):
        return jsonify({
            "error": "Unauthorized"
        }), 403

    return jsonify(
        load_poses()
    )


@app.route(
    "/reload_poses",
    methods=["POST"],
)
def reload_poses_route():
    if not session.get("logged_in"):
        return jsonify({
            "reply": "Unauthorized"
        }), 403

    success = upload_all_poses_to_pico()

    if success:
        return jsonify({
            "reply": (
                "OK all Jetson poses "
                "uploaded to Pico"
            )
        })

    return jsonify({
        "reply": (
            "ERROR uploading poses "
            "to Pico"
        )
    })


@app.route("/logout")
def logout():
    # Keep the serial connection open.
    # Closing and reopening may reset Pico RAM.
    session.clear()

    return redirect("/")


# =========================================================
# Entry point
# =========================================================

if __name__ == "__main__":
    # Pico startup and homing are handled by ROS System Manager.
    app.run(
        host="0.0.0.0",
        port=5000,
        debug=False,
        use_reloader=False,
        threaded=True,
    )
