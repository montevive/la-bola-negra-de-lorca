# /// script
# dependencies = ["numpy", "scipy", "soundfile", "pyloudnorm", "pillow"]
# ///
"""The piano nobody was playing: five effects of scene I-1 with something in them that we had not asked for, before
and after.

Two different remedies. Shots 50 and 54 had a chord: they were generated again with another prompt. In 7, 34 and
43 a transcription program reads words: the file is the same, with those stretches turned down 24 dB. That was
also done to the first two, after generating them. "After" is always what is in the film.

Leaves in the destination, for each shot, P50-antes.m4a (before) and P50-despues.m4a (after), with the
provenance mark, and their spectrograms in WebP, from 0 to 2 kHz and both on the same scale. The spectrograms
are our own drawings and have no mark. In datos.json, the notes of the chord, what the transcription program
reads, the stretches turned down, the loudness and the prompts.
"""

import json
import re
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.signal import find_peaks

import procedencia
from sonido import SR, a_m4a, leer, lufs

FINAL = Path("ejecuciones/20261004-115906-s1929/video/final")
# Where the "before" comes from, and which scene keeps the prompt it was made with.
CASOS = {
    "P50": {"que": "acorde", "antes": "v2mm", "prompt": "I-1-v2"},
    "P54": {"que": "acorde", "antes": "v2mm", "prompt": "I-1-v2"},
    "P07": {"que": "palabras", "antes": "mmaudio", "prompt": "I-1-v2"},
    "P34": {"que": "palabras", "antes": "mmaudio", "prompt": "I-1-v3"},
    "P43": {"que": "palabras", "antes": "mmaudio", "prompt": "I-1-v2"},
}
INVENTADAS = ["P32", "P10"]      # other effects of the scene in which Whisper reads something nobody says
CON_PIANO = ["P43"]              # the piano of the take itself, which is by Seedance, was added to its "after"
MARGEN = 0.1                     # s turned down on each side of what was read, to be safe
AGUDO = 2000                     # Hz of the top edge of the spectrogram
ANCHO, ALTO = 900, 300
VENTANA, FFT = 4096, 16384       # samples: 93 ms of sound per column
RANGO = 60                       # dB drawn below the loudest point of the "before"
COLORES = [(0, (20, 15, 11)), (0.45, (110, 75, 42)), (0.8, (222, 160, 92)), (1, (255, 246, 224))]    # from the background to the paper
NOTAS = ["la", "la#", "si", "do", "do#", "re", "re#", "mi", "fa", "fa#", "sol", "sol#"]


def espectro(x: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Frequencies and level (dB, no reference) of the whole sound."""
    return np.fft.rfftfreq(len(x), 1 / SR), 20 * np.log10(np.abs(np.fft.rfft(x * np.hanning(len(x)))) + 1e-9)


def nota(hz: float) -> tuple[str, float]:
    """The nearest tempered note, and how many hundredths of a semitone away it is."""
    semitonos = 12 * np.log2(hz / 440)
    return NOTAS[round(semitonos) % 12], float(100 * (semitonos - round(semitonos)))


def picos(x: np.ndarray) -> list[float]:
    """The peaks between 200 and 800 Hz less than 13 dB below the strongest, which stand out 20 dB from what is around
    them and are 40 Hz apart."""
    f, nivel = espectro(x)
    k = (f > 200) & (f < 800)
    f, nivel = f[k], nivel[k]
    i, _ = find_peaks(nivel, height=nivel.max() - 13, prominence=20, distance=max(1, round(40 / (f[1] - f[0]))))
    return [float(v) for v in f[i]]


def acorde(antes: np.ndarray, nuevo: np.ndarray) -> list[dict]:
    """The notes of the "before" and the decibels each one loses in the one generated again, with nothing turned down
    yet."""
    (fa, na), (fn, nn) = espectro(antes), espectro(nuevo)
    en = lambda f, n, hz: float(n[(f > hz - 6) & (f < hz + 6)].max())    # noqa: E731
    lista = []
    for hz in picos(antes):
        nombre, centesimas = nota(hz)
        if abs(centesimas) > 25:
            raise ValueError(f"{hz:.0f} Hz no es ninguna nota: le sobran {centesimas:.0f} centésimas a {nombre}")
        lista.append({"hz": round(hz), "nota": nombre, "pierde": round(en(fa, na, hz) - en(fn, nn, hz))})
    return lista


def dibujo(x: np.ndarray) -> np.ndarray:
    """The spectrogram in decibels: one column per pixel and, from top to bottom, from AGUDO to 0 Hz."""
    centros = np.linspace(0, len(x) - 1, ANCHO).round().astype(int)
    con_borde = np.pad(x, VENTANA // 2)
    trozos = np.stack([con_borde[c:c + VENTANA] for c in centros]) * np.hanning(VENTANA)
    hasta = int(AGUDO / SR * FFT) + 1
    return 20 * np.log10(np.abs(np.fft.rfft(trozos, FFT))[:, :hasta].T[::-1] + 1e-9)


def a_imagen(nivel: np.ndarray, maximo: float, salida: Path) -> None:
    v = np.clip((nivel - maximo) / RANGO + 1, 0, 1)
    rgb = np.stack([np.interp(v, [p for p, _ in COLORES], [c[i] for _, c in COLORES]) for i in range(3)], -1)
    Image.fromarray(rgb.round().astype(np.uint8)).resize((ANCHO, ALTO), Image.LANCZOS).save(salida, quality=82, method=6)


def lecturas(texto: str) -> dict[str, list[tuple[str, float, float]]]:
    """What Whisper reads in each effect: `{plano: [(palabra, inicio, fin)]}` (shot, word, start, end)."""
    planos, plano = {}, None
    for linea in texto.splitlines():
        if linea.startswith("=="):
            plano = Path(linea.split()[-1]).stem
        for palabra, i, f in re.findall(r"(\S+?)\[([\d.]+)-([\d.]+)\]", linea):
            planos.setdefault(plano, []).append((palabra, float(i), float(f)))
    return planos


def juntar(tramos: list[list[float]], dura: float) -> list[list[float]]:
    """The stretches turned down, with their margin and without overlaps."""
    juntos = []
    for i, f in sorted([max(0, i - MARGEN), min(dura, f + MARGEN)] for i, f in tramos):
        if juntos and i <= juntos[-1][1]:
            juntos[-1][1] = max(juntos[-1][1], f)
        else:
            juntos.append([i, f])
    return [[round(i, 2), round(f, 2)] for i, f in juntos]


def generar(fuentes: Path, destino: Path, puertas: dict) -> None:
    if not all(puertas.get(p) is True for p in ("escucha", "mmaudio")):
        raise ValueError("solo se genera con las puertas escucha y mmaudio abiertas")
    final = fuentes / FINAL
    trabajo = final / "I-1-v3" / "sonido-trabajo"
    leidas = lecturas((trabajo / "whisper-efectos.txt").read_text(encoding="utf-8"))
    detector = json.loads((trabajo / "vad-foley.json").read_text())
    prompts = {c: json.loads((final / c / "sonido-prompts.json").read_text(encoding="utf-8")) for c in ("I-1-v2", "I-1-v3")}

    def pedido(cuadro, plano):
        corte = prompts[cuadro]["cuts"][plano]
        return {"si": corte["prompt"], "no": corte.get("negative", prompts[cuadro]["negative_default"])}
    casos = []
    for plano, caso in CASOS.items():
        ficheros = {"antes": trabajo / caso["antes"] / f"{plano}.wav", "despues": trabajo / "mmaudio-limpio" / f"{plano}.wav"}
        antes, despues = map(leer, ficheros.values())
        if len(antes) != len(despues) or np.corrcoef(antes, despues)[0, 1] > 0.99:
            raise ValueError(f"{plano}: el «antes» y el «después» son el mismo sonido, o no duran lo mismo")
        dura = len(antes) / SR
        dibujos = {"antes": dibujo(antes), "despues": dibujo(despues)}
        for cual, fichero in ficheros.items():
            modelos = ["MMAudio"] + (["Seedance 2.5"] if cual == "despues" and plano in CON_PIANO else [])
            a_m4a(fichero, destino / f"{plano}-{cual}.m4a", procedencia.marca("fantasma", *modelos))
            a_imagen(dibujos[cual], dibujos["antes"].max(), destino / f"{plano}-{cual}.webp")
        palabras, voz = leidas.get(plano, []), detector.get(plano, [])
        d = {"plano": int(plano[1:]), "id": plano, "que": caso["que"], "duracion": round(dura, 3),
             "lufs": {"antes": round(lufs(antes), 1), "despues": round(lufs(despues), 1)},
             "lee": " ".join(p for p, *_ in palabras), "leido": [round(palabras[0][1], 2), round(palabras[-1][2], 2)],
             "detector": [[round(i, 2), round(f, 2)] for i, f in voz],
             "bajado": juntar([[i, f] for _, i, f in palabras] + voz, dura), "pedido": pedido(caso["prompt"], plano)}
        if caso["que"] == "acorde":
            d |= {"notas": acorde(antes, leer(trabajo / "mmaudio" / f"{plano}.wav")), "nuevo": pedido("I-1-v3", plano)}
        casos.append(d)
        print(f"fantasma: {plano}, {dura:.2f} s, de {d['lufs']['antes']} a {d['lufs']['despues']} LUFS, se lee «{d['lee']}», bajado {d['bajado']}"
              + (f", notas {[(n['hz'], n['nota'], n['pierde']) for n in d['notas']]}" if "notas" in d else ""))
    inventa = [" ".join(p for p, *_ in leidas[plano]) for plano in INVENTADAS]
    (destino / "datos.json").write_text(json.dumps({"agudo": AGUDO, "inventa": inventa, "casos": casos}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
