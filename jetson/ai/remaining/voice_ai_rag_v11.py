#!/usr/bin/env python3
"""Simu One v11: hands-free, turn-taking voice conversation.

Run on the Jetson beside voice_ai_rag_v10.py. No robot service modifications.

- Listens for speech automatically (no Enter key) and stops at silence.
- Uses ElevenLabs Scribe v2 for transcription.
- Reuses the proven v10 chat/search routing, Nemotron, Exa and Piper Amy.
- Pauses microphone capture during API processing and Amy playback.
- Says goodbye and exits on spoken 'stop listening' or 'goodbye'.

Energy-based voice activity detection (VAD) is a simple first step; adjust
--threshold for noisy/quiet environments. It is not a wake-word detector.
"""

import argparse
from collections import deque
import json
import math
import os
from pathlib import Path
import re
import select
import subprocess
import tempfile
import time
import urllib.error
import urllib.request
import wave

import voice_ai_rag_v10 as core

SAMPLE_RATE = 48000
FRAME_SECONDS = 0.10
FRAME_BYTES = int(SAMPLE_RATE * FRAME_SECONDS) * 2
STT_ENDPOINT = "https://api.elevenlabs.io/v1/speech-to-text"


def find_digitek_device():
    """Resolve a changing ALSA card number; never assume card 3 is USB."""
    result = subprocess.run(
        ["arecord", "-l"], text=True, capture_output=True,
        timeout=10, check=True
    )
    patterns = (
        r"^card\s+(\d+):\s+\S+\s+\[USB Composite Device\],\s+device\s+(\d+):",
        r"^card\s+(\d+):\s+\S+\s+\[.*Jieli.*\],\s+device\s+(\d+):",
    )
    for pattern in patterns:
        match = re.search(pattern, result.stdout, re.I | re.M)
        if match:
            return f"plughw:{int(match.group(1))},{int(match.group(2))}"
    raise RuntimeError(
        "Digitek USB Composite Device was not found in 'arecord -l'. "
        "Check USB receiver; specify --mic-device only after identifying it.\n" +
        result.stdout[:1800]
    )


def frame_rms(pcm):
    """RMS on mono signed 16-bit PCM (Jetson ARM64 uses little endian)."""
    values = memoryview(pcm).cast("h")
    if not values:
        return 0.0
    return math.sqrt(sum(int(v) * int(v) for v in values) / len(values))


def next_frame(stream, proc, timeout=3.0):
    """Read one PCM frame with deadline, detecting unplugged or stalled USB input."""
    frame = bytearray()
    deadline = time.monotonic() + timeout
    while len(frame) < FRAME_BYTES:
        left = deadline - time.monotonic()
        if left <= 0:
            raise RuntimeError("Microphone stopped streaming PCM audio (3-second timeout)")
        ready, _, _ = select.select([stream], [], [], left)
        if not ready:
            raise RuntimeError("Microphone stream stalled; verify USB receiver")
        data = os.read(stream.fileno(), FRAME_BYTES - len(frame))
        if not data:
            raise RuntimeError(f"Microphone stream ended unexpectedly (arecord code {proc.poll()})")
        frame.extend(data)
    return bytes(frame)


def capture_utterance(read_frame, args, notify=print):
    """Capture one user utterance from a function returning 100-ms PCM frames.

    Raises RuntimeError on I/O failure. Returns bytes or None after inactivity.
    Does not send audio to an API or modify any sound card settings.
    """
    quiet_samples = [frame_rms(read_frame()) for _ in range(8)]
    # Quiet calibration lasts 0.8 seconds. Do not speak during this short period.
    baseline = sorted(quiet_samples)[len(quiet_samples) // 2]
    threshold = max(float(args.threshold), baseline * 3.0)
    notify(f"Mic noise level: {baseline:.0f}; speech threshold: {threshold:.0f}")
    notify("LISTENING — speak naturally. I will stop recording after silence.")
    pre_roll = deque(maxlen=5)
    frames = []
    started = False
    spoken_frames = 0
    silence_frames = 0
    start_frames = max(1, round(args.start_timeout / FRAME_SECONDS))
    end_frames = max(1, round(args.end_silence / FRAME_SECONDS))
    max_frames = max(1, round(args.max_speech / FRAME_SECONDS))
    idle_frames = 0

    while True:
        chunk = read_frame()
        is_voice = frame_rms(chunk) >= threshold
        if not started:
            pre_roll.append(chunk)
            idle_frames += 1
            if is_voice:
                started = True
                frames = list(pre_roll)
                spoken_frames = 1
                silence_frames = 0
                notify("Speech detected...")
            elif idle_frames >= start_frames:
                return None
            continue

        frames.append(chunk)
        if is_voice:
            spoken_frames += 1
            silence_frames = 0
        else:
            silence_frames += 1

        if (silence_frames >= end_frames or len(frames) >= max_frames):
            # Filter short clicks, brief fan noise, and other false starts.
            if spoken_frames < 3:
                notify("Ignored brief sound. Listening again...")
                frames = []
                pre_roll.clear()
                started = False
                spoken_frames = 0
                silence_frames = 0
                idle_frames = 0
                continue
            notify(f"End of speech ({len(frames) * FRAME_SECONDS:.1f} seconds recorded).")
            return b"".join(frames)


def record_wav(args, destination):
    device = args.mic_device or find_digitek_device()
    print("Recording from", device)
    # Use a *new* arecord only when actively listening, and always close it
    # before transcription, searching, or robot speech to prevent self-hearing.
    command = [
        "arecord", "-q", "-D", device, "-f", "S16_LE",
        "-r", str(SAMPLE_RATE), "-c", "1", "-t", "raw"
    ]
    proc = subprocess.Popen(
        command, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL, bufsize=0
    )
    try:
        assert proc.stdout is not None
        pcm = capture_utterance(
            lambda: next_frame(proc.stdout, proc), args
        )
    finally:
        if proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=3)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait(timeout=3)
        if proc.stdout is not None:
            proc.stdout.close()

    if pcm is None:
        return False
    with wave.open(str(destination), "wb") as output:
        output.setnchannels(1)
        output.setsampwidth(2)
        output.setframerate(SAMPLE_RATE)
        output.writeframes(pcm)
    return True


def transcribe_with_scribe(wav_file):
    """Send captured WAV to the same Scribe v2 model used by v10."""
    api_key = os.getenv("ELEVENLABS_API_KEY")
    if not api_key:
        raise RuntimeError("ELEVENLABS_API_KEY is not exported in this SSH session")
    boundary = "----SimuOneScribeV2FormBoundary"
    audio = Path(wav_file).read_bytes()
    crlf = b"\r\n"
    body = (
        (f"--{boundary}\r\nContent-Disposition: form-data; name=\"model_id\"\r\n\r\nscribe_v2\r\n").encode()
        + (f"--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"speech.wav\"\r\n"
           "Content-Type: audio/wav\r\n\r\n").encode()
        + audio + crlf + f"--{boundary}--\r\n".encode()
    )
    request = urllib.request.Request(
        STT_ENDPOINT,
        data=body,
        headers={
            "xi-api-key": api_key,
            "Content-Type": f"multipart/form-data; boundary={boundary}",
            "Accept": "application/json",
        },
        method="POST",
    )
    print("Sending audio to ElevenLabs Scribe v2...")
    for attempt in range(3):
        try:
            with urllib.request.urlopen(request, timeout=70) as response:
                data = json.load(response)
            break
        except urllib.error.HTTPError as exc:
            snippet = exc.read(450).decode("utf-8", errors="replace")
            if exc.code in (429, 500, 502, 503, 504) and attempt < 2:
                print(f"Scribe is busy (HTTP {exc.code}). Retrying...")
                time.sleep(3)
                continue
            raise RuntimeError(f"Scribe returned HTTP {exc.code}: {snippet}") from exc
    if not isinstance(data, dict):
        raise RuntimeError("Scribe returned an unexpected result")
    language = data.get("language_code") or data.get("language_id") or "unknown"
    text = data.get("text")
    print("Detected language:", language)
    if not isinstance(text, str):
        raise RuntimeError("Scribe did not return transcript text")
    return text.strip()


def is_stop_phrase(question):
    utterance = re.sub(r"[^\w\s]", " ", question.casefold())
    utterance = " ".join(utterance.split())
    utterance = re.sub(r"^(?:hey\s+)?simu\s+one\s+", "", utterance)
    return utterance in {
        "stop listening", "stop the conversation", "stop conversation",
        "end the conversation", "end conversation", "goodbye", "good bye",
        "bye", "bye bye", "quit", "exit", "please stop listening",
        "please stop", "that s all", "thats all", "we are done",
    }


def main():
    parser = argparse.ArgumentParser(description="Simu One v11: no-keyboard hands-free voice chat")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--handsfree", action="store_true", help="Listen and answer continuously until a spoken stop command")
    group.add_argument("--mic-test", action="store_true", help="Test automatic speech detection once without using any API credits")
    parser.add_argument("--speak", action="store_true", help="Speak replies with the existing local Piper Amy voice")
    parser.add_argument("--mic-device", default=None, help="Explicit ALSA capture device; normally auto-detected")
    parser.add_argument("--audio-device", default="plughw:0,0", help="Piper Amy output device")
    parser.add_argument("--search-provider", choices=("exa", "tavily"), default="exa")
    parser.add_argument("--threshold", type=int, default=350, help="Minimum speech RMS, default 350")
    parser.add_argument("--end-silence", type=float, default=1.15, help="Seconds of silence ending an utterance, default 1.15")
    parser.add_argument("--start-timeout", type=float, default=45.0, help="Quiet listen window before auto-restarting, default 45 sec")
    parser.add_argument("--max-speech", type=float, default=18.0, help="Maximum duration of one utterance, default 18 sec")
    args = parser.parse_args()
    if args.threshold <= 0 or not 0.45 <= args.end_silence <= 4.0 or not 2 <= args.max_speech <= 40 or not 3 <= args.start_timeout <= 600:
        parser.error("Invalid VAD settings; check threshold, silence and time limits")
    if args.handsfree:
        needed = ("NVIDIA_API_KEY", "ELEVENLABS_API_KEY")
        missing = [x for x in needed if not os.getenv(x)]
        if missing:
            parser.error("Missing API keys in this SSH session: " + ", ".join(missing))
        if not (os.getenv("EXA_API_KEY") or os.getenv("TAVILY_API_KEY")):
            print("Warning: No Exa or Tavily key. Casual conversation works; web searches cannot.")
    # Fail immediately with meaningful message if USB microphone isn't present.
    mic = args.mic_device or find_digitek_device()
    print("Simu One hands-free microphone:", mic)
    print("Each microphone turn begins with 0.8 seconds of quiet calibration.")
    print("Say 'stop listening' or 'goodbye' to exit. Ctrl+C remains an emergency exit.")
    history = []
    failures = 0
    try:
        while True:
            with tempfile.TemporaryDirectory(prefix="simuone_v11_") as folder:
                wav = Path(folder) / "question.wav"
                try:
                    got_audio = record_wav(args, wav)
                    failures = 0
                except Exception as exc:
                    failures += 1
                    print("Microphone problem:", str(exc)[:250])
                    if failures >= 3:
                        print("Stopped after 3 microphone errors to avoid an endless failure loop.")
                        break
                    time.sleep(2)
                    continue
                if not got_audio:
                    if args.mic_test:
                        print("No speech detected during test window.")
                        break
                    print("No speech heard. Still listening...")
                    continue
                print("Captured WAV:", wav.stat().st_size, "bytes")
                if args.mic_test:
                    print("MIC TEST PASSED: Automatic speech capture worked, with no API call.")
                    break
                try:
                    question = transcribe_with_scribe(wav)
                except Exception as exc:
                    print("Transcription failed:", str(exc)[:300])
                    print("Returning to listening mode...")
                    continue
            if not question:
                print("No words recognized. Listening again...")
                continue
            print("\nYOU SAID:", question)
            if is_stop_phrase(question):
                print("SIMU ONE: Goodbye. I'll stop listening now.")
                if args.speak:
                    try:
                        core.piper_amy_speak("Goodbye. I will stop listening now.", args.audio_device)
                    except Exception as exc:
                        print("Goodbye voice failed:", str(exc)[:200])
                break
            # Only answers call the existing v10 router/search/TTS, unchanged.
            response_args = argparse.Namespace(
                speak=args.speak,
                tts="amy",
                audio_device=args.audio_device,
                voice_id="",
                tts_model="eleven_v3",
                search_provider=args.search_provider,
            )
            try:
                core.answer_one_question(question, response_args, history)
            except Exception as exc:
                print("Answer error:", str(exc)[:400])
                if args.speak:
                    try:
                        core.piper_amy_speak(
                            "Sorry, I could not complete that request. Please try again.",
                            args.audio_device
                        )
                    except Exception as voice_exc:
                        print("Error voice also failed:", str(voice_exc)[:180])
            # The mic was closed before replying. Allow speaker audio to decay
            # before re-opening the mic, to avoid Simu One hearing itself.
            time.sleep(0.9)
            print("\nREADY FOR NEXT QUESTION — no keyboard needed.\n")
    except KeyboardInterrupt:
        print("\nHands-free assistant stopped by Ctrl+C. No robot service was changed.")


if __name__ == "__main__":
    main()
