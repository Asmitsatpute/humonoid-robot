#!/usr/bin/env python3
"""Simu One v12: hands-free v11 with a separate local male Piper Ryan voice.

Run beside voice_ai_rag_v10.py and voice_ai_rag_v11.py in the AI workspace.
Does not edit those files, the ROS workspace, or simuone.service.

Usage:
  python3 voice_ai_rag_v12.py --male-test
  python3 voice_ai_rag_v12.py --handsfree --speak
  python3 voice_ai_rag_v12.py --mic-test

All v11 microphone / search / conversation options are passed through.
"""
from pathlib import Path
import subprocess
import sys
import tempfile

import voice_ai_rag_v11 as handsfree


RYAN_MODEL = Path.home() / 'simuone_ai_ws/voices/en_US-ryan-medium.onnx'
PIPER_BIN = Path.home() / '.local/bin/piper'


def piper_ryan_speak(answer, device='plughw:0,0'):
    """Speak with Ryan locally, without touching existing ROS speech service."""
    config = RYAN_MODEL.with_suffix(RYAN_MODEL.suffix + '.json')
    for required in (RYAN_MODEL, config, PIPER_BIN):
        if not required.is_file():
            raise RuntimeError(
                f'Missing Piper Ryan file: {required}\n'
                'Download both Ryan model and JSON before testing v12.'
            )
    if not device or device.startswith('-'):
        raise RuntimeError('Invalid ALSA playback device')

    # Reuse the proven v10 citation removal, English transliteration and
    # speech-length limiter, preserving the original displayed answer.
    try:
        spoken = handsfree.core.make_amy_spoken_text(answer)
    except Exception as exc:
        print(f'Piper Ryan speech skipped safely: {exc}')
        return

    print('\nSPEAKING WITH PIPER RYAN (citations omitted):', spoken)
    with tempfile.TemporaryDirectory(prefix='simuone_ryan_tts_') as temp:
        wav = Path(temp) / 'answer.wav'
        subprocess.run(
            [str(PIPER_BIN), '--model', str(RYAN_MODEL),
             '--length_scale', '1.18',
             '--sentence_silence', '0.35',
             '--output_file', str(wav)],
            input=spoken + '\n', text=True, check=True, timeout=120,
        )
        if not wav.is_file() or wav.stat().st_size < 100:
            raise RuntimeError('Piper Ryan did not generate a usable WAV file')
        print('Playing Ryan through', device)
        subprocess.run(
            ['aplay', '-q', '-D', device, str(wav)],
            check=True, timeout=120,
        )
    print('Ryan playback finished. Existing robot greeting voice unchanged.')


# Only replace the voice function inside THIS process. v10 and v11 files
# on disk are never changed. The v11 loop and v10 answer routing continue
# to call this function for every reply, including goodbye/error messages.
handsfree.core.piper_amy_speak = piper_ryan_speak


if __name__ == '__main__':
    if sys.argv[1:] == ['--male-test']:
        piper_ryan_speak(
            'Hello. I am Simu One. You are now hearing my new male voice.'
        )
    else:
        handsfree.main()
