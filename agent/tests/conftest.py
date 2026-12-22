import json
from datetime import date
from pathlib import Path

import pytest

from agente_lorca.config import Config
from agente_lorca.contexto import ContextoDia

FRAGMENTO = """---
titulo: "La bola negra"
tipo: "Teatro inconcluso"
genero: "Teatro"
---

# La bola negra

*Drama de costumbres actuales*

Personajes

CARLOS (20 años)

LA HERMANA

EL PADRE DE CARLOS

## Acto primero

*Gabinete de familia burguesa. Aparece Carlos sentado en un diván.*

HERMANA. *(Entrando.)* ¿No ibas a salir?

CARLOS. No.
"""

BODAS = """---
titulo: "Bodas de sangre"
tipo: "Obra teatral"
genero: "Teatro"
subtitulo: "Tragedia en tres actos"
anio: "1933"
---

# Bodas de sangre

## Personajes

LA MADRE

EL NOVIO

## Acto primero

#### CUADRO PRIMERO

*Habitación pintada de amarillo.*

NOVIO. *(Entrando.)* Madre.

MADRE. ¿Qué?

NOVIO. Me voy a la viña con la navaja.

MADRE. La navaja, la navaja, malditas sean todas.

## Acto segundo

LEÑADOR 1.º Hay que seguir el camino de la sangre.

LEÑADOR 2.º La sangre tira, y quien la sigue llega antes del alba.
"""

TITERES = """---
titulo: "Los títeres de Cachiporra"
tipo: "Obra teatral"
genero: "Teatro"
---

# Los títeres de Cachiporra

## Cuadro primero

ROSITA. Una, dos, tres, cuatro puntadas.

COCOLICHE. Rosita no sale. Tiene miedo a la luna.
"""

PERFIL = """# Federico García Lorca: perfil y estilo de escritura

Perfil basado en la biografía de Ian Gibson.

| | |
|---|---|
| **Muerte** | Asesinado en Víznar en 1936 [Gibson 35] |
| **Poesía** | *Poeta en Nueva York* (1929-1930, póstumo) |

Los poemas gallegos los escribió con Ernesto Pérez Guerra [Gibson 27].

**Los últimos años (1935-1936).** Termina *Bernarda Alba*. Firma manifiestos antifascistas. El 13 de julio decide volver: "estos campos se van a llenar de muertos".

## 6. Lorca y *La bola negra*

Gibson no sabe si la terminó.

## 7. Claves para escribir a la manera de Lorca

Un resumen práctico de lo anterior, útil si se quiere escribir un texto en su estilo:

1. Parte de algo real.
"""


@pytest.fixture
def datos(tmp_path, monkeypatch) -> Path:
    teatro = tmp_path / "obras" / "teatro-completo"
    teatro.mkdir(parents=True)
    (teatro / "34-la-bola-negra.md").write_text(FRAGMENTO)
    (teatro / "14-bodas-de-sangre.md").write_text(BODAS)
    (teatro / "01-los-titeres-de-cachiporra.md").write_text(TITERES)
    analisis = tmp_path / "analisis"
    analisis.mkdir()
    (analisis / "perfil-federico-garcia-lorca.md").write_text(PERFIL)
    (analisis / "perfil-ucronico.md").write_text("# Federico García Lorca\n\nLo que sabes de tu oficio.\n")
    monkeypatch.setenv("LORCA_DATOS", str(tmp_path))
    return tmp_path


@pytest.fixture
def cfg(datos) -> Config:
    return Config.cargar({
        "cupos.trabajo": 5000, "cupos.racha": 5000, "cupos.visitas": 5000, "cupos.abatimiento": 5000, "cupos.calor": 5000, "cupos.frio": 5000,
        "limites.max_palabras_leer_obra": 20,
    })


@pytest.fixture
def ctx() -> ContextoDia:
    return ContextoDia(dia=1, fecha=date(1936, 7, 14), circunstancias={"lugar": "Huerta de San Vicente"}, cupo=1000,
                       escritorio=True, ultimo_dia=False, max_lecturas=2, presentes=["padre", "madre"])


def escribir_guion(carpeta: Path, dias: dict[int, list]) -> Path:
    carpeta.mkdir(parents=True, exist_ok=True)
    for n, respuestas in dias.items():
        (carpeta / f"dia_{n:03d}.json").write_text(json.dumps({"respuestas": respuestas}, ensure_ascii=False))
    return carpeta


def uso(nombre: str, entrada: dict, id_: str | None = None) -> dict:
    return {"type": "tool_use", "id": id_ or f"t-{nombre}-{abs(hash(json.dumps(entrada, sort_keys=True))) % 10**8}", "name": nombre, "input": entrada}


def respuesta(*bloques, stop_reason: str = "tool_use") -> dict:
    return {"contenido": list(bloques), "stop_reason": stop_reason}
