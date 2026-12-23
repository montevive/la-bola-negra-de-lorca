# /// script
# dependencies = ["numpy", "scipy", "soundfile", "pyloudnorm"]
# ///
"""The mixing board: 23 seconds of scene I-1 (shots 42 to 46), track by track.

It repeats the mix of the film (film/sound/mezclar_sonido.py) over the whole scene and cuts it afterward: with
the stretch alone, the levels would be different. Leaves in the destination, in mono AAC and with the provenance
mark:

    mezcla.m4a     as in the film: the sum of the next three
    voz.m4a        the voice of the takes, separated with MelBand-RoFormer
    efectos.m4a    one effect per shot, already turned down 20 dB while someone speaks
    ambiente.m4a   the continuous ambience, already turned down 6 dB while someone speaks
    resto.m4a      the other sound there was before we remade it: what the takes had besides the voice and, in shot
                   46, our clock

and datos.json: the stretches in which someone speaks, with the margin of the mix; how much each track is turned
down; the height of their waves, in decibels; which part of the energy is voice; and what is said and played,
with its time.

If the repeated mix is not the one in the film, or its volume changes when it is cut, it generates nothing.
"""

import json
import re
from pathlib import Path

import numpy as np
import pyloudnorm as pyln
from scipy.ndimage import maximum_filter1d, uniform_filter1d

import procedencia
from sonido import SR, a_m4a, db, decodificar, leer, lufs

CUADRO = Path("ejecuciones/20261004-115906-s1929/video/final/I-1-v3")
A, B = 133.6, 156.3              # s of the scene
VOZ, MARGEN = -45, 0.6           # dB above which there is voice, and the window that widens it: 0.3 s on each side
# How much each track goes down under the voice and how long it takes (s). The ramp of the curve on the page is
# the moving average of the mix.
BAJAN = {"efectos": {"dB": -20, "rampa": 0.15}, "ambiente": {"dB": -6.02, "rampa": 0.25}}
PIANO = (3.0, 7.6)               # s of shot 43 in which she plays
NUESTROS = ["P02", "P37", "P46"]  # the shots whose sound we put in the take ourselves, with nobody speaking
PUNTOS = 240                     # of each wave
SUELO = -60                      # dB of the lowest wave that is drawn
# Who made each track. In the effects, the piano of shot 43 is the one of the take; in the rest, we put in the
# clock of shot 46, with MMAudio, before separating the voice.
MODELOS = {"mezcla": ["Seedance 2.5", "MMAudio"], "voz": ["Seedance 2.5"], "efectos": ["MMAudio", "Seedance 2.5"],
           "ambiente": ["MMAudio"], "resto": ["Seedance 2.5", "MMAudio"]}


def mezclar(cuadro: Path) -> dict:
    """The mix of mezclar_sonido.py and its tracks, with the whole scene, and where each shot starts."""
    trabajo = cuadro / "sonido-trabajo"
    voz, resto = leer(trabajo / "voz-limpia.wav"), leer(next((trabajo / "sep").glob("*(other)*.wav")))
    n, efectos, planos, t = len(voz), [], {}, 0.0
    for linea in (cuadro / "sonido-cortes.txt").read_text().splitlines():
        nombre, dura = linea.split()
        x, largo, borde = leer(trabajo / "mmaudio-limpio" / f"{nombre[:-4]}.wav"), int(round(float(dura) * SR)), int(0.02 * SR)
        x = np.pad(x[:largo], (0, max(0, largo - len(x))))
        x[:borde] *= np.linspace(0, 1, borde)
        x[-borde:] *= np.linspace(1, 0, borde)
        efectos.append(x)
        planos[nombre[:-4]] = t
        t += float(dura)
    efectos = np.concatenate(efectos)
    efectos = np.pad(efectos, (0, max(0, n - len(efectos))))[:n]

    vuelta = leer(trabajo / "ambiente.wav")
    ambiente, cruce = vuelta, 5 * SR
    while len(ambiente) < n:
        w = np.linspace(0, 1, cruce)
        ambiente = np.concatenate([ambiente[:-cruce], ambiente[-cruce:] * (1 - w) + vuelta[:cruce] * w, vuelta[cruce:]])
    ambiente = ambiente[:n]

    def nivel(x, cuanto):
        return pyln.normalize.loudness(x, lufs(x), cuanto)
    envolvente = 20 * np.log10(np.sqrt(uniform_filter1d(voz ** 2, int(0.02 * SR))) + 1e-9)
    habla = maximum_filter1d((envolvente > VOZ).astype(float), int(MARGEN * SR))
    efectos = nivel(efectos, -30) * (1 - 0.9 * uniform_filter1d(habla, int(BAJAN["efectos"]["rampa"] * SR)))
    ambiente = nivel(ambiente, -40) * (1 - 0.5 * uniform_filter1d(habla, int(BAJAN["ambiente"]["rampa"] * SR)))
    mezcla = voz + efectos + ambiente
    g = 10 ** ((-19 - lufs(mezcla)) / 20)
    pistas = {"mezcla": mezcla, "voz": voz, "efectos": efectos, "ambiente": ambiente, "resto": resto}
    return {"pistas": {k: x * g for k, x in pistas.items()}, "habla": habla, "suena": envolvente > VOZ, "planos": planos}


def tramos(habla: np.ndarray) -> list[list[float]]:
    """Where someone speaks, in seconds from A. A stretch that starts before or ends after is left whole, and one that
    just misses also counts: its ramp comes into the cut."""
    cerca = max(b["rampa"] for b in BAJAN.values()) / 2
    cambios = np.flatnonzero(np.diff(np.pad(habla > 0, 1).astype(int))).reshape(-1, 2) / SR - A
    return [[round(float(i), 3), round(float(f), 3)] for i, f in cambios if f > -cerca and i < B - A + cerca]


def onda(x: np.ndarray) -> list[int]:
    """The peak of each piece, in whole decibels."""
    return [max(SUELO, round(float(20 * np.log10(np.abs(trozo).max() + 1e-9)))) for trozo in np.array_split(x, PUNTOS)]


def lo_que_pasa(cuadro: Path, planos: dict) -> list[dict]:
    """The lines of the stretch, with the text of the play and the times Whisper gave over the edit, and the piano and
    the clock."""
    oidas = [(p, float(i) - A, float(f) - A) for p, i, f in
             re.findall(r"(\S+?)\[([\d.]+)-([\d.]+)\]", (cuadro / "whisper-montaje.txt").read_text(encoding="utf-8")) if A < float(i) < B]
    lista = [{"que": "piano", "i": planos["P43"] - A + PIANO[0], "f": planos["P43"] - A + PIANO[1]},
             {"que": "reloj", "i": planos["P46"] - A, "f": B - A}]
    limpia = lambda t: re.sub(r"\W", "", t).lower()    # noqa: E731
    k = 0
    for plano in json.loads((cuadro / "planos.json").read_text(encoding="utf-8")):
        if not 42 <= plano["n"] <= 46:
            continue
        for r in plano["replicas"]:
            cuantas = len(r["texto"].split())
            suyas, k = oidas[k:k + cuantas], k + cuantas
            if [limpia(p) for p, *_ in suyas] != [limpia(p) for p in r["texto"].split()]:
                raise ValueError(f"en el plano {plano['n']} Whisper no lee «{r['texto']}», sino «{' '.join(p for p, *_ in suyas)}»")
            lista.append({"quien": r["personaje"], "es": r["texto"], "i": suyas[0][1], "f": suyas[-1][2]})
    return [{**p, "i": round(p["i"], 2), "f": round(p["f"], 2)} for p in sorted(lista, key=lambda p: p["i"])]


def generar(fuentes: Path, destino: Path, puertas: dict) -> None:
    if not all(puertas.get(p) is True for p in ("escucha", "mmaudio")):
        raise ValueError("solo se genera con las puertas escucha y mmaudio abiertas")
    cuadro = fuentes / CUADRO
    m = mezclar(cuadro)
    crudo, publicada = leer(cuadro / "sonido.wav.crudo.wav"), leer(cuadro / "sonido.wav")
    n = min(len(crudo), len(m["pistas"]["mezcla"]))
    residuo = db(m["pistas"]["mezcla"][:n] - crudo[:n])
    if residuo > -100:
        raise ValueError(f"la mezcla no es la de la película: difieren en {residuo:.0f} dB")

    tramo = slice(int(A * SR), int(B * SR))
    pistas = {k: x[tramo] for k, x in m["pistas"].items()}
    for nombre, x in pistas.items():
        a_m4a(x, destino / f"{nombre}.m4a", procedencia.marca("mezcla", *MODELOS[nombre]))
    abiertas = {k: decodificar(destino / f"{k}.m4a") for k in pistas}
    suma = lufs(abiertas["voz"] + abiertas["efectos"] + abiertas["ambiente"])
    if abs(suma - lufs(publicada[tramo])) > 1:
        raise ValueError(f"las tres pistas juntas dan {suma:.1f} LUFS y la película, {lufs(publicada[tramo]):.1f}")

    # What there is in the tracks, and the same without the shots we put sound in: only what came with the takes.
    de_las_tomas, planos = np.ones(n, bool), list(m["planos"].items())
    for (plano, i), (_, f) in zip(planos, [*planos[1:], (None, np.inf)]):
        if plano in NUESTROS:
            de_las_tomas[int(i * SR):int(min(f * SR, n))] = False

    def parte(cuando, cuales=slice(None)):
        voz, resto = (float((m["pistas"][k][:n][cuando][cuales] ** 2).sum()) for k in ("voz", "resto"))
        return round(100 * voz / (voz + resto), 1)
    energia = {"tramo": parte(tramo), "tramoTomas": parte(tramo, de_las_tomas[tramo]),
               "escena": parte(slice(None)), "escenaTomas": parte(slice(None), de_las_tomas),
               "tiempo": round(float(100 * m["suena"][tramo].mean()), 1)}
    ficheros = [destino / f"{k}.m4a" for k in pistas]
    datos = {"duracion": round(B - A, 3), "mb": round(sum(f.stat().st_size for f in ficheros) / 1e6, 1), "energia": energia,
             "habla": tramos(m["habla"]), "bajan": BAJAN, "ondas": {k: onda(x) for k, x in pistas.items() if k != "mezcla"},
             "pasa": lo_que_pasa(cuadro, m["planos"])}
    (destino / "datos.json").write_text(json.dumps(datos, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"mezcla: residuo contra la de la película {residuo:.0f} dB; el tramo, {suma:.1f} LUFS (publicado, {lufs(publicada[tramo]):.1f}); "
          f"voz: {energia['tramo']} % de la energía, {energia['tramoTomas']} % sin el reloj; en la escena, {energia['escena']} % y {energia['escenaTomas']} % "
          f"sin lo que pusimos; {energia['tiempo']} % del tiempo; "
          f"alguien habla: {datos['habla']}")
