"""What the sound demos share: reading a WAV, saving it as an M4A with its mark and checking that it has not
shifted.

mezcla.py and fantasma.py import it, and they declare the packages it needs. It requires ffmpeg.
"""

import subprocess
import tempfile
from pathlib import Path

import numpy as np
import pyloudnorm as pyln
import soundfile as sf

import procedencia

SR = 44100
DESFASE = 0.001                  # s that a track may shift when it is compressed
LIMPIO = ["-map_metadata", "-1", "-map_chapters", "-1", "-fflags", "+bitexact"]    # without -flags:a: it changes how AAC compresses


def leer(ruta: Path) -> np.ndarray:
    """One channel, at SR."""
    x, sr = sf.read(ruta)
    if sr != SR:
        raise ValueError(f"{ruta.name} va a {sr} Hz y no a {SR}")
    return x.mean(1) if x.ndim > 1 else x


def lufs(x: np.ndarray) -> float:
    return pyln.Meter(SR).integrated_loudness(x)


def db(x: np.ndarray) -> float:
    """The mean level (RMS), in decibels relative to the maximum."""
    return float(20 * np.log10(np.sqrt((x ** 2).mean()) + 1e-12))


def decodificar(ruta: Path) -> np.ndarray:
    r = subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-i", str(ruta), "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"],
                       capture_output=True, check=True)
    return np.frombuffer(r.stdout, np.float32).astype(float)


def desfase(a: np.ndarray, b: np.ndarray) -> float:
    """Seconds that `b` is behind `a`, by correlation."""
    n = len(a) + len(b)
    c = np.fft.irfft(np.conj(np.fft.rfft(a, n)) * np.fft.rfft(b, n), n)
    k = int(np.argmax(c))
    return (k if k < n / 2 else k - n) / SR


def a_m4a(origen: Path | np.ndarray, salida: Path, marca: str) -> None:
    """A WAV, as it is, or the samples of a track, in mono AAC at 96 kb/s. It fails if, when it is opened, it has
    shifted or has another length."""
    with tempfile.TemporaryDirectory() as tmp:
        wav = origen
        if not isinstance(origen, Path):
            wav = Path(tmp) / "x.wav"
            sf.write(wav, np.clip(origen, -1, 1), SR)
        subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-y", "-i", str(wav), "-ac", "1", "-c:a", "aac", "-b:a", "96k",
                        *LIMPIO, *procedencia.metadatos(marca), "-movflags", "+faststart", str(salida)], check=True)
        x, y = leer(wav), decodificar(salida)
    if abs(desfase(x, y)) > DESFASE or abs(len(y) - len(x)) > 0.03 * SR:
        raise ValueError(f"{salida.name}: al comprimirlo se mueve {1000 * desfase(x, y):.1f} ms y cambia de {len(x)} a {len(y)} muestras")
