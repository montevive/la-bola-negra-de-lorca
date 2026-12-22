"""Lip sync with the voices: from the text and audio of each line, the mouth of each person on every frame.

Outside Blender. Phonemes from the text (Castilian Spanish rules) → nine mouth shapes → spread over the timing of
each word (Whisper large-v3, cached in voces/labios/) → opening from the audio energy → salida/<cuadro>/labios.json,
which construir.py turns into the value of each character model's «boca <x>» (mouth) shape keys.
"""

import json
import re
import subprocess
from pathlib import Path

FPS = 24
BOCAS = ("reposo", "a", "e", "i", "o", "u", "mbp", "f", "cons")
VOCALES = {"a": "a", "á": "a", "e": "e", "é": "e", "i": "i", "í": "i", "o": "o", "ó": "o", "u": "u", "ú": "u", "ü": "u"}
SUAVES = "eiéí"                          # after c and g: /θ/ and /x/; after qu and gu: the u is silent
SILENCIO = 0.15        # seconds without voice between words from which the mouth goes back to rest
PESO_VOCAL = 2.0       # when splitting a word, a vowel lasts twice as long as a consonant
CIERRES = ("mbp", "f")   # mouth shapes that close or almost close the lips: not smoothed
APERTURA_MIN = 0.25    # a vowel or consonant mouth shape never opens less than this (even if the voice drops)


def palabras_de(texto: str) -> list:
    return re.findall(r"[a-záéíóúüñ]+", texto.lower())


def fonemas(palabra: str) -> list:
    """Phonemes of a word in the Spanish of Spain (c/z → θ, j and soft g → x, ll → y, silent h…)."""
    p, i, salida = palabra.lower(), 0, []
    while i < len(p):
        c, sig, tras = p[i], p[i + 1:i + 2], p[i + 2:i + 3]
        if p[i:i + 2] == "ch":
            salida.append("ch"); i += 2; continue
        if p[i:i + 2] == "ll":
            salida.append("y"); i += 2; continue
        if p[i:i + 2] == "rr":
            salida.append("rr"); i += 2; continue
        if c in "qg" and sig == "u" and tras and tras in SUAVES:
            salida.append("k" if c == "q" else "g"); i += 2; continue
        if c == "c":
            salida.append("θ" if sig and sig in SUAVES else "k")
        elif c == "z":
            salida.append("θ")
        elif c == "g":
            salida.append("x" if sig and sig in SUAVES else "g")
        elif c == "j":
            salida.append("x")
        elif c == "h":
            pass
        elif c == "v":
            salida.append("b")
        elif c == "w":
            salida.append("u")
        elif c == "x":
            salida += ["k", "s"]
        elif c == "q":
            salida.append("k")
        elif c == "y":
            salida.append("y" if sig and sig in VOCALES else "i")      # «y» alone or at the end sounds like a vowel
        elif c == "r":
            salida.append("rr" if i == 0 else "r")
        elif c in VOCALES:
            salida.append(VOCALES[c])
        else:
            salida.append(c)
        i += 1
    return salida


def visema(fonema: str) -> str:
    if fonema in ("a", "e", "i", "o", "u"):
        return fonema
    if fonema in ("p", "b", "m"):
        return "mbp"
    return "f" if fonema == "f" else "cons"


def tramos(texto: str, oidas: list, duracion: float) -> tuple:
    """(word of the text, start, end) in seconds of the voice. If Whisper hears as many words as the text has, its
    timings; otherwise, the text spread over the heard span (or the whole voice) in proportion to letters, plus a
    warning."""
    escritas = palabras_de(texto)
    if oidas and len(oidas) == len(escritas):
        return [(w, o[1], o[2]) for w, o in zip(escritas, oidas)], False
    ini, fin = (oidas[0][1], oidas[-1][2]) if oidas else (0.0, duracion)
    total = sum(len(w) for w in escritas) or 1
    salida, t = [], ini
    for w in escritas:
        t1 = t + (fin - ini) * len(w) / total
        salida.append((w, t, t1))
        t = t1
    return salida, True


def bocas_por_fotograma(tramos: list, n: int, fps: int = FPS) -> list:
    salida, previo_fin, previa = ["reposo"] * n, None, "reposo"
    for palabra, ini, fin in tramos:
        bocas = [visema(f) for f in fonemas(palabra)] or ["cons"]
        pesos = [PESO_VOCAL if b in ("a", "e", "i", "o", "u") else 1.0 for b in bocas]
        if previo_fin is not None and ini - previo_fin <= SILENCIO:          # short gap: the last mouth shape is held
            for f in range(max(0, round(previo_fin * fps)), min(n, round(ini * fps))):
                salida[f] = previa
        t, total = ini, sum(pesos)
        for b, w in zip(bocas, pesos):
            t1 = t + (fin - ini) * w / total
            for f in range(max(0, round(t * fps)), min(n, max(round(t1 * fps), round(t * fps) + 1))):
                salida[f] = b
            t = t1
        previo_fin, previa = fin, bocas[-1]
    for f in range(len(salida) - 1):                 # a one-frame lip closure (m/b/p, f) is not visible
        if salida[f] in CIERRES and (f == 0 or salida[f - 1] != salida[f]) and salida[f + 1] not in (salida[f], "reposo"):
            salida[f + 1] = salida[f]
    return salida


def energia(audio: Path, fps: int = FPS) -> list:
    """Volume (RMS) per frame of the whole audio, from 0 to 1 (1 = the 95th percentile of the voice)."""
    import numpy as np
    crudo = subprocess.run(["ffmpeg", "-v", "error", "-i", str(audio), "-ac", "1", "-ar", "16000", "-f", "f32le", "-"],
                           capture_output=True, check=True).stdout
    x = np.frombuffer(crudo, dtype=np.float32)
    paso = 16000 // fps
    rms = np.array([np.sqrt(np.mean(x[i:i + paso] ** 2)) for i in range(0, len(x), paso)]) if len(x) else np.zeros(0)
    voz = rms[rms > 0.01]
    techo = float(np.percentile(voz, 95)) if len(voz) else 1.0
    return [round(float(min(1.0, v / techo)), 3) for v in rms]


def pista_voz(texto: str, oidas: list, energia_voz: list, recorte: float, duracion: float, inicio: float, n: int,
              fps: int = FPS) -> tuple:
    """Weight of each mouth shape on the scene frames where this voice plays (from recorte to recorte + duracion of the
    audio, placed at `inicio`). Words that Whisper hears outside that span do not count."""
    dentro = [(w, max(a, recorte) - recorte, min(b, recorte + duracion) - recorte)   # only the part that plays
              for w, a, b in oidas if b > recorte and a < recorte + duracion]
    trs, aviso = tramos(texto, dentro, duracion)
    bocas = bocas_por_fotograma(trs, max(1, round(duracion * fps)), fps)
    f0, salida = round(inicio * fps), {}
    for k, b in enumerate(bocas):
        f = f0 + k
        if b == "reposo" or not 0 <= f < n:
            continue
        e = round((recorte + k / fps) * fps)
        ap = 1.0 if b in ("mbp", "f") else max(APERTURA_MIN, energia_voz[e] if e < len(energia_voz) else 0.0)
        salida.setdefault(b, [0.0] * n)[f] = ap
    return salida, aviso


def suavizar(serie: list) -> list:
    """Three-frame average: about two frames of blend between one mouth shape and the next."""
    return [sum(serie[max(0, i - 1):i + 2]) / len(serie[max(0, i - 1):i + 2]) for i in range(len(serie))]


def calcular(cal: dict, oidas: dict, energia_de) -> tuple:
    """{person: {mouth shape: [weight per scene frame]}} for those with a character model, without off-stage lines; and warnings."""
    n = round(cal["duracion"] * FPS) + 1
    pesos, avisos = {}, []
    for r in cal["replicas"]:
        if r.get("off"):
            continue
        for v in r["voces"]:
            persona = v.get("personaje") or r["personaje"]
            if not cal["personajes"].get(persona, {}).get("modelo"):
                continue
            texto = v.get("texto") or r["texto"]
            duracion = v.get("duracion") or (r["fin"] - r["inicio"])
            pista, aviso = pista_voz(texto, oidas.get(v["audio"], []), energia_de(v["audio"]), v.get("recorte", 0.0),
                                     duracion, r["inicio"], n)
            if aviso:
                avisos.append(f"{persona}: «{texto}» (línea {r['linea']}): Whisper no casa con el texto; boca repartida "
                              "por la duración de la voz")
            destino = pesos.setdefault(persona, {})
            for boca, serie in pista.items():
                acumulada = destino.setdefault(boca, [0.0] * n)
                for i, x in enumerate(serie):
                    acumulada[i] = max(acumulada[i], x)
    return {p: {b: [round(x, 3) for x in s] for b, s in cerrar(d).items()} for p, d in pesos.items()}, avisos


def cerrar(crudos: dict) -> dict:
    """Smooths the mouth shapes, but on the frames of a closure (m/b/p, f) that shape keeps its unsmoothed value and the
    others fade out in proportion: otherwise the blend leaves the mouth half open and the m does not show."""
    suaves = {b: suavizar(s) for b, s in crudos.items()}
    for cierre in CIERRES:
        if cierre not in crudos:
            continue
        for i, c in enumerate(crudos[cierre]):
            if c > 0:
                suaves[cierre][i] = c
                for b in suaves:
                    if b != cierre:
                        suaves[b][i] *= 1 - c
    return suaves


def audio_16k(ruta: Path):
    """The audio decoded with ffmpeg to 16 kHz mono, for Whisper (the PyAV that comes with faster-whisper fails with
    newer versions of av)."""
    import numpy as np
    crudo = subprocess.run(["ffmpeg", "-v", "error", "-i", str(ruta), "-ac", "1", "-ar", "16000", "-f", "f32le", "-"],
                           capture_output=True, check=True).stdout
    return np.frombuffer(crudo, dtype=np.float32)


def transcriptor_local(modelo: str = "large-v3"):
    def transcribir(rutas: list) -> dict:
        from faster_whisper import WhisperModel
        m, salida = WhisperModel(modelo, device="cpu", compute_type="int8"), {}
        for r in rutas:
            segmentos, _ = m.transcribe(audio_16k(Path(r)), language="es", word_timestamps=True)
            salida[Path(r).name] = [[w.word.strip(), round(w.start, 3), round(w.end, 3)] for s in segmentos for w in s.words]
        return salida
    return transcribir


def transcriptor():
    """Whisper large-v3 on the GPU machine if possible (GPU 0); otherwise on this one, warning that it is slow."""
    import remoto
    if remoto.disponible():
        return remoto.transcribir
    print(f"aviso: {remoto.motivo()}; Whisper large-v3 en esta máquina (lento)")
    return transcriptor_local()


def oidas_de(cal: dict, raiz: Path, transcribir) -> dict:
    """Words heard in each voice of those with a character model ({"voces/x.mp3": [(word, start, end), …]}): from the
    voces/labios/<x>.json cache or, for the missing ones, transcribed in one batch."""
    audios = sorted({v["audio"] for r in cal["replicas"] if not r.get("off") for v in r["voces"]
                     if cal["personajes"].get(v.get("personaje") or r["personaje"], {}).get("modelo")})
    cache = raiz / "voces" / "labios"
    cache.mkdir(parents=True, exist_ok=True)
    faltan = [a for a in audios if not (cache / f"{Path(a).stem}.json").exists()]
    if faltan:
        for nombre, palabras in transcribir([raiz / a for a in faltan]).items():
            (cache / f"{Path(nombre).stem}.json").write_text(json.dumps(palabras, ensure_ascii=False), encoding="utf-8")
    sin = [a for a in audios if not (cache / f"{Path(a).stem}.json").exists()]
    if sin:
        raise RuntimeError(f"Whisper no devolvió {', '.join(sin)}")
    return {a: [tuple(x) for x in json.loads((cache / f"{Path(a).stem}.json").read_text(encoding="utf-8"))] for a in audios}
