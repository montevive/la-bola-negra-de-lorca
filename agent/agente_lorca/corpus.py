"""Read-only access to the plays in the corpus: catalog, sections, reading in parts and search."""

import difflib
import json
import re
import statistics
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path

ENCABEZADO = re.compile(r"^(#{1,6}) (.+)$")


def normalizar(texto: str) -> str:
    t = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", " ", t).strip()


def contar_palabras(texto: str) -> int:
    return len(re.findall(r"\w+", texto))


def leer_front_matter(texto: str) -> tuple[dict, str]:
    if not texto.startswith("---\n"):
        return {}, texto
    fin = texto.index("\n---\n", 4)
    meta = {}
    for linea in texto[4:fin].splitlines():
        clave, _, valor = linea.partition(": ")
        meta[clave] = json.loads(valor) if valor else None
    return meta, texto[fin + 5 :].lstrip("\n")


@dataclass
class Seccion:
    titulo: str
    nivel: int
    inicio: int
    fin: int


@dataclass
class Obra:
    id: str
    titulo: str
    tipo: str
    genero: str
    subtitulo: str
    anio: str
    cuerpo: str
    lineas: list[str] = field(repr=False)
    secciones: list[Seccion] = field(repr=False)

    @property
    def palabras(self) -> int:
        return contar_palabras(self.cuerpo)


def _secciones(lineas: list[str]) -> list[Seccion]:
    marcas = [(i, len(m.group(1)), m.group(2).strip()) for i, l in enumerate(lineas) if (m := ENCABEZADO.match(l))]
    secciones = []
    for k, (i, nivel, titulo) in enumerate(marcas):
        fin = next((j for j, n, _ in marcas[k + 1 :] if n <= nivel), len(lineas))
        secciones.append(Seccion(titulo, nivel, i, fin))
    return secciones


def _partes(texto: str, max_palabras: int) -> list[str]:
    parrafos = re.split(r"\n\s*\n", texto.strip())
    partes, actual, cuenta = [], [], 0
    for p in parrafos:
        n = contar_palabras(p)
        if actual and cuenta + n > max_palabras:
            partes.append("\n\n".join(actual))
            actual, cuenta = [], 0
        actual.append(p)
        cuenta += n
    if actual:
        partes.append("\n\n".join(actual))
    return partes or [""]


class ErrorCorpus(Exception):
    pass


class Corpus:
    def __init__(self, carpeta: Path):
        self.obras: dict[str, Obra] = {}
        for archivo in sorted(Path(carpeta).glob("*.md")):
            meta, cuerpo = leer_front_matter(archivo.read_text())
            lineas = cuerpo.splitlines()
            self.obras[archivo.stem] = Obra(
                id=archivo.stem,
                titulo=meta.get("titulo") or archivo.stem,
                tipo=meta.get("tipo") or "",
                genero=meta.get("genero") or "",
                subtitulo=meta.get("subtitulo") or "",
                anio=str(meta.get("anio") or ""),
                cuerpo=cuerpo,
                lineas=lineas,
                secciones=_secciones(lineas),
            )

    def catalogo(self) -> str:
        filas = []
        for o in self.obras.values():
            detalles = " · ".join(x for x in (o.tipo, o.subtitulo, o.anio) if x)
            filas.append(f"- `{o.id}`: *{o.titulo}* ({detalles}; {o.palabras:,} palabras)".replace(",", "."))
        return "\n".join(filas)

    def mediana_dramas(self) -> int:
        palabras = [o.palabras for o in self.obras.values() if o.tipo == "Obra teatral" and o.genero == "Teatro"]
        return int(statistics.median(palabras)) if palabras else 0

    def resolver(self, ref: str) -> Obra:
        ref = ref.strip()
        if ref in self.obras:
            return self.obras[ref]
        clave = normalizar(ref)
        for o in self.obras.values():
            if clave in (normalizar(o.id), normalizar(o.titulo)) or o.id.split("-", 1)[0] == clave:
                return o
        candidatas = [o for o in self.obras.values() if clave and (clave in normalizar(o.titulo) or clave in normalizar(o.id))]
        if len(candidatas) == 1:
            return candidatas[0]
        titulos = {normalizar(o.titulo): o.id for o in self.obras.values()}
        sugerencias = [titulos[t] for t in difflib.get_close_matches(clave, titulos, n=3, cutoff=0.4)]
        sugerencias += [o.id for o in candidatas[:3]]
        raise ErrorCorpus(f"No encuentro la obra «{ref}». Quizá: {', '.join(dict.fromkeys(sugerencias)) or 'consulta el catálogo'}.")

    def indice(self, obra: Obra) -> str:
        filas = [f"*{obra.titulo}* ({obra.palabras:,} palabras). Secciones:".replace(",", ".")]
        for s in obra.secciones:
            palabras = contar_palabras("\n".join(obra.lineas[s.inicio : s.fin]))
            filas.append(f"{'  ' * (s.nivel - 1)}- {s.titulo} ({palabras:,} palabras)".replace(",", "."))
        return "\n".join(filas)

    def leer(self, ref: str, seccion: str, parte: int, max_palabras: int) -> dict:
        obra = self.resolver(ref)
        if not seccion.strip():
            return {"obra": obra.id, "indice": self.indice(obra)}
        if seccion.strip() == "*":
            texto, nombre = obra.cuerpo, "obra completa"
        else:
            s = self._buscar_seccion(obra, seccion)
            texto, nombre = "\n".join(obra.lineas[s.inicio : s.fin]), s.titulo
        partes = _partes(texto, max_palabras)
        parte = max(1, parte)
        if parte > len(partes):
            raise ErrorCorpus(f"La sección «{nombre}» solo tiene {len(partes)} partes.")
        return {
            "obra": obra.id,
            "seccion": nombre,
            "parte": parte,
            "de": len(partes),
            "hay_mas": parte < len(partes),
            "texto": partes[parte - 1],
        }

    def _buscar_seccion(self, obra: Obra, seccion: str) -> Seccion:
        clave = normalizar(seccion)
        exactas = [s for s in obra.secciones if normalizar(s.titulo) == clave]
        parecidas = exactas or [s for s in obra.secciones if clave in normalizar(s.titulo)]
        if not parecidas:
            nombres = ", ".join(dict.fromkeys(s.titulo for s in obra.secciones))
            raise ErrorCorpus(f"No hay una sección «{seccion}» en *{obra.titulo}*. Secciones: {nombres}.")
        return parecidas[0]

    def buscar(self, consulta: str, modo: str, obras: list[str], max_resultados: int) -> dict:
        destino = [self.resolver(o) for o in obras] if obras else list(self.obras.values())
        if modo == "regex":
            try:
                patron = re.compile(consulta, re.IGNORECASE)
            except re.error as e:
                raise ErrorCorpus(f"La expresión «{consulta}» no es válida: {e}.")
            coincide = lambda p: patron.search(p) is not None
        else:
            terminos = normalizar(consulta).split()
            if not terminos:
                raise ErrorCorpus("La búsqueda está vacía.")
            coincide = lambda p: all(t in normalizar(p).split() for t in terminos)
        resultados, total = [], 0
        for obra in destino:
            seccion_actual = ""
            for parrafo in re.split(r"\n\s*\n", obra.cuerpo):
                if m := ENCABEZADO.match(parrafo.strip()):
                    seccion_actual = m.group(2)
                    continue
                if coincide(parrafo):
                    total += 1
                    if len(resultados) < max_resultados:
                        resultados.append({"obra": obra.id, "seccion": seccion_actual, "fragmento": parrafo.strip()[:400]})
        return {"total": total, "mostrados": len(resultados), "resultados": resultados}
