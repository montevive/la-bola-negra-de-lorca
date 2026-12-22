"""Circumstances of each simulated day: day type (Markov chain), who is there, the weather and the events.

Everything depends only on (seed, day number, previous day type, recent events), so repeating a day
gives exactly the same circumstances.
"""

import random
from datetime import date, timedelta

from agente_lorca.contexto import fecha_larga

EN_INVIERNO = {"calor": "frio"}
ESTADO_MARKOV = {v: k for k, v in EN_INVIERNO.items()}


def _elegir(rng: random.Random, pesos: dict[str, float]) -> str:
    opciones = list(pesos)
    return rng.choices(opciones, weights=[pesos[o] for o in opciones], k=1)[0]


def _presente(persona: dict, fecha: date, en_huerta: bool, rng: random.Random) -> bool:
    if (desde := persona.get("desde")) and fecha < desde:
        return False
    if (hasta := persona.get("hasta")) and fecha > hasta:
        return False
    return rng.random() < persona["huerta" if en_huerta else "fuera"]


def _toca(ancla: dict, fecha: date) -> bool:
    f = ancla["fecha"]
    if ancla.get("anual"):
        return (f.month, f.day) == (fecha.month, fecha.day) and fecha.year >= f.year
    return f == fecha


def generar(cfg, calendario: dict, n: int, tipo_ayer: str | None, sucesos_recientes: dict[str, int]) -> dict:
    sim = cfg.simulacion
    rng = random.Random(f"{sim['semilla']}:{n}")
    fecha = cfg.fecha_inicio + timedelta(days=n - 1)
    anclas = [a for a in calendario.get("ancla", []) if _toca(a, fecha)]
    tipo_forzado = next((a["tipo"] for a in anclas if a.get("tipo")), None)
    if tipo_forzado:
        tipo = tipo_forzado
    elif tipo_ayer is None:
        tipo = sim["tipo_dia_inicial"]
    else:
        tipo = _elegir(rng, cfg.markov[ESTADO_MARKOV.get(tipo_ayer, tipo_ayer)])
    if fecha.month not in sim.get("meses_calor", range(1, 13)):
        tipo = EN_INVIERNO.get(tipo, tipo)
    en_huerta = tipo != "fuera"
    personas = {p["id"]: p for p in calendario.get("persona", [])}
    presentes = [pid for pid, p in personas.items() if _presente(p, fecha, en_huerta, rng)]
    for a in anclas:
        presentes += [pid for pid in a.get("presentes", []) if pid not in presentes]

    sucesos = [a["texto"] for a in anclas]
    lista = calendario.get("sucesos", {}).get("lista", [])
    if lista and rng.random() < sim["probabilidad_suceso"]:
        libres = [i for i in range(len(lista)) if n - sucesos_recientes.get(str(i), -10_000) > sim["dias_sin_repetir_suceso"]]
        if libres:
            i = rng.choice(libres)
            sucesos.append(lista[i])
            sucesos_recientes[str(i)] = n

    ultimo_dia = n == cfg.limites["max_dias"]
    if ultimo_dia:
        sucesos.append(calendario["ultimo_dia"]["texto"])

    mes = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"][fecha.month - 1]
    tiempos = calendario.get("tiempo", {}).get(mes) or ["un día corriente"]
    return {
        "dia": n,
        "fecha": fecha.isoformat(),
        "fecha_larga": fecha_larga(fecha),
        "lugar": sim["lugar"] if en_huerta else "Granada",
        "tipo": tipo,
        "narracion": calendario["tipos"][tipo],
        "tiempo": rng.choice(tiempos),
        "presentes": presentes,
        "presentes_nombres": [personas[p]["nombre"] for p in presentes if p in personas],
        "sucesos": sucesos,
        "cupo": cfg.cupos[tipo],
        "escritorio": en_huerta,
        "ultimo_dia": ultimo_dia,
        "fuentes": [a["fuente"] for a in anclas],
    }
