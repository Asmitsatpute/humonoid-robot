import audioop
import collections
import os
import select
import subprocess
import time
import webrtcvad

def stop(process):
    if process is None:
        return
    if process.poll() is None:
        process.terminate()
    try:
        process.wait(timeout=2)
    except subprocess.TimeoutExpired:
        process.kill()
        process.wait()

def play(path, cancelled):
    if cancelled.is_set():
        return

    mic = subprocess.Popen([
        "parec", "--raw", "--format=s16le",
        "--rate=48000", "--channels=1",
        "--device=simuone_aec_mic"
    ], stdout=subprocess.PIPE, bufsize=0)

    player = None
    pending = b""
    votes = collections.deque(maxlen=15)
    vad = webrtcvad.Vad(3)

    try:
        player = subprocess.Popen([
            "paplay", "--device=simuone_aec_speaker", str(path)
        ])
        deadline = time.monotonic() + 90
        while player.poll() is None:
            if time.monotonic() > deadline:
                raise RuntimeError("Playback timed out.")
            if cancelled.is_set():
                break

            ready, _, _ = select.select([mic.stdout], [], [], 0.05)
            if not ready:
                if mic.poll() is not None:
                    raise RuntimeError("Interruption microphone stopped.")
                continue

            data = os.read(mic.stdout.fileno(), 8192)
            if not data:
                raise RuntimeError("Interruption microphone stream ended.")
            pending += data

            while len(pending) >= 1920:
                frame, pending = pending[:1920], pending[1920:]
                votes.append(
                    vad.is_speech(frame, 48000)
                    and audioop.rms(frame, 2) >= 300
                )
                if len(votes) == 15 and sum(votes) >= 12:
                    cancelled.set()
                    stop(player)
                    print(
                        "\nInterrupted. Wait for LISTENING, then repeat "
                        "your new question.",
                        flush=True
                    )
                    break

        if not cancelled.is_set() and player.returncode:
            raise RuntimeError("PulseAudio playback failed.")
    finally:
        stop(player)
        stop(mic)
        mic.stdout.close()
