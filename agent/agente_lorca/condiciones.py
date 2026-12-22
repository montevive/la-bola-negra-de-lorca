"""Manuscript metrics and the conditions for considering the play finished."""

from collections import defaultdict

from agente_lorca.manuscrito import ORIGEN_1936, cambio


def _revisada(manuscrito, pieza, umbral: float) -> bool:
    """The 1936 sheets cannot be rewritten, so they do not count. For the rest, revision is measured as the
    cumulative change between the first version and the current one (Lorca corrects in small, successive cuts)."""
    if pieza.origen == ORIGEN_1936:
        return True
    if len(pieza.versiones) < 2:
        return False
    return cambio(manuscrito.texto(pieza.id, pieza.versiones[0].n), manuscrito.texto(pieza.id)) >= umbral


def _ultimo_cambio_importante(manuscrito, umbral: float) -> int:
    seqs = [
        v.seq
        for p in manuscrito.activas()
        for v in p.versiones
        if v.clase != "inicial" and (v.n == 1 or v.cambio >= umbral)
    ]
    return max(seqs, default=0)


def evaluar(manuscrito, cuaderno, cfg, dia: int, referencia_palabras: int) -> dict:
    c = cfg.condiciones
    activas = manuscrito.activas()
    palabras = manuscrito.palabras_activas()
    objetivo = int(referencia_palabras * c["proporcion_palabras"])
    plan = manuscrito.plan_actual()
    por_acto = defaultdict(int)
    for p in activas:
        por_acto[p.acto] += p.versiones[-1].palabras
    sin_revisar = [p.id for p in activas if not _revisada(manuscrito, p, c["cambio_minimo_revision"])]
    ultimo_cambio = _ultimo_cambio_importante(manuscrito, c["cambio_importante"])
    lecturas_completas = [l for l in manuscrito.lecturas if l["completa"]]
    lectura_valida = any(l["seq"] > ultimo_cambio for l in lecturas_completas)
    pendientes = cuaderno.pendientes()

    condiciones = []
    if c["exigir_titulo"]:
        ok = bool(plan and plan["titulo_decidido"] and plan["titulo_trabajo"].strip())
        condiciones.append(("título decidido", ok, plan["titulo_trabajo"] if plan else "sin plan"))
    if c.get("exigir_extension", True):
        condiciones.append(("extensión suficiente", palabras >= objetivo, f"{palabras} de unas {objetivo} palabras"))
    condiciones.append(("todas las piezas revisadas al menos una vez", not sin_revisar, ", ".join(sin_revisar) or "todas"))
    if c["exigir_lectura_completa"]:
        detalle = "hecha después del último cambio importante" if lectura_valida else "falta una lectura completa en voz alta posterior al último cambio importante"
        condiciones.append(("lectura completa en voz alta", lectura_valida, detalle))
    if c["exigir_sin_pendientes"]:
        condiciones.append(("sin pendientes abiertos", not pendientes, ", ".join(f"n.º {e['n']}" for e in pendientes) or "ninguno"))
    condiciones.append(("días de trabajo", dia >= c["dias_minimos"], f"día {dia}"))

    return {
        "metricas": {
            "piezas": len(activas),
            "palabras": palabras,
            "palabras_por_acto": dict(sorted(por_acto.items())),
            "versiones_por_pieza": {p.id: p.version for p in activas},
            "lecturas_completas": len(lecturas_completas),
            "pendientes_abiertos": len(pendientes),
            "referencia_palabras_dramas": referencia_palabras,
        },
        "condiciones": [{"nombre": n, "cumple": ok, "detalle": d} for n, ok, d in condiciones],
        "todas": all(ok for _, ok, _ in condiciones),
    }


def texto(evaluacion: dict) -> str:
    m = evaluacion["metricas"]
    actos = ", ".join(f"acto {a}: {p}" for a, p in m["palabras_por_acto"].items() if a > 0) or "ninguno"
    filas = [
        f"La obra tiene {m['piezas']} piezas y {m['palabras']} palabras (palabras por acto: {actos}).",
        f"Tus dramas tienen de mediana unas {m['referencia_palabras_dramas']} palabras.",
        f"Lecturas completas en voz alta: {m['lecturas_completas']}. Pendientes abiertos en el cuaderno: {m['pendientes_abiertos']}.",
        "Condiciones para darla por terminada:",
    ]
    filas += [f"- [{'sí' if c['cumple'] else 'no'}] {c['nombre']}: {c['detalle']}" for c in evaluacion["condiciones"]]
    filas.append("Puedes darla por terminada." if evaluacion["todas"] else "Todavía no se puede dar por terminada.")
    return "\n".join(filas)
