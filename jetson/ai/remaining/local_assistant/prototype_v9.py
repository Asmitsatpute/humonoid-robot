import audioop
import collections
import json
import os
import re
import select
import subprocess
import tempfile
import time
import urllib.request
import wave
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import webrtcvad
from piper import PiperVoice
import threading
from interrupt_audio import play
from reference_lookup_extractive import prepare

ROOT = Path.home() / "simuone_ai_ws"
SILENCE_MS = 600
history = []

def chat(messages, stream=True):
    payload = {
        "model": "qwen3.5:2b-q4_K_M",
        "messages": [{
            "role": "system",
            "content": "You are Simu One, a helpful robot. Answer the user's latest question directly in plain English. Use one or two concise sentences. Use conversation history only when relevant. For unclear or incomplete questions, ask a brief clarification. Answer ordinary educational questions normally. Do not invent specifications or sensor ranges. Mention lack of live information only when the question requires current facts. Do not claim current facts are verified. Do not claim to perform physical actions. Avoid introductions and repeated offers of help."
        }] + messages,
        "think": False,
        "stream": stream,
        "keep_alive": "30m",
        "options": {
            "num_ctx": 2048,
            "num_predict": 140,
            "temperature": 0.2
        }
    }
    req = urllib.request.Request(
        "http://127.0.0.1:11434/api/chat",
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"}
    )
    return urllib.request.urlopen(req, timeout=180)

def listen():
    vad = webrtcvad.Vad(2)
    pre = collections.deque(maxlen=25)
    votes = collections.deque(maxlen=10)
    frames, pending = [], b""
    active = False
    silent = 0
    start = time.monotonic()
    speech_start = None
    print("\nLISTENING — ask a question. Ctrl+C exits.", flush=True)
    proc = subprocess.Popen([
        "arecord", "-q", "-D", "plughw:CARD=Device,DEV=0",
        "-f", "S16_LE", "-r", "48000", "-c", "1", "-t", "raw"
    ], stdout=subprocess.PIPE, bufsize=0)
    try:
        while True:
            now = time.monotonic()
            if not active and now - start > 30:
                return None
            if active and now - speech_start > 20:
                print("Question too long for this test; please ask again.")
                return None
            ready, _, _ = select.select([proc.stdout], [], [], 0.2)
            if not ready:
                if proc.poll() is not None:
                    raise RuntimeError("Microphone recorder stopped.")
                continue
            chunk = os.read(proc.stdout.fileno(), 8192)
            if not chunk:
                raise RuntimeError("Microphone audio stream ended.")
            pending += chunk
            while len(pending) >= 1920:
                frame, pending = pending[:1920], pending[1920:]
                speech = vad.is_speech(frame, 48000)
                if not active:
                    pre.append(frame)
                    votes.append(speech and audioop.rms(frame, 2) >= 600)
                    if len(votes) == 10 and sum(votes) >= 7:
                        active = True
                        speech_start = time.monotonic()
                        frames.extend(pre)
                        print("Hearing you...", flush=True)
                else:
                    frames.append(frame)
                    silent = 0 if speech else silent + 1
                    if silent * 20 >= SILENCE_MS:
                        return b"".join(frames), time.perf_counter()
    finally:
        if proc.poll() is None:
            proc.terminate()
        try:
            proc.wait(timeout=3)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()
        proc.stdout.close()

def transcribe(audio, folder):
    data, _ = audioop.ratecv(audio, 2, 1, 48000, 16000, None)
    path = str(folder / "question.wav")
    with wave.open(path, "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(16000)
        wav.writeframes(data)
    result = subprocess.run([
        "curl", "--silent", "--show-error", "--fail-with-body",
        "--max-time", "60", "http://127.0.0.1:8178/inference",
        "-F", f"file=@{path}", "-F", "response_format=json"
    ], capture_output=True, text=True, timeout=65)
    if result.returncode:
        raise RuntimeError(result.stderr + result.stdout)
    return json.loads(result.stdout).get("text", "").strip()

def take_phrase(text):
    # Prefer punctuation boundaries.
    for match in re.finditer(r'[.!?,;:]\s+', text):
        candidate = text[:match.end()].strip()
        if match.group()[0] in ".!?" or len(candidate.split()) >= 6:
            return candidate, text[match.end():]

    # If punctuation is delayed, release eight complete words.
    # Leave the next word buffered because it may still be streaming.
    words = list(re.finditer(r"\S+", text))
    if len(words) >= 9:
        cut = words[7].end()
        return text[:cut].strip(), text[cut:].lstrip()

    return None, text


def respond(question, voice, folder, ended):
    timing = {}
    cancelled = threading.Event()
    pending = ""
    answer = ""
    futures = []
    completed = False

    def speak(text, index):
        if cancelled.is_set():
            return
        path = str(folder / f"reply_{index}.wav")
        with wave.open(path, "wb") as wav:
            voice.synthesize_wav(text, wav)
        timing.setdefault("playback", time.perf_counter() - ended)
        if not cancelled.is_set():
            play(path, cancelled)

    messages = prepare(question, history)
    if messages is None:
        return
    if isinstance(messages, dict):
        answer = messages["spoken_reference"]
        print("Simu One: " + answer, flush=True)
        speak(answer, 0)
        print(
            f"First playback launch: {timing['playback']:.3f}s "
            "after turn detection"
        )
        return
    print("Simu One: ", end="", flush=True)
    with ThreadPoolExecutor(max_workers=1) as worker:
        with chat(messages) as response:
            for line in response:
                if cancelled.is_set():
                    break
                if not line.strip():
                    continue
                event = json.loads(line)
                if event.get("error"):
                    raise RuntimeError(event["error"])
                text = event.get("message", {}).get("content", "")
                if text:
                    timing.setdefault("text", time.perf_counter() - ended)
                    print(text, end="", flush=True)
                    answer += text
                    pending += text
                    while True:
                        phrase, remaining = take_phrase(pending)
                        if phrase is None:
                            break
                        pending = remaining
                        futures.append(worker.submit(
                            speak, phrase, len(futures)
                        ))
                if event.get("done"):
                    completed = True
                    if event.get("done_reason") == "length":
                        print("\n[Answer reached the test length limit.]")
        if not completed and not cancelled.is_set():
            raise RuntimeError("Model stream ended without completion.")
        if pending.strip() and not cancelled.is_set():
            futures.append(worker.submit(
                speak, pending.strip(), len(futures)
            ))
        for future in futures:
            future.result()

    if answer.strip() and not cancelled.is_set():
        history.extend([
            {"role": "user", "content": question},
            {"role": "assistant", "content": answer}
        ])
        del history[:-6]
    print()
    for key, label in [
        ("text", "First text"),
        ("playback", "First playback launch")
    ]:
        if key in timing:
            print(f"{label}: {timing[key]:.3f}s after turn detection")

def main():
    print("Loading Piper and warming Qwen...", flush=True)
    voice = PiperVoice.load(str(
        ROOT / "voices/en_US-ryan-medium.onnx"
    ))
    with chat([{"role": "user", "content": "Say hello."}], False) as response:
        result = json.load(response)
        if result.get("error"):
            raise RuntimeError(result["error"])
    with tempfile.TemporaryDirectory(prefix="simuone_warmup_") as temp:
        with wave.open(str(Path(temp) / "warmup.wav"), "wb") as wav:
            voice.synthesize_wav(
                "Hello Simu One. Why do robots need sensors?", wav
            )
        print("Warming Whisper...", flush=True)
        with wave.open(str(Path(temp) / "warmup.wav"), "rb") as wav:
            warm_audio, _ = audioop.ratecv(
                wav.readframes(wav.getnframes()),
                wav.getsampwidth(), wav.getnchannels(),
                wav.getframerate(), 48000, None
            )
        transcribe(warm_audio, Path(temp))

    print("Ready. English prototype; wait for LISTENING before speaking.")
    print("Say 'end session' to exit or 'clear conversation' to reset.")
    subprocess.run(["free", "-h"])

    while True:
        captured = listen()
        if captured is None:
            continue
        audio, ended = captured
        with tempfile.TemporaryDirectory(prefix="simuone_turn_") as temp:
            folder = Path(temp)
            question = transcribe(audio, folder)
            if re.fullmatch(r"(?:\s*\[[^\]\n]+\]\s*)+", question):
                print(f"Ignored non-speech annotation: {question}", flush=True)
                continue
            print(f"Heard: {question}", flush=True)
            print(f"Transcript: {time.perf_counter() - ended:.3f}s")
            normalized = re.sub(r"[^a-z ]", "", question.lower()).strip()
            if normalized == "end session":
                break
            if normalized == "clear conversation":
                history.clear()
                print("Conversation cleared.")
                continue
            if not normalized or normalized in ("inaudible", "blankaudio"):
                print("No usable speech recognized. Please repeat.")
                continue
            respond(question, voice, folder, ended)
        subprocess.run(["free", "-h"])

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nAssistant stopped.")
    except Exception as error:
        print(f"\nAssistant stopped because of an error: {error}")
        raise SystemExit(1)
