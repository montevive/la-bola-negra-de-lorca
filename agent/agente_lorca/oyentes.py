"""Simulated listeners: each one hears the reading and reacts in character (another model call)."""

import json

ESQUEMA_REACCION = {
    "type": "object",
    "properties": {
        "reaccion": {"type": "string"},
        "reparo": {"type": "string"},
        "pregunta": {"type": "string"},
        "incomodidad": {"type": "integer", "enum": [0, 1, 2, 3]},
    },
    "required": ["reaccion", "reparo", "pregunta", "incomodidad"],
    "additionalProperties": False,
}


def ficha(oyente_id: str, oyentes: dict) -> str:
    o = oyentes[oyente_id]
    franqueza = ["lo calla todo", "lo insinúa", "lo dice con tacto", "lo dice sin rodeos"][o["franqueza"]]
    return (
        f"Eres {o['nombre']}. {o['quien']}\n"
        f"Lo que sabes de Federico: {o['sabe']}\n"
        f"Te gusta: {o['gusta']}\nTe incomoda: {o['le_incomoda']}\n"
        f"Cuando algo no te convence, {franqueza}. {o['habla']}"
    )


def escuchar(proveedor, cfg, sistema: str, oyente_id: str, oyentes: dict, lectura: str, palabras_previas: str, fecha: str) -> dict:
    contenido = [
        {"type": "text", "text": f"<lectura>\n{lectura}\n</lectura>", "cache_control": {"type": "ephemeral"}},
        {"type": "text", "text": f"Es {fecha}, en Granada.\n\n" + ficha(oyente_id, oyentes) + (f"\n\nAntes de leer, Federico os ha dicho: «{palabras_previas}»" if palabras_previas else "")},
    ]
    respuesta = proveedor.estructurado(
        modelo=cfg.modelo["oyente"],
        sistema=sistema,
        contenido=contenido,
        esquema=ESQUEMA_REACCION,
        esfuerzo=cfg.modelo["esfuerzo_oyente"],
        max_tokens=cfg.modelo["max_tokens_oyente"],
        etiqueta=f"oyente:{oyente_id}",
    )
    if respuesta.stop_reason == "refusal" or not respuesta.texto:
        return {"oyente": oyente_id, "reaccion": "(Se queda callado y no dice nada.)", "reparo": "", "pregunta": "", "incomodidad": 0, "_respuesta": respuesta}
    datos = json.loads(respuesta.texto)
    return {"oyente": oyente_id, **datos, "_respuesta": respuesta}
