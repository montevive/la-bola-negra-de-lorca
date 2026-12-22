"""MMAudio cuts and prompts for I-1 v3 (2026-12-07), reusing the v2 effects where the shot does not change.
Usage (from the I-1 v3 data folder): python sonido-preparar.py <work folder> <v2 mmaudio folder (I1V2/out/mmaudio)>
Writes sonido-cortes.txt and sonido-prompts.json; in the work folder, in/cortes/ (480p, cut from the edit
I-1-v3.mp4 to the exact frame) and in/prompts.json with the new cuts, and mmaudio/ with the v2 .wav files that
still apply.
A shot is reused if its take and trim are those of v2. P02, P37 and P46 have their designed sound (it is in the
take); P43, the piano-free v2 foley (the take's piano is added in sonido.py).
New prompts for the third-pass staging: T3a/T3b with no object handling, and the whole of T6.
"""
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
# montar.py: in final/ or, in the published copy, in editing/
sys.path.insert(0, str(AQUI.parent if (AQUI.parent / 'montar.py').is_file() else AQUI.parent / 'editing'))
from montar import cargar, linea_de_tiempo  # noqa: E402

d, mm2 = sys.argv[1:3]
FPS = 24
v2 = {p['n']: p for p in json.load(open('../I-1-v2/planos.json'))}
v3 = linea_de_tiempo(cargar(Path('planos.json')))
p2 = json.load(open('../I-1-v2/sonido-prompts.json'))
p1 = json.load(open('../I-1/sonido-prompts.json'))
c1 = p1.get('cuts', p1)
DISENADOS = {2, 37, 46}
NUEVOS = {
    21: "a woman's light footsteps on a wooden floor, a wicker basket creaking on her arm, a straw hat rustling",
    22: "quiet room, faint fabric rustle",
    23: "faint upholstery creak, quiet room",
    24: "a woman's soft footsteps on a wooden floor, one step back",
    56: ("a woman's footsteps on a wooden floor, a straw hat picked up and set down on a wooden table, "
         "a wall clock ticking, quiet room"),
    57: "quiet room, a wall clock ticking",
    58: ("a faint electric bell rings once far away in the house, then distant footsteps in a corridor, "
         "a door opens and closes far away, footsteps approaching and stopping behind a closed door"),
    63: "a woman's footsteps on a wooden floor, leafy branches pulled out of a ceramic vase, leaves rustling",
    # director's review 2026-12-08: the v2 effect had a piano chord with the piano closed
    54: "quiet room, a woman sitting still on a wooden stool, faint fabric rustle, a soft wooden creak",
    50: "quiet room, a woman sitting still on a wooden stool, faint fabric rustle, a soft wooden creak",
    39: "faint upholstery creak, quiet room",
    40: ("a man sits down on a velvet chaise longue, a book picked up and opened, pages rustling, "
         "a woman's soft footsteps on a wooden floor, leaves of a flower bouquet rustling"),
    41: "quiet room, faint fabric rustle",
    61: ("an old man's footsteps walking away down a corridor, a book set down on a velvet sofa, a man stands up, "
         "a man's footsteps on a wooden floor walking out through an open door"),
    62: "a man's footsteps on a wooden floor walking out through an open door into a corridor",
}
for k in ('negative_default',):
    neg = p2[k] + ', piano, piano notes, chord, musical instrument'
# the new cuts come from I-1-v3.mp4: it must be the edit of this planos.json (run montar.py first)
_total = sum(round(p['dur'] * FPS) for p in v3 if not p.get('fuera')) / FPS
_mont = float(subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=duration',
                              '-of', 'csv=p=0', 'I-1-v3.mp4'], capture_output=True, text=True).stdout)
assert abs(_total - _mont) < 0.1, f'I-1-v3.mp4 ({_mont:.2f} s) no es el montaje de planos.json ({_total:.2f} s): montar.py antes'
os.makedirs(f'{d}/in/cortes', exist_ok=True)
os.makedirs(f'{d}/mmaudio', exist_ok=True)
cuts, lineas, nuevos = {}, [], []
for p in v3:
    if p.get('fuera'):
        continue
    n = f"P{p['n']:02d}"
    fr = round(p['dur'] * FPS)
    dur = fr / FPS
    viejo = v2[p['n']]
    igual = (viejo['elegida'].split('/')[-1] == p['elegida'].split('/')[-1] and viejo.get('recorte') == p.get('recorte'))
    if p['n'] in NUEVOS:
        prompt = NUEVOS[p['n']]
    elif n in p2['cuts']:
        prompt = p2['cuts'][n]['prompt']
    elif n in p2['reutilizados_de_I1']:
        prompt = c1[p2['reutilizados_de_I1'][n]]['prompt']
    else:
        prompt = None
    cuts[n] = {'prompt': prompt, 'frames': fr, 'duration': round(dur, 6), 'reutilizado': igual or p['n'] in DISENADOS}
    lineas.append(f'{n}.mp4 {dur:.6f}')
    if p['n'] in DISENADOS:
        continue
    if igual and p['n'] not in NUEVOS and os.path.exists(f'{mm2}/{n}.wav'):
        shutil.copy(f'{mm2}/{n}.wav', f'{d}/mmaudio/{n}.wav')
        continue
    assert prompt, f'sin prompt para {n}'
    cuts[n]['reutilizado'] = False
    nuevos.append(n)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', str(p['nuevo_inicio']), '-i', 'I-1-v3.mp4', '-frames:v', str(fr),
                    '-vf', 'scale=854:480,setsar=1,fps=24', '-af', f'apad,atrim=0:{dur}', '-c:v', 'libx264',
                    '-crf', '18', '-c:a', 'aac', f'{d}/in/cortes/{n}.mp4'], check=True)
json.dump({'negative_default': neg, 'cuts': cuts, 'disenados': sorted(f'P{n:02d}' for n in DISENADOS),
           'ambiente': 'I1/out/ambiente/gabinete-tarde.wav (el del v2)'},
          open('sonido-prompts.json', 'w'), ensure_ascii=False, indent=1)
json.dump({'negative_default': neg, 'cuts': {n: cuts[n] for n in nuevos}},
          open(f'{d}/in/prompts.json', 'w'), ensure_ascii=False, indent=1)
open('sonido-cortes.txt', 'w').write('\n'.join(lineas) + '\n')
print(len(cuts), 'cortes;', len(nuevos), 'nuevos:', ' '.join(nuevos))
