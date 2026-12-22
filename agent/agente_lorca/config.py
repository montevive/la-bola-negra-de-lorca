import json
import os
import tomllib
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

RAIZ_REPO = Path(__file__).resolve().parent.parent
CONFIG_DIR = RAIZ_REPO / "config"
PLANTILLAS_DIR = Path(__file__).resolve().parent / "plantillas"


def datos() -> Path:
    return Path(os.environ.get("LORCA_DATOS", RAIZ_REPO))


def leer_toml(nombre: str) -> dict:
    return tomllib.loads((CONFIG_DIR / nombre).read_text())


@dataclass
class Config:
    modelo: dict
    limites: dict
    simulacion: dict
    cupos: dict
    condiciones: dict
    markov: dict
    rutas: dict = field(default_factory=dict)

    @classmethod
    def cargar(cls, ajustes: dict | None = None) -> "Config":
        base = leer_toml("agente.toml")
        for clave, valor in (ajustes or {}).items():
            seccion, _, nombre = clave.partition(".")
            if valor is not None:
                base[seccion][nombre] = valor
        raiz = datos()
        base["rutas"] = {
            "datos": str(raiz),
            "teatro": str(raiz / "obras" / "teatro-completo"),
            "perfil": str(raiz / "analisis" / "perfil-federico-garcia-lorca.md"),
            "perfil_ucronico": str(raiz / "analisis" / "perfil-ucronico.md"),
            "fragmento": str(raiz / "obras" / "teatro-completo" / "34-la-bola-negra.md"),
            "ejecuciones": str(raiz / "ejecuciones"),
        }
        return cls(**base)

    @property
    def fecha_inicio(self) -> date:
        return self.simulacion["fecha_inicio"]

    def a_json(self) -> str:
        datos_json = {k: v for k, v in self.__dict__.items()}
        return json.dumps(datos_json, ensure_ascii=False, indent=1, default=str)

    @classmethod
    def desde_json(cls, texto: str) -> "Config":
        d = json.loads(texto)
        d["simulacion"]["fecha_inicio"] = date.fromisoformat(d["simulacion"]["fecha_inicio"])
        return cls(**d)
