"""Silero VAD (the one in faster-whisper) to JSON.
  python sonido-vad.py voz <voz.wav> <salida.json>        → [[start, end], …] in seconds
  python sonido-vad.py foley <carpeta_wav> <salida.json>  → {cut: [[start, end], …]} only for the cuts with voice
"""
import json
import sys
from pathlib import Path

import subprocess

import numpy as np
from faster_whisper.vad import VadOptions, get_speech_timestamps


def decode_audio(f, sampling_rate=16000):
    """ffmpeg instead of PyAV (av 19 does not work with faster-whisper 1.2.1)."""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", f, "-ac", "1", "-ar", str(sampling_rate), "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32)


def tramos(f):
    a = decode_audio(str(f), sampling_rate=16000)
    ts = get_speech_timestamps(a, VadOptions(threshold=0.5, min_speech_duration_ms=150, min_silence_duration_ms=100))
    return [[round(t["start"] / 16000, 3), round(t["end"] / 16000, 3)] for t in ts]


modo, entrada, salida = sys.argv[1:4]
if modo == "voz":
    r = tramos(entrada)
else:
    r = {f.stem: t for f in sorted(Path(entrada).glob("*.wav")) if (t := tramos(f))}
Path(salida).write_text(json.dumps(r))
print(modo, len(r))
