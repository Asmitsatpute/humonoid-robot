#!/usr/bin/env python3

import json
import os
import subprocess

import voice_ai_test
from voice_ai_live import ask_live_nemotron


def record_and_transcribe(folder):
    audio = folder / "speech.wav"
    result = folder / "scribe_result.json"

    print("\nSpeak your English question now (12 seconds)...")

    subprocess.run([
        "arecord",
        "-D", "plughw:2,0",
        "-f", "S16_LE",
        "-r", "48000",
        "-c", "1",
        "-d", "12",
        str(audio)
    ], check=True)

    print("\nSending audio to ElevenLabs Scribe v2...")

    command = [
        "curl",
        "--fail-with-body",
        "-sS",
        "--retry", "2",
        "--retry-delay", "3",
        "--connect-timeout", "10",
        "--max-time", "90",
        "https://api.elevenlabs.io/v1/speech-to-text",
        "-H", "xi-api-key: " + os.environ["ELEVENLABS_API_KEY"],
        "-F", "model_id=scribe_v2",
        "-F", "file=@" + str(audio),
        "-o", str(result)
    ]

    completed = subprocess.run(
        command,
        capture_output=True,
        text=True
    )

    if completed.returncode != 0:
        error = (
            result.read_text(encoding="utf-8")
            if result.exists()
            else completed.stderr
        )
        raise RuntimeError(
            "Scribe transcription failed: " + error[:500]
        )

    data = json.loads(result.read_text(encoding="utf-8"))
    question = data.get("text", "").strip()

    if not question:
        raise RuntimeError("No speech was recognized.")

    print("\nDetected language:", data.get("language_code"))
    print("YOU SAID:", question)

    return question


def print_only(answer):
    print("\nSpeaker playback disabled for this test.")


if __name__ == "__main__":
    required = [
        "ELEVENLABS_API_KEY",
        "NVIDIA_API_KEY",
        "TAVILY_API_KEY"
    ]

    missing = [key for key in required if not os.getenv(key)]

    if missing:
        raise SystemExit(
            "Missing API keys: " + ", ".join(missing)
        )

    voice_ai_test.record_and_transcribe = record_and_transcribe
    voice_ai_test.ask_nemotron = ask_live_nemotron
    voice_ai_test.speak = print_only

    voice_ai_test.main()
