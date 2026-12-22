"""Parser for the shot list of one scene: the text of the play with the staging interleaved.

The grammar is in the code below; film/animatic/README.md explains an example.
"""

import re
from dataclasses import dataclass
from pathlib import Path

from vocabulario import MATICES, VERBOS


class ErrorEscaleta(Exception):
    def __init__(self, linea: int, mensaje: str, archivo: str = "escaleta"):
        self.linea, self.mensaje, self.archivo = linea, mensaje, archivo
        super().__init__(f"{archivo}:{linea}: {mensaje}")


@dataclass
class Accion:
    verbo: str
    args: dict
    duracion: float | None
    linea: int


@dataclass
class Cadena:
    persona: str
    acciones: list
    desfase: float
    linea: int


@dataclass
class Corte:
    n: int
    camara: str
    linea: int


@dataclass
class Replica:
    nombre: str
    texto: str
    matices: dict
    linea: int
    cadena: Cadena | None = None


@dataclass
class Silencio:
    segundos: float
    linea: int


@dataclass
class Bloque:
    cadena: Cadena
    simultanea: bool
    linea: int


@dataclass
class Efecto:
    nombre: str
    desfase: float
    vol: float
    linea: int


@dataclass
class Atrezo:
    estado: str
    desfase: float
    linea: int
    ancla: tuple | None = None        # (person, verb): starts with that person's next action of this kind


@dataclass
class Inicial:
    sujeto: str
    estado: str        # de-pie | sentado | fuera (characters: standing, seated, outside); `en | con` (objects: at, with)
    lugar: str
    linea: int


@dataclass
class Escaleta:
    cuadro: str
    titulo: str
    decorado: str
    luz: str | None
    pausa: float
    inicial: list
    pasos: list
    archivo: str = "escaleta"


NUM = r"\d+(?:[.,]\d+)?"
RE_CORTE = re.compile(r"^\[P(\d+)\s+([^\]\s]+)\]$")
RE_SILENCIO = re.compile(rf"^~\s*({NUM})$")
RE_ATREZO = re.compile(rf"^%\s*atrezo\s+(\S+)(?:\s+\+({NUM})|\s+al\s+(.+?)\s+(\S+))?$")
RE_EFECTO = re.compile(rf"^♪\s*(\S+)(?:\s+\+({NUM}))?(?:\s+vol\s+(-?{NUM}))?$")
RE_REPLICA = re.compile(r"^([A-ZÁÉÍÓÚÑÜ][A-ZÁÉÍÓÚÑÜ ]*?)\.\s+(.*)$")
RE_CADENA = re.compile(rf"^(?:\+({NUM})\s+)?([^:]+?):\s*(.+)$")
RE_INICIAL = re.compile(r"^(.+?)\s+(de-pie|sentado|fuera|en|con)\s+(.+)$")
RE_MATICES = re.compile(r"^\{([^}]*)\}\s*")


def numero(texto: str) -> float:
    return float(texto.replace(",", "."))


def cuadro_de(ruta: Path) -> str:
    """«I-2-despacho.txt» → «I-2»; «II-casino.txt» → «II»."""
    m = re.match(r"^(I{1,3}(?:-\d)?)-", ruta.name)
    if not m:
        raise ValueError(f"{ruta.name}: el nombre tiene que empezar por el cuadro (I-1, II, III-2…)")
    return m.group(1)


def leer_accion(texto: str, linea: int, archivo: str) -> Accion:
    partes = texto.split()
    if not partes:
        raise ErrorEscaleta(linea, "acción vacía", archivo)
    verbo, resto = partes[0], partes[1:]
    if verbo not in VERBOS:
        raise ErrorEscaleta(linea, f"verbo desconocido: «{verbo}»", archivo)
    duracion = None
    if resto and re.fullmatch(NUM, resto[-1]):
        duracion = numero(resto.pop())
    tipos = VERBOS[verbo]["args"]
    args: dict = {}
    if verbo == "andar" and "por" in resto:
        i = resto.index("por")
        if i + 1 >= len(resto):
            raise ErrorEscaleta(linea, "«andar … por» sin marca", archivo)
        args["por"] = resto[i + 1]
        resto = resto[:i] + resto[i + 2:]
    if verbo == "mover" and "con" in resto:
        i = resto.index("con")
        if i + 1 >= len(resto):
            raise ErrorEscaleta(linea, "«mover … con» sin persona", archivo)
        args["con"] = " ".join(resto[i + 1:])
        resto = resto[:i]
    if tipos == ["objeto", "objetivo"]:               # «dar carta José Manuel»: the person's name may contain spaces
        if len(resto) < 2:
            raise ErrorEscaleta(linea, f"«{verbo}» lleva objeto y persona", archivo)
        args.update({"objeto": resto[0], "objetivo": " ".join(resto[1:])})
        resto, tipos = [], []
    if tipos == ["objetivo"]:
        if not resto:
            raise ErrorEscaleta(linea, f"«{verbo}» necesita a quién o a qué", archivo)
        args["objetivo"] = " ".join(resto)
    else:
        if len(resto) != len(tipos):
            raise ErrorEscaleta(linea, f"«{verbo}» lleva {len(tipos)} argumento(s): {' '.join(tipos) or 'ninguno'}", archivo)
        args.update(zip(tipos, resto))
    if VERBOS[verbo].get("pide_segundos") and duracion is None:
        raise ErrorEscaleta(linea, f"«{verbo}» necesita los segundos", archivo)
    return Accion(verbo, args, duracion, linea)


def leer_cadena(texto: str, linea: int, archivo: str) -> Cadena:
    m = RE_CADENA.match(texto.strip())
    if not m:
        raise ErrorEscaleta(linea, "se esperaba «Persona: acción; acción»", archivo)
    desfase = numero(m.group(1)) if m.group(1) else 0.0
    acciones = [leer_accion(a.strip(), linea, archivo) for a in m.group(3).split(";") if a.strip()]
    return Cadena(m.group(2).strip(), acciones, desfase, linea)


def leer_matices(texto: str, linea: int, archivo: str) -> tuple:
    m = RE_MATICES.match(texto)
    if not m:
        return {}, texto
    matices: dict = {}
    for parte in (p.strip() for p in m.group(1).split(",") if p.strip()):
        clave, *valor = parte.split()
        if clave not in MATICES:
            raise ErrorEscaleta(linea, f"matiz desconocido: «{clave}»", archivo)
        if clave == "toma":
            if len(valor) != 1 or not valor[0].isdigit():
                raise ErrorEscaleta(linea, "«toma» lleva un número", archivo)
            matices["toma"] = int(valor[0])
        else:
            matices[clave] = True
    return matices, texto[m.end():]


def leer_cabecera(texto: str, linea: int, archivo: str) -> tuple:
    cuerpo = texto[1:].strip()
    i = cuerpo.find("decorado:")
    if i < 0:
        raise ErrorEscaleta(linea, "la cabecera necesita «decorado: <nombre>»", archivo)
    claves = dict(re.findall(r"(\w+):\s*(\S+)", cuerpo[i:]))
    desconocidas = set(claves) - {"decorado", "luz", "pausa"}
    if desconocidas:
        raise ErrorEscaleta(linea, f"clave desconocida en la cabecera: {', '.join(sorted(desconocidas))}", archivo)
    return cuerpo[:i].strip(), claves["decorado"], claves.get("luz"), numero(claves.get("pausa", "0.4"))


def leer_inicial(texto: str, linea: int, archivo: str) -> list:
    elementos = []
    for parte in (p.strip() for p in texto[1:].split("·") if p.strip()):
        m = RE_INICIAL.match(parte)
        if not m:
            raise ErrorEscaleta(linea, f"no entiendo «{parte}»: se esperaba «Persona de-pie|sentado|fuera <marca>» "
                                       "u «objeto en <marca>» u «objeto con <Persona>»", archivo)
        elementos.append(Inicial(m.group(1).strip(), m.group(2), m.group(3).strip(), linea))
    return elementos


def leer_paso(s: str, n: int, archivo: str):
    if s.startswith("["):
        m = RE_CORTE.match(s)
        if not m:
            raise ErrorEscaleta(n, "corte mal escrito: se esperaba «[P<n> <cámara>]»", archivo)
        return Corte(int(m.group(1)), m.group(2), n)
    if s.startswith("~"):
        m = RE_SILENCIO.match(s)
        if not m:
            raise ErrorEscaleta(n, "silencio mal escrito: se esperaba «~ <segundos>»", archivo)
        return Silencio(numero(m.group(1)), n)
    if s.startswith("♪"):
        m = RE_EFECTO.match(s)
        if not m:
            raise ErrorEscaleta(n, "efecto mal escrito: se esperaba «♪ <nombre> [+s] [vol <dB>]»", archivo)
        return Efecto(m.group(1), numero(m.group(2) or "0"), numero(m.group(3) or "0"), n)
    if s.startswith("%"):
        m = RE_ATREZO.match(s)
        if not m:
            raise ErrorEscaleta(n, "atrezo mal escrito: se esperaba «% atrezo <estado> [+s | al <Persona> <verbo>]»", archivo)
        return Atrezo(m.group(1), numero(m.group(2) or "0"), n, (m.group(3).strip(), m.group(4)) if m.group(3) else None)
    if s[0] in ">&":
        return Bloque(leer_cadena(s[1:], n, archivo), s[0] == "&", n)
    m = RE_REPLICA.match(s)
    if not m:
        raise ErrorEscaleta(n, f"línea que no entiendo: «{s[:40]}»", archivo)
    partes = re.split(r"\s+>\s+", m.group(2), maxsplit=1)
    matices, texto = leer_matices(partes[0].strip(), n, archivo)
    cadena = leer_cadena(partes[1], n, archivo) if len(partes) > 1 else None
    return Replica(" ".join(m.group(1).split()), texto.strip(), matices, n, cadena)


def leer(texto: str, archivo: str = "escaleta", cuadro: str = "") -> Escaleta:
    cabecera = inicial = None
    pasos: list = []
    n = 0
    for n, bruta in enumerate(texto.splitlines(), start=1):
        s = bruta.replace("\t", " ").strip()
        if not s or s.startswith("#"):
            continue
        if cabecera is None:
            if not s.startswith("="):
                raise ErrorEscaleta(n, "la escaleta empieza con la cabecera «= título  decorado: nombre»", archivo)
            cabecera = leer_cabecera(s, n, archivo)
        elif inicial is None:
            if not s.startswith("@"):
                raise ErrorEscaleta(n, "tras la cabecera va el estado inicial «@ …»", archivo)
            inicial = leer_inicial(s, n, archivo)
        else:
            if not pasos and not s.startswith("["):
                raise ErrorEscaleta(n, "el primer paso tiene que ser un corte «[P1 cámara]»", archivo)
            pasos.append(leer_paso(s, n, archivo))
    if cabecera is None or inicial is None:
        raise ErrorEscaleta(n, "escaleta incompleta: falta la cabecera o el estado inicial", archivo)
    if not pasos:
        raise ErrorEscaleta(n, "la escaleta no tiene pasos", archivo)
    titulo, decorado, luz, pausa = cabecera
    return Escaleta(cuadro, titulo, decorado, luz, pausa, inicial, pasos, archivo)


def leer_archivo(ruta: Path) -> Escaleta:
    return leer(ruta.read_text(encoding="utf-8"), archivo=ruta.name, cuadro=cuadro_de(ruta))
