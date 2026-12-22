"""Cast: the voice, color and figure of each character (reparto.yaml)."""

import re
from dataclasses import dataclass, field
from pathlib import Path

TIPOS_DE_VOZ = ("element", "preset", "referencia")   # referencia: media_id of a sample that Seed Audio imitates in each line


@dataclass
class Personaje:
    nombre: str
    voz: dict | None = None            # {"tipo": "element" | "preset" | "referencia", "id": "…"}
    color: str = "#9a9a9a"
    estatura: float = 1.72
    figura: str = "normal"             # normal | corpulento (stout) | encorvado (stooped)
    falda: bool = False
    alias: list = field(default_factory=list)
    coro: list = field(default_factory=list)
    descripcion: str = ""
    modelo: str | None = None          # personas/<clave>.blend: modeled character instead of the mannequin (with --personas)


def clave(nombre: str) -> str:
    return " ".join(nombre.split()).casefold()


class Reparto:
    def __init__(self, personajes: dict):
        self.personajes = personajes
        self._indice = {clave(n): p for p in personajes.values() for n in [p.nombre, *p.alias]}

    def buscar(self, nombre: str) -> Personaje | None:
        return self._indice.get(clave(nombre))

    def cuerpos(self, p: Personaje) -> list:
        """Who is seen when p speaks: p or, for a chorus, its members."""
        return [self.personajes[m] for m in p.coro] if p.coro else [p]


def afirmativo(valor) -> bool:
    return valor is True or str(valor).casefold() in {"sí", "si", "true", "yes"}


def cargar(ruta: Path) -> Reparto:
    import yaml   # here and not at the top: Blender imports this module and does not ship yaml

    datos = yaml.safe_load(ruta.read_text(encoding="utf-8")) or {}
    personajes = {}
    for nombre, d in datos.items():
        d = d or {}
        if re.search(r"\d$", nombre):
            raise ValueError(f"{ruta.name}: «{nombre}»: un nombre no puede acabar en número (choca con la duración "
                             "de las acciones); usa ordinales: «Socio primero»")
        if d.get("voz") and d["voz"].get("tipo") not in TIPOS_DE_VOZ:
            raise ValueError(f"{ruta.name}: «{nombre}»: tipo de voz «{d['voz'].get('tipo')}» desconocido "
                             f"(vale {', '.join(TIPOS_DE_VOZ)})")
        if d.get("modelo") and not str(d["modelo"]).endswith(".blend"):
            raise ValueError(f"{ruta.name}: «{nombre}»: el modelo «{d['modelo']}» tiene que ser un .blend")
        personajes[nombre] = Personaje(nombre, d.get("voz"), d.get("color", "#9a9a9a"), float(d.get("estatura", 1.72)),
                                       d.get("figura", "normal"), afirmativo(d.get("falda", False)),
                                       list(d.get("alias", [])), list(d.get("coro", [])), d.get("descripcion", ""),
                                       modelo=d.get("modelo"))
    for p in personajes.values():
        for miembro in p.coro:
            if miembro not in personajes:
                raise ValueError(f"{ruta.name}: el coro de «{p.nombre}» nombra a «{miembro}», que no está en el reparto")
    return Reparto(personajes)
