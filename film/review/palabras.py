"""Word-by-word Whisper: each word with its start and end, to review takes and edits (missing, repeated or
out-of-order phrases, stumbles) and to fine-tune cuts by hand.

Usage: uv run --with faster-whisper --with numpy python palabras.py tomas/X.mp4 [more…]
"""

import subprocess
import sys

import numpy as np
from faster_whisper import WhisperModel


def palabras(ruta: str, modelo: WhisperModel) -> list:
    crudo = subprocess.run(["ffmpeg", "-v", "error", "-i", ruta, "-vn", "-ac", "1", "-ar", "16000", "-f", "f32le", "-"],
                           capture_output=True, check=True).stdout
    segmentos, _ = modelo.transcribe(np.frombuffer(crudo, dtype=np.float32), language="es", word_timestamps=True,
                                     vad_filter=True)
    return [(w.word.strip(), float(w.start), float(w.end)) for s in segmentos for w in s.words]


if __name__ == "__main__":
    modelo = WhisperModel("large-v3", device="cpu", compute_type="int8")
    for ruta in sys.argv[1:]:
        print("==", ruta)
        print(" ".join(f"{w}[{a:.2f}-{b:.2f}]" for w, a, b in palabras(ruta, modelo)))
