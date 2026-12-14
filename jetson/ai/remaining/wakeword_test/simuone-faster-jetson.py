import argparse
import base64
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

MIC = 'alsa_input.usb-Jieli_Technology_USB_Composite_Device_425031593634310D-00.mono-fallback'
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
WAKE_PROFILE = Path("wake-calibration-v2.npz")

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
def fit(features, labels):
    center = features.mean(axis=0)
    train = features - center
    scale = max(float(np.sqrt(np.mean(np.sum(train ** 2, axis=1)))), 1e-8)
    train /= scale
    weights = train.T @ np.linalg.solve(train @ train.T + 0.1 * np.eye(len(train)), labels)
    return center, scale, weights

def calibration_threshold(features, labels, indices):
    scores = []
    for index in indices:
        mask = np.arange(len(labels)) != index
        mean, gain, linear = fit(features[mask], labels[mask])
        scores.append(float(((features[index] - mean) / gain) @ linear))
    scores = np.asarray(scores)
    checked = labels[indices]
    cutoff = max(0.12, float(scores[checked < 0].max()) + 0.04)
    hits = int(np.sum(scores[checked > 0] >= cutoff))
    return cutoff, hits, int(np.sum(checked > 0))

def baseline():
    clips = np.stack([wake_input(read_wav(path)) for path, _ in training])
    feats = extractor.embed_clips(clips).reshape(len(clips), -1)
    labs = np.asarray([label for _, label in training])
    cutoff, hits, total = calibration_threshold(feats, labs, np.arange(len(labs)))
    print(f"Saved-clip calibration: {hits}/{total} wake clips, threshold {cutoff:+.2f}.")
    return feats, labs, (*fit(feats, labs), cutoff)

def load_wake_profile():
    if not WAKE_PROFILE.is_file():
        return None
    try:
        with np.load(WAKE_PROFILE, allow_pickle=False) as saved:
            mean, linear = saved["center"], saved["weights"]
            gain, cutoff = float(saved["scale"]), float(saved["threshold"])
        if (mean.ndim != 1 or linear.shape != mean.shape or not mean.size
                or not np.isfinite(mean).all() or not np.isfinite(linear).all()
                or not np.isfinite(gain) or gain <= 0 or not np.isfinite(cutoff)):
            raise ValueError("invalid wake calibration values")
        return mean, gain, linear, cutoff
    except (OSError, ValueError, KeyError) as error:
        print(f"Using the saved-clip fallback because the wake profile could not be read: {error}")
        return None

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
                if health.get("turn_version") != 2 or health.get("audio_stream") != 1:
                    raise RuntimeError("Stop the previous office launcher and run simuone-faster-office.sh.")
                return
        if "Permission denied" in result.stderr or "Host key verification failed" in result.stderr:
            raise RuntimeError(result.stderr.strip())
        time.sleep(2)
    raise RuntimeError("Office server did not become ready. Check the office terminal.")

def record(timeout, quiet_limit, frame_limit, keys=None, pre_roll=15, prompt=None):
    with tempfile.TemporaryFile() as stderr, subprocess.Popen(
        ["parec", "--raw", "--device=" + MIC, "--format=s16le",
         "--rate=" + str(RATE), "--channels=1", "--latency-msec=40"], stdout=subprocess.PIPE, stderr=stderr, bufsize=0,
    ) as mic:
        if prompt:
            print(prompt, flush=True)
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
                    stderr.seek(0)
                    detail = stderr.read().decode(errors="replace").strip()
                    raise RuntimeError(detail or f"Microphone capture stopped. Check {MIC}.")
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
            if mic.poll() is None:
                mic.terminate()
                try:
                    mic.wait(timeout=2)
                except subprocess.TimeoutExpired:
                    mic.kill()
                    mic.wait()

def collect_examples(phrases, title):
    print(f"\n{title}. Use your usual microphone distance and voice.")
    samples = []
    for i, (phrase, _) in enumerate(phrases, 1):
        while True:
            input(f"[{i}/{len(phrases)}] Press Enter, then say: {phrase}")
            audio, _ = record(7, quiet_limit=16, frame_limit=125,
                              prompt=f"Say now: {phrase}")
            if audio is not None:
                samples.append(wake_input(audio))
                break
            print("No speech detected. Try this phrase again.")
    return (extractor.embed_clips(np.stack(samples)).reshape(len(samples), -1),
            np.asarray([label for _, label in phrases]))

def calibrate_wake(feats, labs):
    wake = ("Hey SimuOne", 1)
    train_phrases = (
        wake, ("Hello SimuOne", -1),
        wake, ("Hey someone", -1),
        wake, ("Hey everyone", -1),
        wake, ("What time is it?", -1),
    )
    verify_phrases = (
        wake, ("Hello SimuOne", -1), wake, ("Here's SimuOne", -1),
    )
    current_feats, current_labels = collect_examples(train_phrases, "Adjusting to this microphone")
    first = len(labs)
    feats = np.concatenate((feats, current_feats))
    labs = np.concatenate((labs, current_labels))
    cutoff, _, _ = calibration_threshold(feats, labs, np.arange(first, len(labs)))
    mean, gain, linear = fit(feats, labs)

    verify_feats, verify_labels = collect_examples(verify_phrases, "Checking fresh phrases")
    scores = ((verify_feats - mean) / gain) @ linear
    hits = int(np.sum((verify_labels == 1) & (scores >= cutoff)))
    false_wakes = int(np.sum((verify_labels == -1) & (scores >= cutoff)))
    print(f"Fresh check: {hits}/2 wake phrases and {false_wakes}/2 other phrases "
          f"accepted at {cutoff:+.2f}.")
    if hits == 0 or false_wakes:
        print("Could not find a good wake setting for these clips. Press Enter to talk.")
        return None

    with tempfile.NamedTemporaryFile(dir=WAKE_PROFILE.parent, suffix=".npz",
                                     delete=False) as profile:
        temp_path = Path(profile.name)
        try:
            np.savez(profile, center=mean, scale=gain, weights=linear, threshold=cutoff)
            profile.close()
            temp_path.replace(WAKE_PROFILE)
        finally:
            temp_path.unlink(missing_ok=True)
    print(f"Wake calibration saved on the Jetson as {WAKE_PROFILE}.")
    return mean, gain, linear, cutoff

def play(path):
    subprocess.run(["aplay", "-q", "-D", SPEAKER, str(path)], check=True)

def ask(question, reply, session, ended, final=False):
    remote = (
        'curl -fsSN --max-time 180 -H "Content-Type: audio/wav" '
        '-H "X-SimuOne-Audio-Stream: 1" '
        f'-H "X-SimuOne-Session: {session}" '
        f'-H "X-SimuOne-Turn-Mode: {"final" if final else "auto"}" --data-binary @- '
        f"{BRIDGE}/ask"
    )
    first = True
    action = None
    with question.open("rb") as source, subprocess.Popen(
        SSH + [remote], stdin=source, stdout=subprocess.PIPE,
    ) as connection:
        try:
            while True:
                line = connection.stdout.readline(8_000_001)
                if not line:
                    break
                if len(line) > 8_000_000:
                    raise ValueError("Reply exceeded the audio packet limit.")
                packet = json.loads(line)
                if "audio" not in packet:
                    action = packet.get("action")
                    break
                audio = base64.b64decode(packet["audio"], validate=True)
                if audio[:4] != b"RIFF" or audio[8:12] != b"WAVE":
                    raise ValueError("The office bridge sent an invalid WAV.")
                reply.write_bytes(audio)
                if first:
                    print(f"Capture finished to first playback: {time.monotonic() - ended:.2f}s")
                    first = False
                play(reply)

            status = connection.wait(timeout=8)
            if status:
                raise subprocess.CalledProcessError(status, connection.args)
        finally:
            if connection.poll() is None:
                connection.terminate()
                try:
                    connection.wait(timeout=2)
                except subprocess.TimeoutExpired:
                    connection.kill()
                    connection.wait()

    if action == "error":
        raise ValueError("The office server could not finish the reply.")
    if action not in ("continue", "no_speech", "done"):
        raise ValueError("The audio stream ended before completion.")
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
            print("No question started within the listening window.")
            return
        try:
            ended = time.monotonic()
            write_wav(question, samples)
            print(f"Captured {len(samples) / RATE:.1f}s. Sending question to the office server...")
            action = ask(question, reply, session, ended, final)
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
                action = ask(question, reply, session, ended, final=True)
            if action == "no_speech":
                print("No usable words detected." if missed else "Still listening.")
                if missed:
                    return
                missed = True
                continue
            missed = False
        except (subprocess.SubprocessError, OSError, ValueError) as error:
            print(f"Reply failed. Check the office terminal. {error}")
            return

try:
    parser = argparse.ArgumentParser()
    parser.add_argument("--calibrate-wake", action="store_true",
                        help="Capture and check wake phrases on this microphone")
    args = parser.parse_args()
    profile = load_wake_profile()
    if args.calibrate_wake or profile is None:
        baseline_features, baseline_labels, fallback = baseline()
        if args.calibrate_wake:
            profile = calibrate_wake(baseline_features, baseline_labels) or profile
        if profile is None:
            profile = fallback
    center, scale, weights, threshold = profile
    print(f"Wake score threshold: {threshold:+.2f}.")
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
