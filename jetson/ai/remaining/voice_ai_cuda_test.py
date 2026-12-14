#!/usr/bin/env python3

import subprocess
from pathlib import Path

import voice_ai_test
from voice_ai_live import ask_live_nemotron

WHISPER = Path.home() / "simuone_ai_ws/whisper.cpp"

def transcribe_cuda(folder):
    raw = folder / "speech.wav"
    converted = folder / "speech_16k.wav"
    output = folder / "transcript"

    print("\nSpeak Marathi or Marathi-English for 12 seconds.")

    subprocess.run([
        "arecord", "-D", "plughw:3,0",
        "-f", "S16_LE", "-r", "48000",
        "-c", "1", "-d", "12", str(raw)
    ], check=True)

    subprocess.run([
        "ffmpeg", "-nostdin", "-y", "-loglevel", "error",
        "-i", str(raw), "-ar", "16000", "-ac", "1",
        "-c:a", "pcm_s16le", str(converted)
    ], check=True)

    print("\nRecognizing speech with CUDA Whisper...")

    subprocess.run([
        "nice", "-n", "15",
        str(WHISPER / "build-cuda/bin/whisper-cli"),
        "-m", str(WHISPER / "models/ggml-large-v3-turbo-q5_0.bin"),
        "-f", str(converted),
        "-l", "mr",
        "-t", "2",
        "-bs", "5",
        "-bo", "5",
        "--prompt",
        "सिमू वन, Simu One, पुणे, महाराष्ट्र, तापमान, temperature, tomorrow.",
        "-nt", "-otxt", "-of", str(output)
    ], check=True)

    text = (folder / "transcript.txt").read_text(
        encoding="utf-8"
    ).strip()

    if not text:
        raise RuntimeError("No speech recognized.")

    print("\nYOU SAID:", text)
    return text


voice_ai_test.record_and_transcribe = transcribe_cuda
voice_ai_test.ask_nemotron = ask_live_nemotron

def text_only_output(answer):
    print("\nMultilingual speaker test will be added later.")

voice_ai_test.speak = text_only_output

if __name__ == "__main__":
    voice_ai_test.main()
