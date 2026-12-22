"""Throwaway (I-2 v2), the same cleanup as the script for I-1 v2 (not published), without the piano case:
- Voice: removed entirely in shots with no line; in the others, segments < 0.30 s touching (≤ 0.10 s) the start
  or the end of the shot (tails of the other character's line that leak into the cut).
- Foley: stretches where Silero VAD hears voice (MMAudio murmur) go down 24 dB.
Segments come from cortes.txt (order and duration of the edit) and lines from planos.json.
Usage: python sonido-limpiar.py <dir I2V2> <planos.json>"""
import json
import os
import sys

import numpy as np
import soundfile as sf

d, planos_f = sys.argv[1:3]
SR = 44100
ps = json.load(open(planos_f))
cortes = [(l.split()[0][:-4], float(l.split()[1])) for l in open(f"{d}/cortes.txt") if l.strip()]
assert len(cortes) == len(ps)
tr, t = [], 0.0
for (n, dur), p in zip(cortes, ps):
    tr.append((n, p, t, t + dur)); t += dur
vad = json.load(open(f"{d}/vad-voz.json"))
vf = [f for f in os.listdir(f"{d}/sep") if "(vocals)" in f][0]
voz, sr = sf.read(f"{d}/sep/{vf}"); assert sr == SR
g = np.ones(len(voz))


def apagar(g, a, b, nivel=0.0, rampa=0.015):
    i0, i1, r = int(a * SR), int(b * SR), int(rampa * SR)
    i0, i1 = max(i0 - r, 0), min(i1 + r, len(g))
    w = np.ones(i1 - i0) * nivel
    if r and len(w) > 2 * r:
        w[:r] = np.linspace(1, nivel, r); w[-r:] = np.linspace(nivel, 1, r)
    g[i0:i1] = np.minimum(g[i0:i1], w)


quitados = []
for n, p, a0, b0 in tr:
    segs = [(max(s, a0), min(e, b0)) for s, e in vad if e > a0 and s < b0]
    for s, e in segs:
        if not p.get("replicas") or (e - s < 0.30 and (s - a0 <= 0.10 or b0 - e <= 0.10)):
            apagar(g, s, e); quitados.append((n, round(s - a0, 2), round(e - a0, 2)))
voz = voz * (g[:, None] if voz.ndim > 1 else g)
sf.write(f"{d}/voz-limpia.wav", voz, SR)
print("voz: quitados", quitados)
vfo = json.load(open(f"{d}/vad-foley.json"))
os.makedirs(f"{d}/gen/mmaudio-limpio", exist_ok=True)
for n, _ in cortes:
    x, _ = sf.read(f"{d}/gen/mmaudio/{n}.wav"); x = x.mean(1) if x.ndim > 1 else x
    gg = np.ones(len(x))
    for s, e in vfo.get(n, []):
        apagar(gg, max(s - 0.1, 0), e + 0.1, nivel=0.063, rampa=0.03)
    sf.write(f"{d}/gen/mmaudio-limpio/{n}.wav", x * gg, SR)
print("foley: atenuado en", sorted(vfo))
