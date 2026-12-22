"""The manuscript of the play: pieces (`escena` or `cuadro`) with all their versions, the live plan and the readings."""

import difflib
import json
import os
import re
from dataclasses import asdict, dataclass, field
from pathlib import Path

from agente_lorca.corpus import contar_palabras, leer_front_matter, normalizar

ORIGEN_1936 = "manuscrito-1936"
ID_VALIDO = re.compile(r"^[a-z0-9][a-z0-9-]{1,40}$")
REPLICA = re.compile(r"^([A-ZÁÉÍÓÚÜÑ][A-ZÁÉÍÓÚÜÑ0-9 .,ºª-]*?)\.\s", re.M)
ORDINALES = ["primero", "segundo", "tercero", "cuarto", "quinto", "sexto", "séptimo", "octavo", "noveno", "décimo"]
CAMPOS_PLAN = ["titulo_trabajo", "subtitulo", "titulo_decidido", "argumento", "estructura", "personajes", "motivo"]


class ErrorManuscrito(Exception):
    pass


def escribir_atomico(ruta: Path, texto: str) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    temporal = ruta.with_suffix(ruta.suffix + ".tmp")
    temporal.write_text(texto)
    os.replace(temporal, ruta)


def cambio(antes: str, despues: str) -> float:
    if antes == despues:
        return 0.0
    return round(1 - difflib.SequenceMatcher(None, antes.split(), despues.split(), autojunk=False).ratio(), 4)


@dataclass
class Version:
    n: int
    dia: int
    seq: int
    palabras: int
    cambio: float
    clase: str
    nota: str


@dataclass
class Pieza:
    id: str
    acto: int
    cuadro: int
    orden: int
    titulo: str
    estado: str = "activa"
    origen: str = "nueva"
    versiones: list[Version] = field(default_factory=list)

    @property
    def version(self) -> int:
        return self.versiones[-1].n


class Manuscrito:
    def __init__(self, carpeta: Path, limites: dict, fragmento_intocable: bool = True):
        self.carpeta = Path(carpeta)
        self.dir = self.carpeta / "manuscrito"
        self.dir_plan = self.carpeta / "plan"
        self.limites = limites
        self.fragmento_intocable = fragmento_intocable
        self.ruta_indice = self.dir / "indice.json"
        self.seq = 0
        self.piezas: dict[str, Pieza] = {}
        self.lecturas: list[dict] = []
        self.planes: list[dict] = []
        if self.ruta_indice.exists():
            self._cargar()

    def _cargar(self) -> None:
        datos = json.loads(self.ruta_indice.read_text())
        self.seq = datos["seq"]
        self.lecturas = datos["lecturas"]
        self.planes = datos["planes"]
        self.piezas = {}
        for p in datos["piezas"]:
            versiones = [Version(**v) for v in p.pop("versiones")]
            self.piezas[p["id"]] = Pieza(**p, versiones=versiones)

    def guardar(self) -> None:
        datos = {
            "seq": self.seq,
            "piezas": [asdict(p) for p in self.piezas.values()],
            "lecturas": self.lecturas,
            "planes": self.planes,
        }
        escribir_atomico(self.ruta_indice, json.dumps(datos, ensure_ascii=False, indent=1))

    def _ruta(self, pid: str, n: int) -> Path:
        return self.dir / pid / f"v{n:03d}.md"

    def texto(self, pid: str, n: int | None = None) -> str:
        pieza = self.pieza(pid)
        return self._ruta(pid, n or pieza.version).read_text()

    def pieza(self, pid: str) -> Pieza:
        if pid not in self.piezas:
            disponibles = ", ".join(self.piezas) or "ninguna"
            raise ErrorManuscrito(f"No hay ninguna pieza «{pid}» en el manuscrito. Piezas: {disponibles}.")
        return self.piezas[pid]

    def activas(self) -> list[Pieza]:
        return sorted((p for p in self.piezas.values() if p.estado == "activa"), key=lambda p: (p.acto, p.cuadro, p.orden))

    def _nueva_version(self, pieza: Pieza, texto: str, dia: int, clase: str, nota: str, antes: str = "") -> Version:
        self.seq += 1
        n = (pieza.version + 1) if pieza.versiones else 1
        v = Version(n=n, dia=dia, seq=self.seq, palabras=contar_palabras(texto), cambio=cambio(antes, texto) if antes else 1.0, clase=clase, nota=nota)
        escribir_atomico(self._ruta(pieza.id, n), texto)
        pieza.versiones.append(v)
        return v

    def sembrar(self, ruta_fragmento: Path) -> None:
        _, cuerpo = leer_front_matter(Path(ruta_fragmento).read_text())
        personajes = re.search(r"^(?:## )?Personajes\n(.*?)^## Acto primero", cuerpo, re.M | re.S)
        acto = re.search(r"^## Acto primero\n(.*)$", cuerpo, re.M | re.S)
        if not personajes or not acto:
            raise ErrorManuscrito(f"No reconozco el fragmento en {ruta_fragmento}.")
        semillas = [
            Pieza("personajes", 0, 0, 0, "Personajes", origen=ORIGEN_1936),
            Pieza("a1-gabinete", 1, 1, 10, "Gabinete de familia burguesa", origen=ORIGEN_1936),
        ]
        for pieza, texto in zip(semillas, (personajes.group(1), acto.group(1))):
            self.piezas[pieza.id] = pieza
            self._nueva_version(pieza, texto.strip() + "\n", dia=0, clase="inicial", nota="Las cuartillas de 1935-1936")
        self.guardar()

    def _comprobar_formato(self, texto: str) -> list[str]:
        if any(re.match(r"^#{1,6} ", l) for l in texto.splitlines()):
            raise ErrorManuscrito("El texto de una pieza no lleva encabezados con #: los actos y cuadros los pone el manuscrito al ordenarlo.")
        if contar_palabras(texto) > self.limites["max_palabras_pieza"]:
            raise ErrorManuscrito(f"Una pieza no puede pasar de {self.limites['max_palabras_pieza']} palabras: divídela en varias.")
        conocidos = self._personajes_conocidos()
        avisos = []
        for nombre in dict.fromkeys(m.group(1).strip() for m in REPLICA.finditer(texto)):
            if conocidos and normalizar(nombre) not in conocidos:
                avisos.append(f"«{nombre}» habla pero no está en la lista de personajes ni en el plan.")
        return avisos

    def _personajes_conocidos(self) -> set[str]:
        fuentes = [self.texto("personajes")] if "personajes" in self.piezas else []
        if plan := self.plan_actual():
            fuentes.append(plan["personajes"])
        nombres = set()
        for fuente in fuentes:
            for linea in fuente.splitlines():
                cabeza = re.split(r"[,(]", linea)[0].strip()
                if cabeza and cabeza.upper() == cabeza:
                    nombres.add(normalizar(cabeza))
                    nombres.update(normalizar(p) for p in re.findall(r"[A-ZÁÉÍÓÚÜÑ]{3,}", cabeza))
        return nombres

    def _comprobar_fragmento(self, pieza: Pieza, nuevo: str) -> None:
        if not (self.fragmento_intocable and pieza.origen == ORIGEN_1936):
            return
        original = self.texto(pieza.id, 1).rstrip()
        if pieza.acto == 0:
            restantes = iter(p.strip() for p in re.split(r"\n\s*\n", nuevo))
            if not all(any(p == q for q in restantes) for p in (x.strip() for x in re.split(r"\n\s*\n", original))):
                raise ErrorManuscrito("Los personajes que ya tenías escritos se quedan, en su orden y tal como están: puedes añadir otros donde quieras, pero no cambiarlos ni quitarlos.")
        elif not nuevo.startswith(original):
            raise ErrorManuscrito("Las cuartillas que ya tenías escritas se quedan como están: puedes seguirlas y añadir, pero no tocarlas.")

    def escribir(self, pid: str, acto: int, cuadro: int, orden: int, titulo: str, texto: str, nota: str, ctx) -> dict:
        ctx.exigir_escritorio()
        if not ID_VALIDO.match(pid):
            raise ErrorManuscrito("El identificador de la pieza debe ir en minúsculas, sin espacios ni acentos, por ejemplo «a2-casino».")
        texto = texto.strip() + "\n"
        avisos = self._comprobar_formato(texto)
        pieza = self.piezas.get(pid)
        antes = ""
        if pieza:
            if pieza.estado != "activa":
                raise ErrorManuscrito(f"La pieza «{pid}» está archivada: restáurala antes de escribir en ella.")
            if any(v.dia == ctx.dia and v.clase == "escritura" for v in pieza.versiones):
                raise ErrorManuscrito("Esta pieza ya la has escrito entera hoy. Para retocarla, cambia solo lo necesario con revisar_pieza.")
            self._comprobar_fragmento(pieza, texto)
            antes = self.texto(pid)
        nuevas = max(0, contar_palabras(texto) - contar_palabras(antes))
        ctx.gastar_palabras(nuevas)
        if not pieza:
            pieza = Pieza(pid, acto, cuadro, orden, titulo)
            self.piezas[pid] = pieza
        else:
            pieza.acto, pieza.cuadro, pieza.orden, pieza.titulo = acto, cuadro, orden, titulo
        v = self._nueva_version(pieza, texto, ctx.dia, "escritura", nota, antes)
        self.guardar()
        return {"pieza": pid, "version": v.n, "palabras": v.palabras, "cambio_pct": round(v.cambio * 100, 1), "palabras_nuevas_hoy": ctx.palabras_hoy, "avisos": avisos}

    def revisar(self, pid: str, cambios: list[dict], nota: str, ctx) -> dict:
        pieza = self.pieza(pid)
        if pieza.estado != "activa":
            raise ErrorManuscrito(f"La pieza «{pid}» está archivada: restáurala antes de revisarla.")
        if not cambios:
            raise ErrorManuscrito("No has indicado ningún cambio.")
        antes = self.texto(pid)
        nuevo = antes
        for i, c in enumerate(cambios, start=1):
            veces = nuevo.count(c["buscar"])
            if veces != 1 or not c["buscar"]:
                problema = "no aparece" if veces == 0 else f"aparece {veces} veces"
                raise ErrorManuscrito(f"Cambio {i}: el texto a buscar {problema} en la versión actual; no he tocado nada. Copia un trozo exacto y único.")
            nuevo = nuevo.replace(c["buscar"], c["reemplazar"], 1)
        self._comprobar_fragmento(pieza, nuevo)
        avisos = self._comprobar_formato(nuevo)
        ctx.gastar_palabras(max(0, contar_palabras(nuevo) - contar_palabras(antes)))
        v = self._nueva_version(pieza, nuevo, ctx.dia, "revision", nota, antes)
        self.guardar()
        return {"pieza": pid, "version": v.n, "palabras": v.palabras, "cambio_pct": round(v.cambio * 100, 1), "avisos": avisos}

    def organizar(self, pid: str, accion: str, acto: int, cuadro: int, orden: int, motivo: str, ctx) -> dict:
        pieza = self.pieza(pid)
        if accion == "mover":
            pieza.acto, pieza.cuadro, pieza.orden = acto, cuadro, orden
        elif accion == "archivar":
            if self.fragmento_intocable and pieza.origen == ORIGEN_1936:
                raise ErrorManuscrito("Las cuartillas de 1935-1936 no se archivan.")
            pieza.estado = "archivada"
        elif accion == "restaurar":
            pieza.estado = "activa"
        self.seq += 1
        pieza.versiones[-1].nota += f" | {accion} el día {ctx.dia}: {motivo}"
        self.guardar()
        return {"pieza": pid, "accion": accion, "indice": self.indice_texto()}

    def indice_texto(self) -> str:
        if not self.piezas:
            return "(el manuscrito está vacío)"
        filas = []
        for p in self.activas():
            ultima = p.versiones[-1]
            lugar = "preliminares" if p.acto == 0 else f"acto {p.acto}, cuadro {p.cuadro}"
            origen = " · cuartillas de 1935-1936" if p.origen == ORIGEN_1936 else ""
            filas.append(f"- `{p.id}` ({lugar}, orden {p.orden}) «{p.titulo}»: {ultima.palabras} palabras, versión {p.version} (día {ultima.dia}){origen}")
        archivadas = [p for p in self.piezas.values() if p.estado != "activa"]
        if archivadas:
            filas.append("Archivadas: " + ", ".join(f"`{p.id}`" for p in archivadas))
        filas.append(f"Total: {self.palabras_activas()} palabras en {len(self.activas())} piezas.")
        return "\n".join(filas)

    def palabras_activas(self) -> int:
        return sum(p.versiones[-1].palabras for p in self.activas())

    def ver(self, ids: list[str], max_palabras: int) -> str:
        if not ids:
            return self.indice_texto()
        piezas = self.activas() if ids == ["*"] else [self.pieza(i) for i in ids]
        bloques, total = [], 0
        for p in piezas:
            texto = self.texto(p.id)
            n = contar_palabras(texto)
            if total + n > max_palabras and bloques:
                bloques.append(f"[...faltan piezas: pide menos de una vez; llevas {total} palabras]")
                break
            bloques.append(f"=== `{p.id}` «{p.titulo}» (versión {p.version}) ===\n{texto}")
            total += n
        return "\n\n".join(bloques)

    def actualizar_plan(self, campos: dict, dia: int) -> dict:
        texto = "\n".join(str(campos[c]) for c in CAMPOS_PLAN if c != "titulo_decidido")
        if contar_palabras(texto) > self.limites["max_palabras_plan"]:
            raise ErrorManuscrito(f"El plan no puede pasar de {self.limites['max_palabras_plan']} palabras: resúmelo.")
        n = len(self.planes) + 1
        registro = {"n": n, "dia": dia, **{c: campos[c] for c in CAMPOS_PLAN}}
        escribir_atomico(self.dir_plan / f"v{n:03d}.json", json.dumps(registro, ensure_ascii=False, indent=1))
        self.planes.append({"n": n, "dia": dia, "titulo_trabajo": campos["titulo_trabajo"], "titulo_decidido": campos["titulo_decidido"]})
        self.guardar()
        return {"plan": n}

    def plan_actual(self) -> dict | None:
        if not self.planes:
            return None
        return json.loads((self.dir_plan / f"v{self.planes[-1]['n']:03d}.json").read_text())

    def plan_texto(self) -> str:
        plan = self.plan_actual()
        if not plan:
            return "(todavía no has hecho un plan de la obra)"
        decidido = "decidido" if plan["titulo_decidido"] else "provisional"
        return (f"Título ({decidido}): {plan['titulo_trabajo']}\nSubtítulo: {plan['subtitulo']}\n"
                f"Argumento: {plan['argumento']}\nEstructura: {plan['estructura']}\nPersonajes: {plan['personajes']}\n"
                f"(versión {plan['n']} del plan, día {plan['dia']})")

    def registrar_lectura(self, dia: int, ids: list[str], oyentes: list[str]) -> dict:
        completa = ids == ["*"] or {p.id for p in self.activas()} <= set(ids)
        self.seq += 1
        lectura = {"dia": dia, "seq": self.seq, "oyentes": oyentes, "completa": completa,
                   "versiones": {p.id: p.version for p in self.activas() if completa or p.id in ids}}
        self.lecturas.append(lectura)
        self.guardar()
        return lectura

    def compilar(self, meta: dict) -> str:
        lineas = [f"# {meta['titulo']}", ""]
        if meta.get("subtitulo"):
            lineas += [f"*{meta['subtitulo']}*", ""]
        piezas = self.activas()
        for p in (p for p in piezas if p.acto == 0):
            lineas += [f"## {p.titulo}", "", self.texto(p.id).strip(), ""]
        actos = sorted({p.acto for p in piezas if p.acto > 0})
        for acto in actos:
            lineas += [f"## Acto {ORDINALES[min(acto, 10) - 1]}", ""]
            del_acto = [p for p in piezas if p.acto == acto]
            cuadros = sorted({p.cuadro for p in del_acto})
            for cuadro in cuadros:
                if len(cuadros) > 1 and cuadro > 0:
                    lineas += [f"#### Cuadro {ORDINALES[min(cuadro, 10) - 1]}", ""]
                for p in (p for p in del_acto if p.cuadro == cuadro):
                    lineas += [self.texto(p.id).strip(), ""]
        cabecera = "---\n" + "\n".join(f"{k}: {json.dumps(v, ensure_ascii=False)}" for k, v in meta.items()) + "\n---\n\n"
        return cabecera + "\n".join(lineas).rstrip() + "\n"
