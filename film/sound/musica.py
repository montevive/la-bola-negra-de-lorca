"""Trailer music with MusicGen (facebook/musicgen-medium): three pieces, extended by continuation.

Runs on the GPU machine with the ~/lorca-audio environment:
  ~/lorca-audio/.venv/bin/python musica.py <output folder>
Leaves A.wav, B.wav and C.wav (32 kHz, mono).
"""

import sys
from pathlib import Path

import numpy as np
import soundfile
import torch
from transformers import AutoProcessor, MusicgenForConditionalGeneration

MODELO = "facebook/musicgen-medium"
TOKENS_POR_SEGUNDO = 50
# (name, seconds, description). The play calls for the piano out of tune since winter and a waltz that never ends.
PIEZAS = [
    ("A", 52, "solo upright piano, slow melancholic waltz in A minor, 3/4 time, slightly out of tune, 1930s Spanish bourgeois "
              "salon, intimate and sparse, soft touch, hesitant pauses, Andalusian phrygian cadence, no other instruments"),
    ("B", 28, "very quiet low cello drone, tense and restrained, a few isolated low piano notes, silence between them, "
              "slow, minimal, cinematic, no percussion"),
    ("C", 55, "sparse solo piano in a high register, very slow, cold and fragile like falling snow at night, long silences "
              "between notes, minimal, melancholic, A minor, no other instruments"),
]


def generar(modelo, proc, descripcion: str, segundos: float, previo: np.ndarray | None, sr: int) -> np.ndarray:
    if previo is None:
        entradas = proc(text=[descripcion], padding=True, return_tensors="pt")
    else:
        entradas = proc(text=[descripcion], audio=previo, sampling_rate=sr, padding=True, return_tensors="pt")
    entradas = {k: v.to("cuda") for k, v in entradas.items()}
    with torch.no_grad():
        audio = modelo.generate(**entradas, do_sample=True, guidance_scale=3.0,
                                max_new_tokens=int(segundos * TOKENS_POR_SEGUNDO))
    return audio[0, 0].float().cpu().numpy()


def main() -> None:
    salida = Path(sys.argv[1]); salida.mkdir(parents=True, exist_ok=True)
    proc = AutoProcessor.from_pretrained(MODELO)
    modelo = MusicgenForConditionalGeneration.from_pretrained(MODELO, torch_dtype=torch.float32).to("cuda").eval()
    sr = modelo.config.audio_encoder.sampling_rate
    torch.manual_seed(7)
    for nombre, segundos, descripcion in PIEZAS:
        if (salida / f"{nombre}.wav").exists():
            continue
        pieza = generar(modelo, proc, descripcion, min(segundos, 30), None, sr)
        # Extending: each new segment continues from the last 10 s of the previous one
        while len(pieza) / sr < segundos:
            cola = pieza[-10 * sr:]
            nuevo = generar(modelo, proc, descripcion, min(30, segundos - len(pieza) / sr + 10), cola, sr)
            pieza = np.concatenate([pieza, nuevo[len(cola):]])
        soundfile.write(salida / f"{nombre}.wav", pieza[: int(segundos * sr)], sr)
        print(f"{nombre} {len(pieza) / sr:.1f} s", flush=True)
    print("OK", flush=True)


if __name__ == "__main__":
    main()
