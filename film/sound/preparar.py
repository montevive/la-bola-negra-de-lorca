"""I-1 v3 (third pass, 2026-12-07): planos.json built from v2 with the new 1080p takes.
Usage (from the I-1 v3 data folder): python preparar.py  → planos.json
The takes are in tomas/ as links (those of v2 and those in ../I-1/tercera/tomas). Trims come from Whisper and
the audio energy of each take (cut before the other character's voice,
which is off-screen in the Sister's takes).
- Sister (canon hermana-hoja-a): D P06-P10, D close P12, D P14-P19, E P26-P35, E close P32, K P38 (native 1080).
- Wide shots: T3a (P21) + Carlos insert + T3b (P22-P24, in the wide shot),
  T5 (Topaz), T6 and T10 with the clock frozen.
  T6 is used whole: Carlos's «Siempre.» (P57) stays in the wide shot instead of the old medium shot.
- Carlos close (canon close-up from I-2 v3): A P09/P15, G P31/P34/P36, M P48/P55, N P60.
- P33 hands (Topaz).
Director's review 2026-12-08: new P37 (T4-t3, with the designed handbell from v2), T5-t3c (the Sister no longer
goes through the table), P56 covered with Carlos, P62 upscaled with Topaz.
2026-12-17: new P21 (T3a-t3d: start frame with the lighting of the end one, no longer darkens)
and new P61 (T8-t3b: the servant leaves and Carlos exits passing in front of his sister), both with the clock frozen. Director's cuts
(timecode sheet): P40 up to +02:23, P61 up to +04:16, P63 from +01:05; P37 with the handbell delayed 3.1 s
(Carlos reacts at 3.85 s).
P63 redone (T10-t3c, with no end frame: with T10-fin-r the hat, the basket and the vase morphed at the end).
"""
import json

V2 = json.load(open('../I-1-v2/planos.json'))
T = 'tomas/'
CAMBIOS = {
    6: ('D-hermana-P06-P10-t3-1080.mp4', [0.0, 1.75]),
    8: ('D-hermana-P06-P10-t3-1080.mp4', [4.6, 8.75]),
    9: ('A-carlos-P09-P15-t3b-1080.mp4', [0.0, 1.6]),
    10: ('D-hermana-P06-P10-t3-1080.mp4', [10.7, 17.75]),
    12: ('D-hermana-cerrado-P12-t3-1080.mp4', [0.1, 9.8]),
    14: ('D-hermana-P14-P19-t3b-1080.mp4', [0.3, 5.8]),
    15: ('A-carlos-P09-P15-t3b-1080.mp4', [1.8, 3.2]),
    17: ('D-hermana-P14-P19-t3b-1080.mp4', [9.3, 10.65]),
    19: ('D-hermana-P14-P19-t3b-1080.mp4', [11.9, 16.04]),
    21: ('T3a-P21-general-t3d-1080-reloj.mp4', [0.0, 8.04]),
    22: ('T3b-P22-P24-general-t3-1080-reloj.mp4', [0.0, 3.35]),
    23: ('T3b-P22-P24-general-t3-1080-reloj.mp4', [3.35, 6.3]),
    24: ('T3b-P22-P24-general-t3-1080-reloj.mp4', [6.3, 8.04]),
    26: ('E-hermana-P26-P35-t3-1080.mp4', [1.4, 2.7]),
    28: ('E-hermana-P26-P35-t3-1080.mp4', [5.4, 9.4]),
    30: ('E-hermana-P26-P35-t3-1080.mp4', [10.1, 13.0]),
    31: ('G-carlos-P31-P36-t3-1080.mp4', [0.0, 1.4]),
    32: ('E-hermana-cerrado-P32-t3b-1080.mp4', [0.6, 3.1]),
    33: ('E-manos-P33-t3-1080.mp4', [0.5, 4.0]),
    34: ('G-carlos-P31-P36-t3-1080.mp4', [3.4, 9.2]),
    35: ('E-hermana-P26-P35-t3-1080.mp4', [14.9, 19.04]),
    36: ('G-carlos-P31-P36-t3-1080.mp4', [11.7, 14.6]),
    38: ('K-hermana-P38-t3-1080.mp4', [1.0, 2.8]),
    37: ('T4-P37-general-t3-1080-reloj-campanilla-d3100.mp4', [0.0, 5.04]),
    39: ('T5-P39-P41-general-t3c-1080-reloj.mp4', [0.0, 1.0]),
    40: ('T5-P39-P41-general-t3c-1080-reloj.mp4', [1.0, 3.9583]),
    41: ('T5-P39-P41-general-t3c-1080-reloj.mp4', [6.6, 8.04]),
    48: ('M-carlos-P48-P55-t3-1080.mp4', [0.0, 1.5]),
    55: ('M-carlos-P48-P55-t3-1080.mp4', [4.4, 13.04]),
    56: ('T6-P56-P58-general-t3c-1080-reloj.mp4', [0.0, 9.95]),
    57: ('T6-P56-P58-general-t3c-1080-reloj.mp4', [9.95, 10.9]),
    58: ('T6-P56-P58-general-t3c-1080-reloj.mp4', [10.9, 17.04]),
    60: ('N-carlos-P60-t3-1080.mp4', [3.0, 5.04]),
    61: ('T8-P61-general-t3b-1080-reloj.mp4', [0.0, 4.6667]),
    62: ('T9-P62-puerta-v1-topaz-1080.mp4', [0.0, 6.04]),
    63: ('T10-P63-general-t3c-1080-reloj.mp4', [1.2083, 7.04]),
}
out = []
for p in V2:
    p = {k: v for k, v in p.items() if k not in ('insertos',)} if p['n'] in CAMBIOS else dict(p)
    if p['n'] in CAMBIOS:
        toma, rec = CAMBIOS[p['n']]
        p.update(elegida=T + toma, recorte=rec, vuelta=3, audio='nativo', efectos='nativos')
        p.pop('nota', None)
    else:
        p['elegida'] = T + p['elegida'].split('/')[-1]
    if p['n'] == 57:
        p['camara'] = 'general'
        p['nota'] = 'T6 entero: el «Siempre.» de Carlos en la general (tercera vuelta)'
    if p['n'] == 23:
        p['camara'] = 'general'
        p['nota'] = 'T3b entero: Carlos contesta en la general (puesta en escena aprobada 2026-12-06)'
    if p['n'] == 22:
        # cut to Carlos between P21 and P22: covers the start of T3b (she has already put everything on the table)
        p['insertos'] = [{'desde': 0.0, 'hasta': 1.9, 'toma': T + 'inserto-carlos-P21-P22-t3-1080.mp4', 'toma_desde': 0.5,
                          'nota': 'Carlos la mira en silencio (tercera vuelta); el sonido sigue siendo el de T3b'}]
    if p['n'] == 56:
        # director's review 2026-12-08: between 3.9 and 4.7 s the Sister goes through the round table; covered with Carlos
        p['insertos'] = [{'desde': 3.8, 'hasta': 4.9, 'toma': T + 'inserto-carlos-P21-P22-t3-1080.mp4', 'toma_desde': 2.6,
                          'nota': 'tapa a la Hermana atravesando la mesa (revisión 2026-12-08); el sonido sigue siendo el de T6'}]
    out.append(p)
json.dump(out, open('planos.json', 'w'), ensure_ascii=False, indent=1)
print(len(out), 'planos;', len(CAMBIOS), 'cambiados')
