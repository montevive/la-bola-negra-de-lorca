"""A full run: the loop of simulated days, the state on disk, resuming and the final compilation."""

import hashlib
import json
import shutil
import subprocess
from datetime import date, datetime
from pathlib import Path

from agente_lorca import circunstancias, herramientas, perfil, precios, prompts
from agente_lorca.bitacora import Bitacora
from agente_lorca.config import Config, leer_toml
from agente_lorca.contexto import ContextoDia
from agente_lorca.corpus import Corpus
from agente_lorca.cuaderno import Cuaderno
from agente_lorca.jornada import Jornada, mensaje_a_json
from agente_lorca.manuscrito import Manuscrito, escribir_atomico

RAIZ_CODIGO = Path(__file__).resolve().parent.parent


def version_codigo() -> str:
    """Commit of the code running the simulation, with "+cambios" if there are uncommitted changes."""
    try:
        commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=RAIZ_CODIGO, capture_output=True, text=True, check=True).stdout.strip()
        cambios = subprocess.run(["git", "status", "--porcelain"], cwd=RAIZ_CODIGO, capture_output=True, text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return "desconocida"
    return f"{commit}+cambios" if cambios else commit

MUTABLES = ["manuscrito", "plan", "otros", "lecturas", "cuaderno.jsonl", "estado.json"]


def estado_inicial(id_: str, cfg: Config) -> dict:
    return {
        "version": 1,
        "id": id_,
        "modelo": cfg.modelo["agente"],
        "semilla": cfg.simulacion["semilla"],
        "dia": 0,
        "fecha": None,
        "dia_abierto": None,
        "tipo_ayer": None,
        "ayer": None,
        "sucesos_recientes": {},
        "contadores": {"dias_con_escritura": 0, "palabras_nuevas": 0, "dias_perdidos": 0},
        "coste": {"usd": 0.0, "entrada": 0, "salida": 0, "cache_lectura": 0, "cache_5m": 0, "cache_1h": 0},
        "hash_prefijo": None,
        "fin": None,
    }


class Ejecucion:
    def __init__(self, carpeta: Path, cfg: Config, proveedor):
        self.carpeta = Path(carpeta)
        self.cfg = cfg
        self.proveedor = proveedor
        self.ruta_estado = self.carpeta / "estado.json"
        self.estado = json.loads(self.ruta_estado.read_text())
        self.bitacora = Bitacora(self.carpeta)
        self.corpus = Corpus(Path(cfg.rutas["teatro"]))
        self.calendario = leer_toml("calendario.toml")
        self.oyentes = leer_toml("oyentes.toml")
        self.sistema_texto = prompts.sistema(perfil.cargar(Path(cfg.rutas["perfil_ucronico"])), self.corpus.catalogo())
        self.sistema = [{"type": "text", "text": self.sistema_texto, "cache_control": {"type": "ephemeral", "ttl": "1h"}}]
        self.definiciones = herramientas.definiciones_api()
        self.hash_prefijo = hashlib.sha256((json.dumps(self.definiciones, sort_keys=True, ensure_ascii=False) + self.sistema_texto).encode()).hexdigest()
        self.referencia = self.corpus.mediana_dramas()
        self.usd_dia = 0.0
        self.taller = None

    @classmethod
    def nueva(cls, cfg: Config, proveedor, id_: str | None = None) -> "Ejecucion":
        id_ = id_ or f"{datetime.now():%Y%m%d-%H%M%S}-s{cfg.simulacion['semilla']}"
        carpeta = Path(cfg.rutas["ejecuciones"]) / id_
        if carpeta.exists():
            raise FileExistsError(f"Ya existe la ejecución {carpeta}")
        carpeta.mkdir(parents=True)
        (carpeta / "config.json").write_text(cfg.a_json())
        escribir_atomico(carpeta / "estado.json", json.dumps(estado_inicial(id_, cfg), ensure_ascii=False, indent=1))
        manuscrito = Manuscrito(carpeta, cfg.limites, cfg.simulacion["fragmento_intocable"])
        manuscrito.sembrar(Path(cfg.rutas["fragmento"]))
        ejecucion = cls(carpeta, cfg, proveedor)
        ejecucion.bitacora.evento("inicio_ejecucion", 0, modelo=cfg.modelo["agente"], semilla=cfg.simulacion["semilla"], hash_prefijo=ejecucion.hash_prefijo, codigo=version_codigo())
        return ejecucion

    @classmethod
    def abrir(cls, carpeta: Path, proveedor, ajustes: dict | None = None) -> "Ejecucion":
        cfg = Config.desde_json((Path(carpeta) / "config.json").read_text())
        for clave, valor in (ajustes or {}).items():
            seccion, _, nombre = clave.partition(".")
            if valor is not None:
                getattr(cfg, seccion)[nombre] = valor
        (Path(carpeta) / "config.json").write_text(cfg.a_json())
        return cls(carpeta, cfg, proveedor)

    def _guardar_estado(self) -> None:
        escribir_atomico(self.ruta_estado, json.dumps(self.estado, ensure_ascii=False, indent=1))

    def _dir_dia(self, n: int) -> Path:
        return self.carpeta / "dias" / f"{n:03d}"

    def _foto(self, n: int) -> None:
        destino = self._dir_dia(n) / "inicio"
        shutil.rmtree(destino, ignore_errors=True)
        destino.mkdir(parents=True)
        for nombre in MUTABLES:
            origen = self.carpeta / nombre
            if origen.is_dir():
                shutil.copytree(origen, destino / nombre)
            elif origen.exists():
                shutil.copy2(origen, destino / nombre)

    def _restaurar(self, n: int) -> None:
        origen = self._dir_dia(n) / "inicio"
        coste = self.estado["coste"]
        for nombre in MUTABLES:
            actual = self.carpeta / nombre
            if actual.is_dir():
                shutil.rmtree(actual)
            elif actual.exists():
                actual.unlink()
            guardado = origen / nombre
            if guardado.is_dir():
                shutil.copytree(guardado, actual)
            elif guardado.exists():
                shutil.copy2(guardado, actual)
        self.estado = json.loads(self.ruta_estado.read_text())
        self.estado["coste"] = coste
        self._guardar_estado()
        (self._dir_dia(n) / "mensajes.jsonl").unlink(missing_ok=True)
        self.bitacora.evento("reanudacion", n, motivo="el día quedó a medias y se repite desde el principio")

    def registrar_coste(self, respuesta, etiqueta: str) -> float:
        usd, tokens = precios.coste(respuesta.usage, respuesta.modelo)
        self.estado["coste"]["usd"] = round(self.estado["coste"]["usd"] + usd, 6)
        for k, v in tokens.items():
            self.estado["coste"][k] += v
        self.usd_dia += usd
        self.bitacora.evento(
            "respuesta", self.estado.get("dia_abierto") or self.estado["dia"], self.taller.paso if self.taller else 0,
            quien=etiqueta, modelo=respuesta.modelo, stop_reason=respuesta.stop_reason, usd=usd, tokens=tokens,
            ms=respuesta.ms, fallback=respuesta.fallback, request_id=respuesta.request_id,
        )
        return usd

    def correr(self, dias: int | None = None) -> str:
        if self.estado["fin"]:
            return "terminada"
        self.bitacora.evento("sesion", self.estado["dia"], codigo=version_codigo(), max_dias=self.cfg.limites["max_dias"], presupuesto_usd=self.cfg.limites["presupuesto_usd"])
        if self.estado["dia_abierto"]:
            self._restaurar(self.estado["dia_abierto"])
        hechos = 0
        resultado = "pausa"
        while not self.estado["fin"]:
            if self.estado["dia"] >= self.cfg.limites["max_dias"]:
                self._finalizar({"decision": "inconclusa", "titulo": "", "subtitulo": "", "justificacion": "Se acabó el tiempo sin que la diera por terminada."})
                break
            if self.estado["coste"]["usd"] >= self.cfg.limites["presupuesto_usd"]:
                self.bitacora.evento("pausa", self.estado["dia"], motivo="presupuesto agotado", usd=self.estado["coste"]["usd"])
                resultado = "presupuesto"
                break
            if dias is not None and hechos >= dias:
                break
            self.dia()
            hechos += 1
        if self.estado["fin"]:
            resultado = self.estado["fin"]["decision"]
        self.renderizar()
        return resultado

    def dia(self) -> None:
        n = self.estado["dia"] + 1
        self._foto(n)
        self.estado["dia_abierto"] = n
        self._guardar_estado()
        self.usd_dia = 0.0
        circ = circunstancias.generar(self.cfg, self.calendario, n, self.estado["tipo_ayer"], self.estado["sucesos_recientes"])
        escribir_atomico(self._dir_dia(n) / "circunstancias.json", json.dumps(circ, ensure_ascii=False, indent=1))
        ctx = ContextoDia(
            dia=n, fecha=date.fromisoformat(circ["fecha"]), circunstancias=circ, cupo=circ["cupo"], escritorio=circ["escritorio"],
            ultimo_dia=circ["ultimo_dia"], max_lecturas=self.cfg.limites["max_lecturas_dia"], presentes=circ["presentes"],
        )
        manuscrito = Manuscrito(self.carpeta, self.cfg.limites, self.cfg.simulacion["fragmento_intocable"])
        cuaderno = Cuaderno(self.carpeta, self.cfg.limites["max_palabras_entrada_cuaderno"])
        taller = herramientas.Taller(
            cfg=self.cfg, ctx=ctx, carpeta=self.carpeta, manuscrito=manuscrito, cuaderno=cuaderno, corpus=self.corpus,
            oyentes=self.oyentes, proveedor=self.proveedor, bitacora=self.bitacora, sistema_oyente=prompts.oyente(),
            referencia_palabras=self.referencia, registrar_coste=self.registrar_coste,
        )
        esfuerzo = self.cfg.modelo["esfuerzo_trabajo"] if circ["tipo"] in ("trabajo", "racha") else self.cfg.modelo["esfuerzo_resto"]
        self.bitacora.evento("inicio_dia", n, fecha=circ["fecha"], tipo_dia=circ["tipo"], presentes=circ["presentes"], esfuerzo=esfuerzo, cupo=circ["cupo"], hash_prefijo=self.hash_prefijo)
        if self.estado["hash_prefijo"] and self.estado["hash_prefijo"] != self.hash_prefijo:
            self.bitacora.evento("aviso", n, texto="El system o las herramientas han cambiado desde el día anterior: la caché se rehace.")
        ruta_mensajes = self._dir_dia(n) / "mensajes.jsonl"
        ruta_mensajes.unlink(missing_ok=True)

        def guardar_mensaje(mensaje: dict) -> None:
            with ruta_mensajes.open("a") as f:
                f.write(mensaje_a_json(mensaje) + "\n")

        self.proveedor.empezar_dia(n)
        self.taller = taller
        jornada = Jornada(taller, self.sistema, self.definiciones, esfuerzo, guardar_mensaje, lambda: self.estado["coste"]["usd"], self.cfg.limites["presupuesto_usd"])
        mensaje = prompts.dia(circ, self.estado["ayer"], manuscrito, cuaderno, self.cfg.limites["entradas_cuaderno_en_dia"])
        resultado = jornada.correr(mensaje)

        self.estado.update({
            "dia": n, "fecha": circ["fecha"], "tipo_ayer": circ["tipo"], "ayer": ctx.cierre, "dia_abierto": None, "hash_prefijo": self.hash_prefijo,
        })
        if ctx.palabras_hoy:
            self.estado["contadores"]["dias_con_escritura"] += 1
            self.estado["contadores"]["palabras_nuevas"] += ctx.palabras_hoy
        if resultado.motivo in ("rechazo", "error_json", "max_tokens"):
            self.estado["contadores"]["dias_perdidos"] += 1
        self.bitacora.evento("fin_dia", n, taller.paso, motivo=resultado.motivo, animo=ctx.cierre.get("animo"), palabras_hoy=ctx.palabras_hoy,
                             usd_dia=round(self.usd_dia, 6), usd_total=self.estado["coste"]["usd"], pasos=resultado.pasos)
        self._guardar_estado()
        if ctx.fin_obra:
            self._finalizar(ctx.fin_obra)
        cuaderno.renderizar()
        print(f"Día {n} ({circ['fecha']}, {circ['tipo']}): {resultado.motivo}, {ctx.palabras_hoy} palabras nuevas, {self.usd_dia:.3f} $ (total {self.estado['coste']['usd']:.2f} $)", flush=True)

    def _finalizar(self, fin: dict) -> None:
        manuscrito = Manuscrito(self.carpeta, self.cfg.limites, self.cfg.simulacion["fragmento_intocable"])
        plan = manuscrito.plan_actual() or {}
        titulo = fin.get("titulo") or plan.get("titulo_trabajo") or "La bola negra"
        subtitulo = fin.get("subtitulo") or plan.get("subtitulo") or "Drama de costumbres actuales"
        meta = {
            "titulo": titulo, "subtitulo": subtitulo, "autor": "Federico García Lorca (simulación)", "tipo": "Teatro",
            "estado": fin["decision"], "justificacion": fin.get("justificacion", ""), "anio": "1936", "ejecucion": self.estado["id"],
            "modelo": self.cfg.modelo["agente"], "dias": self.estado["dia"], "fecha_final": self.estado["fecha"],
            "coste_usd": round(self.estado["coste"]["usd"], 2),
        }
        escribir_atomico(self.carpeta / "obra_final.md", manuscrito.compilar(meta))
        self.estado["fin"] = {**fin, "titulo": titulo, "subtitulo": subtitulo, "dia": self.estado["dia"]}
        self._guardar_estado()
        self.bitacora.evento("fin_ejecucion", self.estado["dia"], fin=self.estado["fin"])

    def renderizar(self) -> None:
        self.bitacora.renderizar()
        Cuaderno(self.carpeta, self.cfg.limites["max_palabras_entrada_cuaderno"]).renderizar()

    def informe(self) -> str:
        m = Manuscrito(self.carpeta, self.cfg.limites, self.cfg.simulacion["fragmento_intocable"])
        e = self.estado
        versiones = sum(len(p.versiones) for p in m.piezas.values())
        fin = e["fin"]
        lineas = [
            f"Ejecución {e['id']} ({e['modelo']}, semilla {e['semilla']})",
            f"Día {e['dia']} ({e['fecha']}){' · día a medias: ' + str(e['dia_abierto']) if e['dia_abierto'] else ''}",
            f"Manuscrito: {m.palabras_activas()} palabras en {len(m.activas())} piezas, {versiones} versiones, {len(m.lecturas)} lecturas en voz alta",
            f"Días con escritura: {e['contadores']['dias_con_escritura']} · palabras nuevas: {e['contadores']['palabras_nuevas']} · días perdidos: {e['contadores']['dias_perdidos']}",
            f"Coste: {e['coste']['usd']:.2f} $ (entrada {e['coste']['entrada']}, caché leída {e['coste']['cache_lectura']}, salida {e['coste']['salida']})",
            f"Estado: {fin['decision'] + ' · «' + fin['titulo'] + '»' if fin else 'en curso'}",
        ]
        self.renderizar()
        return "\n".join(lineas)
