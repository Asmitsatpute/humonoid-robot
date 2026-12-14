#!/usr/bin/env python3

import json
import os
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

import rclpy
from rclpy.node import Node
from std_msgs.msg import String

HOME = Path.home()
WHISPER = HOME / "simuone_ai_ws/whisper.cpp"
MODEL = "nvidia/nemotron-3-ultra-550b-a55b"
API_URL = "https://integrate.api.nvidia.com/v1/chat/completions"


def record_and_transcribe(folder):
    raw = folder / "microphone.wav"
    converted = folder / "microphone_16k.wav"
    output = folder / "transcript"

    print("\nSpeak into Simu One's microphone for 8 seconds.")

    subprocess.run([
        "arecord",
        "-D", "plughw:3,0",
        "-f", "S16_LE",
        "-r", "48000",
        "-c", "1",
        "-d", "8",
        str(raw)
    ], check=True)

    subprocess.run([
        "ffmpeg", "-nostdin", "-y",
        "-loglevel", "error",
        "-i", str(raw),
        "-ar", "16000",
        "-ac", "1",
        "-c:a", "pcm_s16le",
        str(converted)
    ], check=True)

    print("\nTranscribing speech...")

    subprocess.run([
        "nice", "-n", "10",
        str(WHISPER / "build/bin/whisper-cli"),
        "-m", str(WHISPER / "models/ggml-tiny.en.bin"),
        "-f", str(converted),
        "-t", "2",
        "-l", "en",
        "-nt",
        "-otxt",
        "-of", str(output)
    ], check=True)

    transcript = output.with_suffix(".txt")
    text = transcript.read_text(encoding="utf-8").strip()

    if not text:
        raise RuntimeError("No speech was recognized.")

    print("\nYOU SAID:", text)
    return text


def ask_nemotron(question):
    key = os.environ.get("NVIDIA_API_KEY")

    if not key:
        raise RuntimeError("NVIDIA_API_KEY is not configured.")

    payload = {
        "model": MODEL,
        "messages": [
            {
                "role": "system",
                "content": (
                    "You are Simu One, a friendly humanoid "
                    "receptionist at Simusoft Technologies. "
                    "Respond in one or two short, natural sentences. "
                    "You can answer questions but cannot directly "
                    "operate the robot's hardware."
                )
            },
            {
                "role": "user",
                "content": question
            }
        ],
        "temperature": 1.0,
        "top_p": 0.95,
        "max_tokens": 256,
        "stream": False,
        "chat_template_kwargs": {
            "enable_thinking": False
        }
    }

    request = urllib.request.Request(
        API_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {key}",
            "Content-Type": "application/json"
        },
        method="POST"
    )

    print("\nAsking Nemotron...")

    with urllib.request.urlopen(request, timeout=120) as response:
        result = json.load(response)

    answer = result["choices"][0]["message"]["content"]

    if not isinstance(answer, str) or not answer.strip():
        raise RuntimeError("Nemotron returned no spoken answer.")

    return answer.strip()


def speak(answer):
    rclpy.init()
    node = Node("simuone_ai_voice_test")

    try:
        publisher = node.create_publisher(
            String,
            "/simuone/speech/say",
            10
        )

        start = time.monotonic()

        while publisher.get_subscription_count() == 0:
            if time.monotonic() - start > 10:
                raise RuntimeError(
                    "Simu One speech node is not subscribed."
                )

            rclpy.spin_once(node, timeout_sec=0.2)

        message = String()
        message.data = answer

        publisher.publish(message)
        rclpy.spin_once(node, timeout_sec=1.0)

        print("\nResponse sent to Simu One's speaker.")

    finally:
        node.destroy_node()
        rclpy.shutdown()


def main():
    with tempfile.TemporaryDirectory() as directory:
        folder = Path(directory)

        question = record_and_transcribe(folder)
        answer = ask_nemotron(question)

        print("\nSIMU ONE:", answer)

        speak(answer)


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print("Voice AI test failed:", error)
        sys.exit(1)
