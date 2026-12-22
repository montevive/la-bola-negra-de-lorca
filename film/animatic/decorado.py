"""What the shot list can name in a set (marks, cameras, objects and lights) and where no one can walk
(decorados/<nombre>.json)."""

import json
import math
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class Marca:
    nombre: str
    pos: tuple
    angulo: float                 # radians; someone arriving at the mark faces its local −Y
    asiento: float | None = None  # seat height, if it is for sitting
    puerta: bool = False

    def frente(self) -> tuple:
        return (math.sin(self.angulo), -math.cos(self.angulo))


@dataclass
class Decorado:
    nombre: str
    marcas: dict
    camaras: dict
    objetos: dict                 # name -> {"pos": [x, y, z], "movil": bool}
    luces: list
    obstaculos: list = field(default_factory=list)   # floor footprints of furniture and walls: [[x, y], …]
    atrezo: list = field(default_factory=list)       # prop states ("% atrezo <estado>" in the shot list)

    def lugar(self, nombre: str) -> tuple | None:
        if nombre in self.marcas:
            return self.marcas[nombre].pos
        if nombre in self.objetos:
            return tuple(self.objetos[nombre]["pos"])
        return None


def cargar(ruta: Path) -> Decorado:
    d = json.loads(ruta.read_text(encoding="utf-8"))
    marcas = {n: Marca(n, tuple(m["pos"]), m["angulo"], m.get("asiento"), bool(m.get("puerta", False)))
              for n, m in d["marcas"].items()}
    return Decorado(d["nombre"], marcas, d["camaras"], d["objetos"], d["luces"],
                    [o["poligono"] for o in d.get("obstaculos", [])], d.get("atrezo", []))
