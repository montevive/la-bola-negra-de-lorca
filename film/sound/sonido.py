"""Soundtrack of I-1 v3 (2026-12-07) with the approved recipe (2026-10-16) and the v2 cleanup (sonido-limpiar.py).
Usage (from the I-1 v3 data folder): uv run --with numpy --with soundfile --with pyloudnorm python sonido.py <work folder>
The folder holds: sep/nativo_(vocals)_*.wav and sep/nativo_(other)_*.wav (MelBand of the edit), mmaudio/P##.wav,
vad-voz.json and vad-foley.json (sonido-vad.py), whisper.txt and whisper-efectos.txt (palabras.py),
gabinete-tarde.wav (v2 ambience).
Writes voz-limpia.wav, mmaudio-limpio/ and ambiente.wav, ready for mezclar_sonido.py.
- Voice: removed in shots with no line, as are remnants < 0.30 s touching the shot edges (tails of the other
  character).
- Effects: −24 dB where Silero or Whisper hear voice (MMAudio murmur).
- P02, P37 and P46: their designed sound, which is in the take itself (the separation's no-vocals track), at +2,
  +5 and +6 LU above the median of the effects, as in v2.
- P43: the piano-free v2 foley plus the piano from the take itself (no-vocals track)
  while she plays (3.0-7.6 s).
"""
import json
import os
import re
import shutil
import sys
from pathlib import Path

import numpy as np
import pyloudnorm as pyln
import soundfile as sf

AQUI = Path(__file__).resolve().parent
# montar.py: in final/ or, in the published copy, in editing/
sys.path.insert(0, str(AQUI.parent if (AQUI.parent / 'montar.py').is_file() else AQUI.parent / 'editing'))
from montar import cargar, linea_de_tiempo  # noqa: E402

SR = 44100
d = sys.argv[1]
planos = {f"P{p['n']:02d}": p for p in linea_de_tiempo(cargar(Path('planos.json'))) if not p.get('fuera')}
cortes = [(l.split()[0][:-4], float(l.split()[1])) for l in open('sonido-cortes.txt') if l.strip()]
tr, t = [], 0.0
for n, dur in cortes:
    tr.append((n, bool(planos[n].get('replicas')), t, t + dur)); t += dur
N = int(round(t * SR))


def apagar(g, a, b, nivel=0.0, rampa=0.015):
    i0, i1, r = int(a * SR), int(b * SR), int(rampa * SR)
    i0, i1 = max(i0 - r, 0), min(i1 + r, len(g))
    w = np.ones(i1 - i0) * nivel
    if r and len(w) > 2 * r:
        w[:r] = np.linspace(1, nivel, r); w[-r:] = np.linspace(nivel, 1, r)
    g[i0:i1] = np.minimum(g[i0:i1], w)


def pista(nombre):
    f = [x for x in os.listdir(f'{d}/sep') if f'({nombre})' in x][0]
    x, sr = sf.read(f'{d}/sep/{f}'); assert sr == SR
    return x[:N] if len(x) >= N else np.pad(x, ((0, N - len(x)), (0, 0)))


pal = [(float(a), float(b), w) for w, a, b in re.findall(r'(\S+?)\[([\d.]+)-([\d.]+)\]', open(f'{d}/whisper.txt').read())]
for n, con, a0, b0 in tr:
    dentro = [w for a, b, w in pal if a0 + 0.05 < (a + b) / 2 < b0 - 0.05]
    if not con and dentro:
        print(f'AVISO {n}: sin réplica pero Whisper oye {dentro}')

voz = pista('vocals')
vad = json.load(open(f'{d}/vad-voz.json'))
g = np.ones(N); quitados = []
for n, con, a0, b0 in tr:
    for s, e in [(max(s, a0), min(e, b0)) for s, e in vad if e > a0 and s < b0]:
        # a remnant touching the edge is removed unless it is the start or the end of a word of the shot itself
        # (P31: Silero's segment starts in the tail of P30 and eats the «Nin-» of «Ninguno»)
        propia = any(a < e and b > s and a0 < (a + b) / 2 < b0 for a, b, _w in pal)
        if not con or (e - s < 0.30 and (s - a0 <= 0.10 or b0 - e <= 0.10) and not propia):
            apagar(g, s, e); quitados.append((n, round(s - a0, 2), round(e - a0, 2)))
# stretches muted by hand (seconds within the shot): P39, a knock at the start of take T5-t3c that Whisper
# hears as «¿sí?» before Carlos's «Sí» (0.55 s)
SILENCIAR = {'P39': [(0.0, 0.3)]}
for n, con, a0, b0 in tr:
    for s, e in SILENCIAR.get(n, []):
        apagar(g, a0 + s, a0 + e); quitados.append((n, s, e))
sf.write(f'{d}/voz-limpia.wav', voz * g[:, None], SR)
print('voz: quitados', quitados)

otro = pista('other').mean(1)
vfo = json.load(open(f'{d}/vad-foley.json'))
if os.path.exists(f'{d}/whisper-efectos.txt'):
    n = None
    for l in open(f'{d}/whisper-efectos.txt'):
        if l.startswith('=='): n = os.path.basename(l.split()[-1])[:-4]; continue
        for _w, a, b in re.findall(r'(\S+?)\[([\d.]+)-([\d.]+)\]', l):
            vfo.setdefault(n, []).append([float(a), float(b)])
os.makedirs(f'{d}/mmaudio-limpio', exist_ok=True)
m = pyln.Meter(SR)
lufs = []
for n, con, a0, b0 in tr:
    if n in ('P02', 'P37', 'P46'):
        continue
    x, _ = sf.read(f'{d}/mmaudio/{n}.wav'); x = x.mean(1) if x.ndim > 1 else x
    gg = np.ones(len(x))
    for s, e in vfo.get(n, []):
        apagar(gg, max(s - 0.1, 0), e + 0.1, nivel=0.063, rampa=0.03)
    x = x * gg
    if n == 'P43':
        o = otro[int((a0 + 3.0) * SR):int((a0 + 7.6) * SR)]
        env = np.ones(len(o)); r = int(0.3 * SR); env[:r] = np.linspace(0, 1, r); env[-r:] = np.linspace(1, 0, r)
        p0 = int(3.0 * SR); k = min(len(o), len(x) - p0)
        x = x.copy(); x[p0:p0 + k] += o[:k] * env[:k]
    sf.write(f'{d}/mmaudio-limpio/{n}.wav', x, SR)
    if len(x) > 0.5 * SR:
        lufs.append(m.integrated_loudness(x))
med = float(np.median([v for v in lufs if np.isfinite(v)]))
for n, extra in (('P02', 2), ('P37', 5), ('P46', 6)):
    a0, b0 = next((a0, b0) for nn, _c, a0, b0 in tr if nn == n)
    x = otro[int(a0 * SR):int(b0 * SR)]
    sf.write(f'{d}/mmaudio-limpio/{n}.wav', pyln.normalize.loudness(x, m.integrated_loudness(x), med + extra), SR)
print(f'foley: atenuado en {sorted(vfo)}; mediana {med:.1f} LUFS; diseñados P02 +2, P37 +5, P46 +6')
shutil.copy(f'{d}/gabinete-tarde.wav', f'{d}/ambiente.wav')
