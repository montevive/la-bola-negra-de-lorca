"""Checks a shot list against the cast, set, play, gestures and sound effects, before touching Blender."""

from escaleta import Atrezo, Bloque, Cadena, Corte, Efecto, Replica
from obra import hablado


def comprobar(esc, reparto, decorado, replicas_obra: set, gestos: set, efectos: set) -> list:
    errores: list = []

    def error(linea: int, mensaje: str) -> None:
        errores.append(f"{esc.archivo}:{linea}: {mensaje}")

    if esc.decorado != decorado.nombre:
        error(1, f"el decorado es «{decorado.nombre}», no «{esc.decorado}»")
    if esc.luz and esc.luz not in decorado.luces:
        error(1, f"el decorado no tiene la luz «{esc.luz}» (tiene: {', '.join(decorado.luces)})")

    en_escena = set()
    for e in esc.inicial:
        if e.estado in ("de-pie", "sentado", "fuera"):
            p = reparto.buscar(e.sujeto)
            if not p:
                error(e.linea, f"«{e.sujeto}» no está en el reparto")
                continue
            en_escena.add(p.nombre)
            m = decorado.marcas.get(e.lugar)
            if not m:
                error(e.linea, f"el decorado no tiene la marca «{e.lugar}»")
            elif e.estado == "fuera" and not m.puerta:
                error(e.linea, f"«{e.lugar}» no es una puerta")
            elif e.estado == "sentado" and m.asiento is None:
                error(e.linea, f"«{e.lugar}» no es un asiento")
        else:
            if e.sujeto not in decorado.objetos:
                error(e.linea, f"el decorado no tiene el objeto «{e.sujeto}»")
            if e.estado == "en" and e.lugar not in decorado.marcas:
                error(e.linea, f"el decorado no tiene la marca «{e.lugar}»")
            if e.estado == "con" and not reparto.buscar(e.lugar):
                error(e.linea, f"«{e.lugar}» no está en el reparto")

    def cadena(c: Cadena) -> None:
        p = reparto.buscar(c.persona)
        if not p:
            error(c.linea, f"«{c.persona}» no está en el reparto")
            return
        if p.nombre not in en_escena:
            error(c.linea, f"«{c.persona}» actúa pero no está en el estado inicial «@»")
        for a in c.acciones:
            for tipo, valor in a.args.items():
                if tipo in ("marca", "por") and valor not in decorado.marcas:
                    error(a.linea, f"el decorado no tiene la marca «{valor}»")
                elif tipo == "puerta" and not (valor in decorado.marcas and decorado.marcas[valor].puerta):
                    error(a.linea, f"«{valor}» no es una puerta del decorado")
                elif tipo == "objeto" and valor not in decorado.objetos:
                    error(a.linea, f"el decorado no tiene el objeto «{valor}»")
                elif tipo == "objetivo" and a.verbo == "dar":
                    receptor = reparto.buscar(valor)
                    if not receptor or receptor.nombre not in en_escena:
                        error(a.linea, f"«{valor}» no es un personaje en escena: solo se da a alguien")
                elif tipo == "objetivo" and decorado.lugar(valor) is None and not reparto.buscar(valor):
                    error(a.linea, f"no sé qué es «{valor}»: no es marca, objeto ni personaje")
                elif tipo == "con":
                    pasajero = reparto.buscar(valor)
                    if not pasajero:
                        error(a.linea, f"«{valor}» no está en el reparto")
                    elif pasajero.nombre not in en_escena:
                        error(a.linea, f"«{valor}» no está en el estado inicial «@»")
                elif tipo == "gesto" and valor not in gestos and not (a.verbo == "postura" and valor == "ninguna"):
                    error(a.linea, f"gesto desconocido: «{valor}» (hay: {', '.join(sorted(gestos))})")

    for paso in esc.pasos:
        if isinstance(paso, Corte) and paso.camara not in decorado.camaras:
            error(paso.linea, f"el decorado no tiene la cámara «{paso.camara}»")
        elif isinstance(paso, Replica):
            if not reparto.buscar(paso.nombre):
                error(paso.linea, f"«{paso.nombre}» no está en el reparto")
            elif not paso.matices.get("libre") and (paso.nombre, hablado(paso.texto)) not in replicas_obra:
                error(paso.linea, "esta réplica no está en la obra (si es a propósito, márcala con {libre})")
            if paso.cadena:
                cadena(paso.cadena)
        elif isinstance(paso, Bloque):
            cadena(paso.cadena)
        elif isinstance(paso, Efecto) and paso.nombre not in efectos:
            error(paso.linea, f"no hay efecto «{paso.nombre}» en efectos/")
        elif isinstance(paso, Atrezo) and paso.estado not in decorado.atrezo:
            error(paso.linea, f"el decorado no tiene el estado de atrezo «{paso.estado}»")
    return errores
