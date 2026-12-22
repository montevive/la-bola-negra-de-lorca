"""Soundtrack of a scene with the approved recipe (the director, 2026-10-16): isolated voice (MelBand-RoFormer)
+ MMAudio effects per cut, ducked 20 dB under voice + a continuous ambience, ducked 6 dB under voice.

Usage: python mezclar_sonido.py voz.wav cortes.txt carpeta_efectos ambiente.wav salida.wav
  cortes.txt: «nombre.mp4 duration» per line, in edit order; each cut's effect is carpeta/<nombre>.wav
  The ambience is looped with 5 s crossfades if it is shorter than the scene.
Output is stereo at −16 LUFS with true peak ≤ −1.5 dBTP (two-pass loudnorm, linear when possible; 2026-10-16:
the sample limiter left inter-sample peaks above 0 dBFS).
"""
import json
import subprocess
import sys

import numpy as np
import pyloudnorm as pyln
import soundfile as sf
from scipy.ndimage import maximum_filter1d, uniform_filter1d

SR = 44100
voz_f, cortes_f, efectos_d, amb_f, salida = sys.argv[1:6]


def mono(x):
    return x.mean(1) if x.ndim > 1 else x


voz, sr = sf.read(voz_f)
assert sr == SR
voz = mono(voz)
N = len(voz)
fol = []
for linea in open(cortes_f):
    n, d = linea.split()
    x, _ = sf.read(f"{efectos_d}/{n[:-4]}.wav")
    x = mono(x)
    nd = int(round(float(d) * SR))
    x = np.pad(x[:nd], (0, max(0, nd - len(x))))
    f = int(0.02 * SR)
    x[:f] *= np.linspace(0, 1, f)
    x[-f:] *= np.linspace(1, 0, f)
    fol.append(x)
fol = np.concatenate(fol)
fol = np.pad(fol, (0, max(0, N - len(fol))))[:N]

amb, _ = sf.read(amb_f)
amb = mono(amb)
xf = int(5 * SR)
while len(amb) < N:
    nxt, _ = sf.read(amb_f)
    nxt = mono(nxt)
    w = np.linspace(0, 1, xf)
    amb = np.concatenate([amb[:-xf], amb[-xf:] * (1 - w) + nxt[:xf] * w, nxt[xf:]])
amb = amb[:N]

m = pyln.Meter(SR)


def nivel(x, lufs):
    return pyln.normalize.loudness(x, m.integrated_loudness(x), lufs)


env = np.sqrt(uniform_filter1d(voz ** 2, int(0.02 * SR)))
habla = maximum_filter1d((20 * np.log10(env + 1e-9) > -45).astype(float), int(0.6 * SR))
mezcla = (voz + nivel(fol, -30) * (1 - 0.9 * uniform_filter1d(habla, int(0.15 * SR)))
          + nivel(amb, -40) * (1 - 0.5 * uniform_filter1d(habla, int(0.25 * SR))))
mezcla = nivel(mezcla, -19)  # mono −19 = stereo −16
crudo = salida + ".crudo.wav"
sf.write(crudo, np.stack([mezcla, mezcla], 1).astype(np.float32), SR, subtype="FLOAT")
medida = subprocess.run(["ffmpeg", "-hide_banner", "-i", crudo, "-af", "loudnorm=I=-16:TP=-1.5:LRA=20:print_format=json",
                         "-f", "null", "-"], capture_output=True, text=True).stderr
j = json.loads(medida[medida.rindex("{"):medida.rindex("}") + 1])
af = (f"loudnorm=I=-16:TP=-1.5:LRA=20:measured_I={j['input_i']}:measured_TP={j['input_tp']}:measured_LRA={j['input_lra']}"
      f":measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true,aresample={SR}")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", crudo, "-af", af, "-c:a", "pcm_s24le", salida], check=True)
print(salida, f"{N / SR:.1f} s; voz en el {100 * habla.mean():.0f} %")
