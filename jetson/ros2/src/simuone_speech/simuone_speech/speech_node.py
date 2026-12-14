#!/usr/bin/env python3

from __future__ import annotations

import queue
import subprocess
import tempfile
import threading
from pathlib import Path

import rclpy
from rclpy.node import Node
from std_msgs.msg import Bool, String


class SpeechNode(Node):
    """Piper text-to-speech manager for Simu-One."""

    MODEL_PATH = Path(
        "/home/vivek/piper/voices/"
        "en_US-lessac-medium.onnx"
    )

    CONFIG_PATH = Path(
        "/home/vivek/piper/voices/"
        "en_US-lessac-medium.onnx.json"
    )

    AUDIO_DEVICE = (
        "alsa_output.usb-"
        "Yichip_USB-Audio-1.0-00.analog-stereo"
    )

    def __init__(self) -> None:
        super().__init__("simuone_speech")

        self.speech_queue: queue.Queue[str] = queue.Queue()
        self.stop_event = threading.Event()

        self.say_subscription = self.create_subscription(
            String,
            "/simuone/speech/say",
            self.say_callback,
            10,
        )

        self.stop_subscription = self.create_subscription(
            String,
            "/simuone/speech/stop",
            self.stop_callback,
            10,
        )

        self.status_publisher = self.create_publisher(
            String,
            "/simuone/speech/status",
            10,
        )

        self.playing_publisher = self.create_publisher(
            Bool,
            "/simuone/speech/playing",
            10,
        )

        self.current_process: subprocess.Popen | None = None
        self.process_lock = threading.Lock()

        self.worker = threading.Thread(
            target=self.worker_loop,
            daemon=True,
        )
        self.worker.start()

        if not self.MODEL_PATH.exists():
            self.publish_status(
                f"FAULT:MODEL_NOT_FOUND:{self.MODEL_PATH}"
            )
        elif not self.CONFIG_PATH.exists():
            self.publish_status(
                f"FAULT:CONFIG_NOT_FOUND:{self.CONFIG_PATH}"
            )
        else:
            self.publish_status("READY")

        self.get_logger().info(
            "Simu-One Piper Speech Manager started"
        )

    def publish_status(self, status: str) -> None:
        message = String()
        message.data = status
        self.status_publisher.publish(message)

        self.get_logger().info(
            f"Speech state: {status}"
        )

    def publish_playing(self, playing: bool) -> None:
        message = Bool()
        message.data = playing
        self.playing_publisher.publish(message)

    def say_callback(self, message: String) -> None:
        text = message.data.strip()

        if not text:
            return

        self.speech_queue.put(text)

        self.publish_status(
            f"QUEUED:{self.speech_queue.qsize()}"
        )

    def stop_callback(self, message: String) -> None:
        command = message.data.strip().lower()

        if command not in {
            "stop",
            "cancel",
            "clear",
        }:
            return

        self.stop_speech()

    def stop_speech(self) -> None:
        while True:
            try:
                self.speech_queue.get_nowait()
                self.speech_queue.task_done()
            except queue.Empty:
                break

        with self.process_lock:
            if (
                self.current_process is not None
                and self.current_process.poll() is None
            ):
                self.current_process.terminate()

        self.publish_playing(False)
        self.publish_status("STOPPED")

    def synthesize(
        self,
        text: str,
        output_file: Path,
    ) -> bool:
        command = [
            "/usr/bin/python3",
            "-m",
            "piper",
            "--model",
            str(self.MODEL_PATH),
            "--config",
            str(self.CONFIG_PATH),
            "--output_file",
            str(output_file),
        ]

        try:
            result = subprocess.run(
                command,
                input=text + "\n",
                text=True,
                capture_output=True,
                timeout=30,
                check=False,
            )

            if result.returncode != 0:
                self.get_logger().error(
                    "Piper synthesis failed: "
                    + result.stderr.strip()
                )
                return False

            return output_file.exists()

        except subprocess.TimeoutExpired:
            self.get_logger().error(
                "Piper synthesis timed out"
            )
            return False

        except Exception as error:
            self.get_logger().error(
                f"Piper synthesis error: {error}"
            )
            return False

    def play_audio(
        self,
        output_file: Path,
    ) -> bool:
        command = [
            "/usr/bin/aplay",
            "-D",
            "plughw:0,0",
            str(output_file),
        ]

        try:
            with self.process_lock:
                self.current_process = subprocess.Popen(
                    command,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.PIPE,
                    text=True,
                )

            _, stderr = self.current_process.communicate()

            return_code = self.current_process.returncode

            with self.process_lock:
                self.current_process = None

            if return_code != 0:
                self.get_logger().error(
                    "Audio playback failed: "
                    + (stderr or "").strip()
                )
                return False

            return True

        except Exception as error:
            self.get_logger().error(
                f"Audio playback error: {error}"
            )

            with self.process_lock:
                self.current_process = None

            return False


    def speak(self, text: str) -> None:
        self.publish_playing(True)
        self.publish_status("SYNTHESIZING")

        with tempfile.TemporaryDirectory(
            prefix="simuone_speech_"
        ) as directory:
            output_file = Path(directory) / "speech.wav"

            if not self.synthesize(
                text,
                output_file,
            ):
                self.publish_playing(False)
                self.publish_status("FAULT:SYNTHESIS")
                return

            self.publish_status("PLAYING")

            if not self.play_audio(output_file):
                self.publish_playing(False)
                self.publish_status("FAULT:PLAYBACK")
                return

        self.publish_playing(False)
        self.publish_status("READY")

    def worker_loop(self) -> None:
        while not self.stop_event.is_set():
            try:
                text = self.speech_queue.get(
                    timeout=0.2
                )
            except queue.Empty:
                continue

            try:
                self.speak(text)
            finally:
                self.speech_queue.task_done()

    def destroy_node(self) -> None:
        self.stop_event.set()
        self.stop_speech()

        if self.worker.is_alive():
            self.worker.join(timeout=2)

        super().destroy_node()


def main(args=None) -> None:
    rclpy.init(args=args)

    node = SpeechNode()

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
