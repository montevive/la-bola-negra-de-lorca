"""Runs on the GPU machine: per-word timings with Whisper large-v3 on the GPU (or on the CPU if CUDA fails).

Usage: python whisper_center.py voces/a.mp3 voces/b.mp3 …   → last line: JSON {name: [[word, start, end], …]}
"""

import json
import os
import sys

if "LORCA_LD" not in os.environ:          # the CUDA libraries installed with pip must be on LD_LIBRARY_PATH
    try:                                  # from process startup: it is computed and the process is relaunched
        import nvidia.cublas.lib
        import nvidia.cudnn.lib
        rutas = [list(m.__path__)[0] for m in (nvidia.cublas.lib, nvidia.cudnn.lib)]
        os.environ["LD_LIBRARY_PATH"] = ":".join(rutas + [os.environ.get("LD_LIBRARY_PATH", "")])
    except ImportError:
        pass
    os.environ["LORCA_LD"] = "1"
    os.execv(sys.executable, [sys.executable] + sys.argv)

from faster_whisper import WhisperModel  # noqa: E402


def audio(ruta: str):
    """Decoded with ffmpeg to 16 kHz mono (the PyAV that comes with faster-whisper fails with newer versions of av)."""
    import subprocess
    import numpy as np
    crudo = subprocess.run(["ffmpeg", "-v", "error", "-i", ruta, "-ac", "1", "-ar", "16000", "-f", "f32le", "-"],
                           capture_output=True, check=True).stdout
    return np.frombuffer(crudo, dtype=np.float32)


def transcribir(modelo, ruta: str) -> list:
    segmentos, _ = modelo.transcribe(audio(ruta), language="es", word_timestamps=True)
    return [[w.word.strip(), round(w.start, 3), round(w.end, 3)] for s in segmentos for w in s.words]


modelo, salida = WhisperModel("large-v3", device="cuda", compute_type="float16"), {}
for ruta in sys.argv[1:]:
    try:
        salida[os.path.basename(ruta)] = transcribir(modelo, ruta)
    except RuntimeError as e:                 # broken CUDA install: carries on with the CPU (24 cores)
        print(f"CUDA falla ({e}); sigo en la CPU", file=sys.stderr)
        modelo = WhisperModel("large-v3", device="cpu", compute_type="int8")
        salida[os.path.basename(ruta)] = transcribir(modelo, ruta)
print(json.dumps(salida, ensure_ascii=False))
