from __future__ import annotations

from copy import deepcopy
from dataclasses import asdict
from typing import Optional

from simuone_system_manager.managers.pico_serial import PicoSerialManager
from simuone_system_manager.models.robot_state import RobotState


class DisplayManager:
    def __init__(
        self,
        state: RobotState,
        pico: PicoSerialManager,
    ) -> None:
        self.state = state
        self.pico = pico

        self._last_snapshot: Optional[dict] = None
        self._last_minute: Optional[tuple[int, int]] = None

    def _send(self, command: str) -> bool:
        return self.pico.send(command)

    def force_full_refresh(self) -> None:
        self._last_snapshot = None
        self._last_minute = None
        self.update(force=True)

    def update(self, force: bool = False) -> None:
        with self.state.lock():
            snapshot = deepcopy(asdict(self.state))

        previous = self._last_snapshot

        if force or previous is None:
            self._send_all(snapshot)
            self._last_snapshot = snapshot
            return

        self._update_network(previous, snapshot)
        self._update_battery(previous, snapshot)
        self._update_vision(previous, snapshot)
        self._update_motion(previous, snapshot)
        self._update_speech(previous, snapshot)

        self._last_snapshot = snapshot

    def _send_all(self, snapshot: dict) -> None:
        network = snapshot["network"]
        battery = snapshot["battery"]
        vision = snapshot["vision"]
        motion = snapshot["motion"]
        speech = snapshot["speech"]

        self._send(
            f"WIFI {network['wifi_ssid']}"
        )

        self._send(
            f"IP {network['ip_address']}"
        )

        self._send(
            "JETSON CONNECTED"
            if network["jetson_connected"]
            else "JETSON OFFLINE"
        )

        self._send(
            "USB READY"
            if network["usb_ready"]
            else "USB NOT_READY"
        )

        self._send_battery_state(battery)
        self._send_vision_state(vision)
        self._send_motion_state(motion)
        self._send_speech_state(speech)

    def _update_network(
        self,
        previous: dict,
        current: dict,
    ) -> None:
        old = previous["network"]
        new = current["network"]

        if old["wifi_ssid"] != new["wifi_ssid"]:
            self._send(
                f"WIFI {new['wifi_ssid']}"
            )

        if old["ip_address"] != new["ip_address"]:
            self._send(
                f"IP {new['ip_address']}"
            )

        if old["jetson_connected"] != new["jetson_connected"]:
            self._send(
                "JETSON CONNECTED"
                if new["jetson_connected"]
                else "JETSON OFFLINE"
            )

        if old["usb_ready"] != new["usb_ready"]:
            self._send(
                "USB READY"
                if new["usb_ready"]
                else "USB NOT_READY"
            )

    def _update_battery(
        self,
        previous: dict,
        current: dict,
    ) -> None:
        old = previous["battery"]
        new = current["battery"]

        if old["percent"] != new["percent"]:
            percent = max(
                0,
                min(100, int(new["percent"])),
            )

            self._send(
                f"BATTERY {percent}"
            )

    def _send_battery_state(
        self,
        battery: dict,
    ) -> None:
        percent = max(
            0,
            min(100, int(battery["percent"])),
        )

        self._send(
            f"BATTERY {percent}"
        )

    def _update_vision(
        self,
        previous: dict,
        current: dict,
    ) -> None:
        old = previous["vision"]
        new = current["vision"]

        if old["camera_connected"] != new["camera_connected"]:
            self._send(
                "VISION_CAMERA CONNECTED"
                if new["camera_connected"]
                else "VISION_CAMERA OFFLINE"
            )

        if old["frames_active"] != new["frames_active"]:
            self._send(
                "VISION_FRAMES ACTIVE"
                if new["frames_active"]
                else "VISION_FRAMES STOPPED"
            )

        if old["recognition_ready"] != new["recognition_ready"]:
            self._send(
                "VISION_RECOGNITION READY"
                if new["recognition_ready"]
                else "VISION_RECOGNITION OFFLINE"
            )

        if old["face_detected"] != new["face_detected"]:
            self._send(
                "VISION_FACE DETECTED"
                if new["face_detected"]
                else "VISION_FACE NO_FACE"
            )

        if old["database_count"] != new["database_count"]:
            self._send(
                f"VISION_DATABASE {new['database_count']}"
            )

        if old["last_guest"] != new["last_guest"]:
            self._send(
                f"VISION_LAST {new['last_guest']}"
            )

    def _send_vision_state(self, vision: dict) -> None:
        self._send(
            "VISION_CAMERA CONNECTED"
            if vision["camera_connected"]
            else "VISION_CAMERA OFFLINE"
        )

        self._send(
            "VISION_FRAMES ACTIVE"
            if vision["frames_active"]
            else "VISION_FRAMES STOPPED"
        )

        self._send(
            "VISION_RECOGNITION READY"
            if vision["recognition_ready"]
            else "VISION_RECOGNITION OFFLINE"
        )

        self._send(
            "VISION_FACE DETECTED"
            if vision["face_detected"]
            else "VISION_FACE NO_FACE"
        )

        self._send(
            f"VISION_DATABASE {vision['database_count']}"
        )

        self._send(
            f"VISION_LAST {vision['last_guest']}"
        )

    def _update_motion(
        self,
        previous: dict,
        current: dict,
    ) -> None:
        old = previous["motion"]
        new = current["motion"]

        if (
            old["controller_connected"] !=
            new["controller_connected"]
        ):
            self._send(
                "MOTION_CONTROLLER CONNECTED"
                if new["controller_connected"]
                else "MOTION_CONTROLLER OFFLINE"
            )

        if old["driver_ready"] != new["driver_ready"]:
            self._send(
                "MOTION_DRIVER READY"
                if new["driver_ready"]
                else "MOTION_DRIVER NOT_READY"
            )

        if old["servos_enabled"] != new["servos_enabled"]:
            self._send(
                "MOTION_SERVOS ENABLED"
                if new["servos_enabled"]
                else "MOTION_SERVOS DISABLED"
            )

        if old["active_motion"] != new["active_motion"]:
            self._send(
                f"MOTION_ACTIVE {new['active_motion']}"
            )

        if old["sequence_status"] != new["sequence_status"]:
            self._send(
                f"MOTION_SEQUENCE {new['sequence_status']}"
            )

        if old["last_command"] != new["last_command"]:
            self._send(
                f"MOTION_LAST {new['last_command']}"
            )

    def _send_motion_state(self, motion: dict) -> None:
        self._send(
            "MOTION_CONTROLLER CONNECTED"
            if motion["controller_connected"]
            else "MOTION_CONTROLLER OFFLINE"
        )

        self._send(
            "MOTION_DRIVER READY"
            if motion["driver_ready"]
            else "MOTION_DRIVER NOT_READY"
        )

        self._send(
            "MOTION_SERVOS ENABLED"
            if motion["servos_enabled"]
            else "MOTION_SERVOS DISABLED"
        )

        self._send(
            f"MOTION_ACTIVE {motion['active_motion']}"
        )

        self._send(
            f"MOTION_SEQUENCE {motion['sequence_status']}"
        )

        self._send(
            f"MOTION_LAST {motion['last_command']}"
        )

    def _update_speech(
        self,
        previous: dict,
        current: dict,
    ) -> None:
        old = previous["speech"]
        new = current["speech"]

        if old["output_connected"] != new["output_connected"]:
            self._send(
                "SPEECH_OUTPUT CONNECTED"
                if new["output_connected"]
                else "SPEECH_OUTPUT OFFLINE"
            )

        if old["tts_ready"] != new["tts_ready"]:
            self._send(
                "SPEECH_TTS READY"
                if new["tts_ready"]
                else "SPEECH_TTS LOADING"
            )

        if old["playing"] != new["playing"]:
            self._send(
                "SPEECH_PLAYBACK SPEAKING"
                if new["playing"]
                else "SPEECH_PLAYBACK IDLE"
            )

        if old["device"] != new["device"]:
            self._send(
                f"SPEECH_DEVICE {new['device']}"
            )

        if old["volume"] != new["volume"]:
            self._send(
                f"SPEECH_VOLUME {new['volume']}"
            )

        if old["last_phrase"] != new["last_phrase"]:
            self._send(
                f"SPEECH_LAST {new['last_phrase']}"
            )

    def _send_speech_state(self, speech: dict) -> None:
        self._send(
            "SPEECH_OUTPUT CONNECTED"
            if speech["output_connected"]
            else "SPEECH_OUTPUT OFFLINE"
        )

        self._send(
            "SPEECH_TTS READY"
            if speech["tts_ready"]
            else "SPEECH_TTS LOADING"
        )

        self._send(
            "SPEECH_PLAYBACK SPEAKING"
            if speech["playing"]
            else "SPEECH_PLAYBACK IDLE"
        )

        self._send(
            f"SPEECH_DEVICE {speech['device']}"
        )

        self._send(
            f"SPEECH_VOLUME {speech['volume']}"
        )

        self._send(
            f"SPEECH_LAST {speech['last_phrase']}"
        )

    def boot_progress(self, percent: int, status: str) -> bool:
        percent = max(0, min(100, int(percent)))
        return self._send(f"BOOT {percent}|{status}")

    def boot_complete(self) -> bool:
        return self._send("BOOT_COMPLETE")

    def show_known_guest(self, name: str) -> bool:
        name = name.strip()

        if not name:
            return False

        return self._send(
            f"GUEST Welcome|{name}"
        )

    def show_unknown_guest(self) -> bool:
        return self._send("GUEST Namaste|")

    def complete_greeting(self) -> bool:
        return self._send("GREETING_DONE")
