from __future__ import annotations

import json
import os
import re
import time
from collections import deque
from pathlib import Path
from typing import Deque, Dict, Optional

from std_msgs.msg import String


class MotionManager:
    """
    Simu-One runtime motion manager.

    Responsibilities:
    - Read permanent poses from the Jetson.
    - Upload poses into Pico RAM after connection/reconnection.
    - Move the robot to HOME during startup.
    - Accept ROS motion commands.
    - Queue motions instead of overlapping them.
    - Track READY, BUSY and FAULT states.
    - Record poses from Pico position reports.
    - Stop the active motion and clear the queue.
    """

    POSE_NAMES = [
        "home",
        "namaste",
        "namaste_mid",
        "hii1",
        "hii2",
        "bye1",
        "bye2",
    ]

    COMMAND_ALIASES = {
        "namaste": "namaste_motion",
        "namaste_motion": "namaste_motion",
        "hello": "hii",
        "hi": "hii",
        "hii": "hii",
        "bye": "bye",
        "home": "home",
    }

    ACTIVE_CHANNELS = {
        0, 1, 2, 3, 4,
        11, 12, 13, 14, 15,
    }

    def __init__(
        self,
        node,
        pico,
        pose_file: str = "/home/vivek/simuone_ws/config/poses.json",
    ) -> None:
        self.node = node
        self.pico = pico
        self.pose_file = Path(pose_file)

        self.state = "OFFLINE"
        self.active_motion: Optional[str] = None
        self.motion_started_at = 0.0
        self.motion_timeout_seconds = 45.0

        self.command_queue: Deque[str] = deque()

        self.poses: Dict[str, dict] = {}

        self.upload_active = False
        self.upload_index = 0
        self.upload_failed = False
        self.startup_home_pending = False
        self.home_ready_at = 0.0

        self.recording_pose_name: Optional[str] = None
        self.recorded_channels: Dict[str, dict] = {}

        self.command_subscription = self.node.create_subscription(
            String,
            "/simuone/motion/command",
            self.command_callback,
            10,
        )

        self.status_publisher = self.node.create_publisher(
            String,
            "/simuone/motion/status",
            10,
        )

        self.queue_timer = self.node.create_timer(
            0.1,
            self.update,
        )

        self.publish_status("OFFLINE")

    def log_info(self, message: str) -> None:
        self.node.get_logger().info(
            f"MotionManager: {message}"
        )

    def log_warning(self, message: str) -> None:
        self.node.get_logger().warning(
            f"MotionManager: {message}"
        )

    def log_error(self, message: str) -> None:
        self.node.get_logger().error(
            f"MotionManager: {message}"
        )

    def publish_status(self, status: str) -> None:
        self.state = status

        message = String()
        message.data = status

        self.status_publisher.publish(message)

        self.log_info(f"State = {status}")

    @property
    def is_busy(self) -> bool:
        return (
            self.upload_active
            or self.startup_home_pending
            or self.active_motion is not None
        )

    def load_poses(self) -> bool:
        if not self.pose_file.exists():
            self.log_error(
                f"Pose file not found: {self.pose_file}"
            )
            return False

        try:
            with self.pose_file.open(
                "r",
                encoding="utf-8",
            ) as file:
                data = json.load(file)

            if not isinstance(data, dict):
                raise ValueError(
                    "Pose file must contain a JSON object"
                )

            for pose_name in self.POSE_NAMES:
                if (
                    pose_name not in data
                    or not data[pose_name]
                ):
                    raise ValueError(
                        f"Required pose is missing or empty: "
                        f"{pose_name}"
                    )

            self.poses = data

            self.log_info(
                f"Loaded poses from {self.pose_file}"
            )

            return True

        except Exception as error:
            self.log_error(
                f"Could not load poses: {error}"
            )
            return False

    def save_poses(self) -> bool:
        temporary_file = Path(
            str(self.pose_file) + ".tmp"
        )

        try:
            self.pose_file.parent.mkdir(
                parents=True,
                exist_ok=True,
            )

            with temporary_file.open(
                "w",
                encoding="utf-8",
            ) as file:
                json.dump(
                    self.poses,
                    file,
                    indent=4,
                )

            os.replace(
                temporary_file,
                self.pose_file,
            )

            return True

        except Exception as error:
            self.log_error(
                f"Could not save poses: {error}"
            )

            try:
                temporary_file.unlink(
                    missing_ok=True
                )
            except Exception:
                pass

            return False

    @staticmethod
    def pose_angle(
        pose: dict,
        channel: int,
        default_angle: int = 90,
    ) -> int:
        value = pose.get(
            str(channel),
            default_angle,
        )

        if isinstance(value, dict):
            angle = value.get(
                "target",
                value.get(
                    "current",
                    default_angle,
                ),
            )
        else:
            angle = value

        angle = int(angle)

        return max(0, min(180, angle))

    def create_loadpose_command(
        self,
        pose_name: str,
    ) -> Optional[str]:
        pose = self.poses.get(pose_name)

        if not pose:
            return None

        angles = [
            self.pose_angle(
                pose,
                channel,
            )
            for channel in range(16)
        ]

        return (
            f"loadpose {pose_name} "
            + " ".join(
                str(angle)
                for angle in angles
            )
        )

    def on_pico_connected(self) -> None:
        """
        Called after initial Pico connection and every reconnection.
        """

        if not self.pico.connected:
            self.publish_status("OFFLINE")
            return

        self.command_queue.clear()
        self.active_motion = None
        self.recording_pose_name = None
        self.recorded_channels.clear()

        if not self.load_poses():
            self.publish_status(
                "FAULT:POSE_FILE"
            )
            return

        self.upload_index = 0
        self.upload_failed = False
        self.upload_active = True
        self.startup_home_pending = False

        self.publish_status(
            "INITIALIZING:UPLOADING_POSES"
        )

    def upload_next_pose(self) -> None:
        if self.upload_index >= len(
            self.POSE_NAMES
        ):
            self.upload_active = False

            if self.upload_failed:
                self.publish_status(
                    "FAULT:POSE_UPLOAD"
                )
                return

            self.log_info(
                "All poses uploaded to Pico RAM"
            )

            if not self.pico.send("play home"):
                self.publish_status(
                    "FAULT:HOME_COMMAND"
                )
                return

            self.startup_home_pending = True
            self.home_ready_at = (
                time.monotonic() + 3.5
            )

            self.publish_status("HOMING")
            return

        pose_name = self.POSE_NAMES[
            self.upload_index
        ]

        command = self.create_loadpose_command(
            pose_name
        )

        if command is None:
            self.upload_failed = True
            self.upload_active = False

            self.publish_status(
                f"FAULT:MISSING_POSE:{pose_name}"
            )
            return

        if not self.pico.send(command):
            self.upload_failed = True
            self.upload_active = False

            self.publish_status(
                f"FAULT:UPLOAD:{pose_name}"
            )
            return

        self.log_info(
            f"Uploaded pose {pose_name}"
        )

        self.upload_index += 1

    def command_callback(
        self,
        message: String,
    ) -> None:
        command = message.data.strip().lower()

        if not command:
            return

        self.handle_command(command)

    def handle_command(
        self,
        command: str,
    ) -> None:
        if command == "status":
            self.publish_current_status()
            return

        if command == "stop":
            self.stop()
            return

        if command == "reload_poses":
            self.reload_poses()
            return

        if command == "clear_queue":
            self.command_queue.clear()
            self.publish_current_status()
            return

        if command.startswith("record "):
            pose_name = command.split(
                maxsplit=1
            )[1].strip()

            self.record_pose(pose_name)
            return

        normalized = self.COMMAND_ALIASES.get(
            command
        )

        if normalized is None:
            self.log_warning(
                f"Unknown motion command: {command}"
            )

            self.publish_status(
                f"ERROR:UNKNOWN_COMMAND:{command}"
            )
            return

        self.enqueue(normalized)

    def enqueue(
        self,
        motion_name: str,
    ) -> None:
        if self.state.startswith("FAULT"):
            self.log_warning(
                f"Motion rejected in state {self.state}"
            )
            return

        self.command_queue.append(
            motion_name
        )

        self.log_info(
            f"Queued motion: {motion_name}"
        )

        self.publish_status(
            f"QUEUED:{motion_name}:"
            f"{len(self.command_queue)}"
        )

    def execute_motion(
        self,
        motion_name: str,
    ) -> None:
        if not self.pico.connected:
            self.publish_status(
                "FAULT:PICO_DISCONNECTED"
            )
            return

        if motion_name == "home":
            command = "play home"
        else:
            command = f"seq {motion_name}"

        if not self.pico.send(command):
            self.publish_status(
                f"FAULT:SEND:{motion_name}"
            )
            return

        self.active_motion = motion_name
        self.motion_started_at = time.monotonic()

        self.publish_status(
            f"RUNNING:{motion_name}"
        )

    def complete_active_motion(self) -> None:
        completed = self.active_motion

        self.active_motion = None
        self.motion_started_at = 0.0

        if completed is not None:
            self.log_info(
                f"Completed motion: {completed}"
            )

        self.publish_status("READY")

    def stop(self) -> None:
        self.command_queue.clear()
        self.recording_pose_name = None
        self.recorded_channels.clear()

        if not self.pico.connected:
            self.active_motion = None
            self.publish_status("OFFLINE")
            return

        if not self.pico.send("stop"):
            self.publish_status(
                "FAULT:STOP_FAILED"
            )
            return

        self.active_motion = None
        self.motion_started_at = 0.0

        self.publish_status("STOPPED")

    def reload_poses(self) -> None:
        if self.active_motion is not None:
            self.log_warning(
                "Cannot reload poses during motion"
            )
            return

        self.on_pico_connected()

    def record_pose(
        self,
        pose_name: str,
    ) -> None:
        if not pose_name:
            self.publish_status(
                "ERROR:RECORD_NAME"
            )
            return

        if self.is_busy:
            self.log_warning(
                "Cannot record pose while motion is busy"
            )
            return

        if not self.pico.connected:
            self.publish_status(
                "FAULT:PICO_DISCONNECTED"
            )
            return

        self.recording_pose_name = pose_name
        self.recorded_channels = {}

        if not self.pico.send("where"):
            self.recording_pose_name = None

            self.publish_status(
                "FAULT:RECORD_REQUEST"
            )
            return

        self.publish_status(
            f"RECORDING:{pose_name}"
        )

    def process_record_line(
        self,
        line: str,
    ) -> None:
        if self.recording_pose_name is None:
            return

        match = re.search(
            r"CH(\d+)\s+"
            r"current:\s*(-?\d+)\s+"
            r"target:\s*(-?\d+)",
            line,
        )

        if not match:
            return

        channel = int(match.group(1))

        self.recorded_channels[
            str(channel)
        ] = {
            "current": int(match.group(2)),
            "target": int(match.group(3)),
        }

        if len(self.recorded_channels) < 16:
            return

        pose_name = self.recording_pose_name

        self.poses[pose_name] = dict(
            self.recorded_channels
        )

        self.recording_pose_name = None
        self.recorded_channels = {}

        if not self.save_poses():
            self.publish_status(
                f"FAULT:RECORD_SAVE:{pose_name}"
            )
            return

        command = self.create_loadpose_command(
            pose_name
        )

        if command is None or not self.pico.send(
            command
        ):
            self.publish_status(
                f"FAULT:RECORD_UPLOAD:{pose_name}"
            )
            return

        self.publish_status(
            f"RECORDED:{pose_name}"
        )

    def handle_pico_response(
        self,
        response: str,
    ) -> None:
        self.process_record_line(response)

        lower_response = response.lower()

        if response.startswith("ERR"):
            if self.active_motion is not None:
                failed_motion = self.active_motion
                self.active_motion = None

                self.publish_status(
                    f"FAULT:MOTION:"
                    f"{failed_motion}:{response}"
                )

            return

        if response.startswith("OK sequence "):
            self.complete_active_motion()
            return

        if (
            response.startswith("OK playing home")
            and self.active_motion == "home"
        ):
            # HOME command acknowledgement is immediate.
            # Allow physical movement time before READY.
            self.home_ready_at = (
                time.monotonic() + 3.5
            )
            self.startup_home_pending = True
            return

        if "sequence failed" in lower_response:
            failed_motion = self.active_motion
            self.active_motion = None

            self.publish_status(
                f"FAULT:SEQUENCE:"
                f"{failed_motion or 'unknown'}"
            )

    def publish_current_status(self) -> None:
        queue_size = len(self.command_queue)

        active = (
            self.active_motion
            if self.active_motion is not None
            else "none"
        )

        self.publish_status(
            f"{self.state};"
            f"busy={self.is_busy};"
            f"active={active};"
            f"queue={queue_size}"
        )

    def update(self) -> None:
        if not self.pico.connected:
            if self.state != "OFFLINE":
                self.publish_status("OFFLINE")
            return

        if self.upload_active:
            self.upload_next_pose()
            return

        if self.startup_home_pending:
            if time.monotonic() >= self.home_ready_at:
                self.startup_home_pending = False

                if self.active_motion == "home":
                    self.active_motion = None

                self.publish_status("READY")

            return

        if self.active_motion is not None:
            elapsed = (
                time.monotonic()
                - self.motion_started_at
            )

            if elapsed > self.motion_timeout_seconds:
                timed_out_motion = self.active_motion
                self.active_motion = None

                self.publish_status(
                    f"FAULT:TIMEOUT:"
                    f"{timed_out_motion}"
                )

            return

        if self.command_queue:
            next_motion = self.command_queue.popleft()

            self.execute_motion(next_motion)
            return

        if self.state in {
            "STOPPED",
            "RECORDED",
        }:
            self.publish_status("READY")

    def shutdown(self) -> None:
        self.command_queue.clear()
        self.active_motion = None
        self.recording_pose_name = None
        self.recorded_channels.clear()
