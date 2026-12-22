"""Listens to video takes with Whisper: what is said and at which second each phrase starts.

Usage: python oir.py tomas/05-a.mp4 [more…]
"""

import subprocess
import sys

import numpy as np
from faster_whisper import WhisperModel


def oir(modelo, ruta: str) -> tuple:
    crudo = subprocess.run(["ffmpeg", "-v", "error", "-i", ruta, "-vn", "-ac", "1", "-ar", "16000", "-f", "f32le", "-"],
                           capture_output=True, check=True).stdout
    segmentos, _ = modelo.transcribe(np.frombuffer(crudo, dtype=np.float32), language="es", word_timestamps=True,
                                      vad_filter=True)   # without it, the seconds of silence make it hear «¿Por qué…?»
    palabras = [w for s in segmentos for w in s.words]
    return "".join(w.word for w in palabras).strip(), (palabras[0].start if palabras else None)


if __name__ == "__main__":
    modelo = WhisperModel("large-v3", device="cpu", compute_type="int8")
    for ruta in sys.argv[1:]:
        texto, inicio = oir(modelo, ruta)
        print(f"{ruta}: «{texto}»" + (f" (empieza en {inicio:.2f} s)" if inicio is not None else ""))
