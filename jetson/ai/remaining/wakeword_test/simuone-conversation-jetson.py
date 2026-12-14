import json
import os
import select
import subprocess
import sys
import tempfile
import time
import uuid
import wave
from collections import deque
from pathlib import Path

import numpy as np
from openwakeword.utils import AudioFeatures

MIC = "plughw:CARD=Device,DEV=0"
SPEAKER = "plughw:CARD=Audio,DEV=0"
RATE, FRAME = 16000, 320
QUESTION_TIMEOUT = 8.0
CONTINUATION_TIMEOUT = 5.0
QUESTION_PAUSE_FRAMES = 80     # 1.6 seconds
QUESTION_LIMIT_FRAMES = 2250  # 45 seconds
OFFICE = "varun@192.168.1.50"
IDENTITY = Path.home() / ".ssh/simuone_upload_ed25519"
SSH = ["ssh", "-T", "-o", "BatchMode=yes", "-o", "IdentitiesOnly=yes",
       "-o", "ConnectTimeout=5", "-i", str(IDENTITY), OFFICE]
BRIDGE = "http://127.0.0.1:18139"
BEEP = Path("wake-beep.wav")

def read_wav(path):
    with wave.open(str(path), "rb") as wav:
        if (wav.getframerate(), wav.getnchannels(), wav.getsampwidth()) != (RATE, 1, 2):
            raise ValueError(f"Expected 16 kHz mono PCM in {path}")
        return np.frombuffer(wav.readframes(wav.getnframes()), dtype="<i2")

def write_wav(path, samples):
    with wave.open(str(path), "wb") as wav:
        wav.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
        wav.writeframes(samples.astype("<i2").tobytes())

def wake_input(samples):
    length = len(samples)
    if not length:
        return np.zeros(32000, dtype=np.int16)
    frames = np.pad(samples, (0, (-length) % FRAME)).reshape(-1, FRAME)
    level = np.sqrt(np.mean(frames.astype(np.float32) ** 2, axis=1))
    active = np.flatnonzero(level >= max(32, float(level.max()) * 0.08))
    if len(active):
        first = max(0, active[0] - 2) * FRAME
        last = min(length, (active[-1] + 3) * FRAME)
        samples = samples[first:last]
    samples = samples[:32000]
    return np.pad(samples, (0, 32000 - len(samples)))

recordings = Path("recordings")
original = recordings / "speaker-lq_c4hyk"
recheck = recordings / "wake-recheck-bplxq040"
wake_clips = sorted(original.glob("*-wake.wav"))
other_clips = sorted(original.glob("*-other.wav"))
training = [(path, 1) for path in wake_clips] + [(path, -1) for path in other_clips]
training += [(recheck / f"{i:02d}.wav", 1 if i in (7, 10, 12) else -1)
             for i in range(1, 13)]
if len(training) != 30:
    raise SystemExit(f"Expected 30 saved wake training clips, found {len(training)}.")
for path in (IDENTITY, BEEP, *(path for path, _ in training)):
    if not path.is_file():
        raise SystemExit(f"Missing file: {path}")

extractor = AudioFeatures(
    inference_framework="onnx",
    melspec_model_path="embedding-models/melspectrogram.onnx",
    embedding_model_path="embedding-models/embedding_model.onnx",
    ncpu=1,
)
print("Training on 30 clips...")
clips = np.stack([wake_input(read_wav(path)) for path, _ in training])
features = extractor.embed_clips(clips).reshape(len(clips), -1)
labels = np.asarray([label for _, label in training])

def fit(features, labels):
    center = features.mean(axis=0)
    train = features - center
    scale = max(float(np.sqrt(np.mean(np.sum(train ** 2, axis=1)))), 1e-8)
    train /= scale
    weights = train.T @ np.linalg.solve(train @ train.T + 0.1 * np.eye(len(train)), labels)
    return center, scale, weights

validation = []
for index in range(len(labels)):
    mask = np.arange(len(labels)) != index
    mean, std, linear = fit(features[mask], labels[mask])
    validation.append(float(((features[index] - mean) / std) @ linear))
validation = np.array(validation)
negative_max = float(validation[labels < 0].max())
threshold = max(0.12, negative_max + 0.04)
accepted = int(np.sum(validation[labels > 0] >= threshold))
total = int(np.sum(labels > 0))
print(f"Saved-clip calibration: {accepted}/{total} wake clips accepted, "
      f"{int(np.sum(validation[labels < 0] >= threshold))} negative clips accepted, "
      f"threshold {threshold:+.2f}.")
if accepted < total:
    print("Some recordings overlap with negatives. Press Enter whenever the wake phrase misses.")
center, scale, weights = fit(features, labels)

def wake_score(samples):
    feature = extractor.embed_clips(wake_input(samples)[None, :]).reshape(-1)
    return float(((feature - center) / scale) @ weights)

def wait_for_office():
    print("Waiting for the office server to finish loading...")
    for _ in range(90):
        try:
            result = subprocess.run(
                SSH + [f"curl -fsS --max-time 2 {BRIDGE}/health"],
                capture_output=True, text=True, timeout=9,
            )
        except subprocess.TimeoutExpired:
            continue
        if result.returncode == 0:
            try:
                health = json.loads(result.stdout)
            except (ValueError, TypeError):
                health = {}
            if health.get("service") == "simuone-unified":
                if health.get("turn_version") != 2:
                    raise RuntimeError("Stop the older office bridge and run the matching conversation launcher.")
                return
        if "Permission denied" in result.stderr or "Host key verification failed" in result.stderr:
            raise RuntimeError(result.stderr.strip())
        time.sleep(2)
    raise RuntimeError("Office server did not become ready. Check the office terminal.")

def record(timeout, quiet_limit, frame_limit, keys=None, pre_roll=15):
    with subprocess.Popen(
        ["arecord", "-q", "-D", MIC, "-f", "S16_LE", "-r", str(RATE),
         "-c", "1", "-t", "raw"], stdout=subprocess.PIPE, bufsize=0,
    ) as mic:
        deadline = None if timeout is None else time.monotonic() + timeout
        pre = deque(maxlen=pre_roll)
        frames = []
        pending = bytearray()
        floor, consecutive, quiet = 50.0, 0, 0
        inputs = [mic.stdout]
        if keys and sys.stdin.isatty():
            inputs.append(sys.stdin)
        try:
            while not frames or len(frames) < frame_limit:
                if not frames and deadline is not None and time.monotonic() >= deadline:
                    return None, False
                ready = select.select(inputs, [], [], 0.1)[0]
                if sys.stdin in ready:
                    line = sys.stdin.readline()
                    if not line:
                        inputs.remove(sys.stdin)
                    elif keys == "wake":
                        return None, line.strip().casefold() == "long"
                    elif frames:
                        return np.frombuffer(b"".join(frames), dtype="<i2"), True
                if mic.stdout not in ready:
                    continue
                chunk = os.read(mic.stdout.fileno(), FRAME * 2 - len(pending))
                if not chunk:
                    raise RuntimeError(f"Microphone capture stopped. Check {MIC}.")
                pending.extend(chunk)
                if len(pending) < FRAME * 2:
                    continue
                frame = bytes(pending)
                pending.clear()
                samples = np.frombuffer(frame, dtype="<i2").astype(np.float32)
                level = float(np.sqrt(np.mean(samples ** 2)))
                loud = level >= max(75, floor * 2.5)
                if not frames:
                    pre.append(frame)
                    consecutive = consecutive + 1 if loud else 0
                    if not loud:
                        floor = 0.95 * floor + 0.05 * level
                    if consecutive >= 3:
                        frames.extend(pre)
                else:
                    frames.append(frame)
                    quiet = 0 if loud else quiet + 1
                    if quiet_limit is not None and quiet >= quiet_limit:
                        break
            return np.frombuffer(b"".join(frames), dtype="<i2"), len(frames) >= frame_limit
        finally:
            mic.terminate()
            try:
                mic.wait(timeout=2)
            except subprocess.TimeoutExpired:
                mic.kill()

def play(path):
    subprocess.run(["aplay", "-q", "-D", SPEAKER, str(path)], check=True)

def ask(question, reply, session, final=False):
    remote = (
        'curl -fsS --max-time 180 -H "Content-Type: audio/wav" '
        f'-H "X-SimuOne-Session: {session}" '
        f'-H "X-SimuOne-Turn-Mode: {"final" if final else "auto"}" --data-binary @- '
        f"{BRIDGE}/ask"
    )
    with question.open("rb") as source, reply.open("wb") as output:
        subprocess.run(
            SSH + [remote], stdin=source, stdout=output,
            check=True, timeout=190,
        )

    with reply.open("rb") as source:
        signature = source.read(12)
    if signature[:4] == b"RIFF" and signature[8:12] == b"WAVE":
        return "play"
    with reply.open("r", encoding="utf-8") as source:
        control = json.load(source)
    action = control.get("action") if isinstance(control, dict) else None
    if action not in ("continue", "no_speech"):
        raise ValueError("Unexpected reply from the office bridge.")
    return action

def converse(question, reply, session, long_question=False):
    missed = False
    while True:
        if long_question:
            print("Listening in long-question mode. Press Enter when you finish speaking.")
        else:
            print("Listening for your whole question. Press Enter to send it immediately.")
        samples, final = record(
            QUESTION_TIMEOUT, None if long_question else QUESTION_PAUSE_FRAMES,
            QUESTION_LIMIT_FRAMES, keys="send", pre_roll=25,
        )
        long_question = False
        if samples is None:
            return
        try:
            ended = time.monotonic()
            write_wav(question, samples)
            action = ask(question, reply, session, final)
            if action == "continue":
                print("Your question seems unfinished. Still listening.")
                remaining = QUESTION_LIMIT_FRAMES - (len(samples) + FRAME - 1) // FRAME
                if remaining > 25:
                    more, _ = record(
                        CONTINUATION_TIMEOUT, QUESTION_PAUSE_FRAMES, remaining,
                        keys="send", pre_roll=25,
                    )
                    if more is not None:
                        ended = time.monotonic()
                        write_wav(question, np.concatenate((samples, more)))
                action = ask(question, reply, session, final=True)
            if action == "no_speech":
                print("No usable words detected." if missed else "Still listening.")
                if missed:
                    return
                missed = True
                continue
            missed = False
            print(f"Question end to playback: {time.monotonic() - ended:.2f}s")
            play(reply)
        except (subprocess.SubprocessError, OSError, ValueError) as error:
            print(f"Reply failed. Check the office terminal. {error}")
            return

try:
    wait_for_office()
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        question, reply = folder / "question.wav", folder / "reply.wav"
        while True:
            print('Ready. Say "Hey SimuOne" or press Enter to talk. Type long for a long question.')
            samples, long_question = record(
                None, quiet_limit=16, frame_limit=125, keys="wake",
            )
            if samples is not None:
                score = wake_score(samples)
                if score < threshold:
                    print(f"IGNORE {score:+.2f}")
                    continue
                print(f"WAKE {score:+.2f}")
            else:
                print("Manual wake")
            play(BEEP)
            converse(question, reply, uuid.uuid4().hex, long_question)
except KeyboardInterrupt:
    print("\nStopped.")
