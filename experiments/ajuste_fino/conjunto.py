"""Training and evaluation sets: continuous text of each work, and pairs of prompt and original text."""

import json
import re
from pathlib import Path

from ajuste_fino.encargos import SISTEMA
from ajuste_fino.seleccion import Pieza
from ajuste_fino.trozos import poemas, ventanas

MAX_PALABRAS_PASAJE = 400
# Gemma 4 instruct predicts raw text very badly (perplexity in the hundreds of thousands) and much better
# inside its chat format, so continuous text also goes in as a turn: the user gives the first half and the
# second half is learned.
SISTEMA_CONTINUAR = ("Eres Federico García Lorca en el verano de 1936, en la Huerta de San Vicente. "
                     "Continúas tus propios textos con tu voz, sin comentarios.")

# Prompts that ask for meter or rhyme. The first LoRA lost the base model's craft (89% octosyllables → 32%),
# so the second one sees them twice.
MEDIDO = re.compile(r"(?:tetra|penta|hexa|hepta|octo|enea|deca|endeca)s[ií]lab|alejandrin|asonan|consonan|romance|"
                    r"redondilla|cuarteta|copla|soneto|d[ée]cima|seguidilla|terceto|cuarteto|pareado", re.I)


def es_medido(encargo: str) -> bool:
    return bool(MEDIDO.search(encargo))


def continuacion(texto: str) -> tuple[str, str] | None:
    for separador in ("\n\n", "\n"):
        partes = texto.split(separador)
        if len(partes) > 1:
            mitad = len(partes) // 2
            return separador.join(partes[:mitad]), separador.join(partes[mitad:])
    return None


def unidades(piezas: list[Pieza]) -> list[dict]:
    salida = []
    for p in piezas:
        if p.genero == "Poesía":
            trozos, clase = poemas(p.texto), "poema"
        elif p.genero == "Teatro":
            trozos, clase = ventanas(p.texto, MAX_PALABRAS_PASAJE), "pasaje"
        else:
            continue
        for n, texto in enumerate(trozos, 1):
            salida.append({"id": f"{p.id}#{n}", "obra": p.titulo, "genero": p.genero, "clase": clase, "texto": texto, "reservada": p.reservada})
    return salida


def registros(piezas: list[Pieza], unidades: list[dict], encargos: dict[str, str], max_palabras: int = 1200,
              generos_continuar: set[str] | None = None, peso_medido: int = 1) -> tuple[list[dict], list[dict]]:
    """generos_continuar limits continuous text to those genres (None: all); peso_medido repeats the metered-verse
    prompts in training."""
    entrenamiento, evaluacion = [], []
    for p in piezas:
        if generos_continuar is not None and p.genero not in generos_continuar:
            continue
        destino = evaluacion if p.reservada else entrenamiento
        for v in ventanas(p.texto, max_palabras):
            if partes := continuacion(v):
                destino.append({"tipo": "encargo", "sistema": SISTEMA_CONTINUAR,
                                "encargo": f"Continúa este texto tuyo:\n\n{partes[0]}", "respuesta": partes[1]})
    for u in unidades:
        if u["id"] in encargos:
            registro = {"tipo": "encargo", "sistema": SISTEMA, "encargo": encargos[u["id"]], "respuesta": u["texto"]}
            if u["reservada"]:
                evaluacion.append(registro)
            else:
                entrenamiento.extend([registro] * (peso_medido if es_medido(registro["encargo"]) else 1))
    return entrenamiento, evaluacion


def enmascarar(prompt_ids: list[int], respuesta_ids: list[int]) -> tuple[list[int], list[int]]:
    if not respuesta_ids:
        raise ValueError("Respuesta vacía: no hay nada que aprender")
    return prompt_ids + respuesta_ids, [-100] * len(prompt_ids) + list(respuesta_ids)


def escribir_jsonl(ruta: Path, filas: list[dict]) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text("".join(json.dumps(f, ensure_ascii=False) + "\n" for f in filas))


def leer_jsonl(ruta: Path) -> list[dict]:
    return [json.loads(l) for l in ruta.read_text().splitlines() if l.strip()]
