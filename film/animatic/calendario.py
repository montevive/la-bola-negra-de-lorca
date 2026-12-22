"""Timeline of a scene: when each line, action, sound effect and shot starts and ends, and where everything is.

The result (a dict saved as salida/<cuadro>/calendario.json) is all that the motion code, Blender and the edit
need. Times are in seconds, rounded to the frame.
"""

import math

import navegacion
from escaleta import Atrezo, Bloque, Corte, Efecto, ErrorEscaleta, Replica, Silencio
from obra import hablado
from vocabulario import PASO_PUERTA, VELOCIDAD_ANDAR, VELOCIDAD_VEHICULO, VERBOS

FPS = 24
COLA = 1.0          # seconds of picture after the last thing that happens
ALCANCE = 1.2       # meters within which something can be picked up without a warning


def r(t: float) -> float:
    return round(t * FPS) / FPS


def angulo_hacia(desde, hacia) -> float:
    """Angle to give someone at `desde` so they face `hacia` (the front is local −Y)."""
    return math.atan2(hacia[0] - desde[0], -(hacia[1] - desde[1]))


def frente(angulo: float) -> tuple:
    return (math.sin(angulo), -math.cos(angulo))


APARTE = 0.55          # meters: someone arriving at an occupied mark stands this far to the side of whoever is already there
RADIO_PERSONA = 0.30   # meters: someone standing still blocks walkers like an obstacle of this radius


class Persona:
    def __init__(self, nombre, presente, pos, angulo, sentado, marca, asiento, suelo=0.0):
        self.nombre, self.presente, self.pos, self.angulo = nombre, presente, tuple(pos), angulo
        self.sentado, self.marca, self.asiento, self.suelo = sentado, marca, asiento, suelo
        self.libre_en = 0.0

    def inicial(self) -> dict:
        return {"presente": self.presente, "pos": list(self.pos), "angulo": self.angulo, "sentado": self.sentado,
                "marca": self.marca, "asiento": self.asiento, "suelo": self.suelo}


def suelo_de(marca) -> float:
    """Height at which someone arriving at a mark ends up: that of a raised door (an upstairs window);
    any other mark is on the floor (so "andar mesa", walk to the table, does not put anyone on the tabletop)."""
    return marca.pos[2] if marca.puerta else 0.0


def calcular(esc, reparto, decorado, voz_de) -> dict:
    def fallo(linea, mensaje):
        raise ErrorEscaleta(linea, mensaje, esc.archivo)

    personas: dict = {}
    objetos = {n: {"pos": list(o["pos"]), "con": None} for n, o in decorado.objetos.items()}
    for e in esc.inicial:
        if e.estado in ("de-pie", "sentado", "fuera"):
            p, m = reparto.buscar(e.sujeto), decorado.marcas[e.lugar]
            personas[p.nombre] = Persona(p.nombre, e.estado != "fuera", m.pos[:2], m.angulo, e.estado == "sentado",
                                         e.lugar, m.asiento, suelo_de(m))
        elif e.estado == "en":
            objetos[e.sujeto] = {"pos": list(decorado.marcas[e.lugar].pos), "con": None}
        else:
            objetos[e.sujeto]["con"] = reparto.buscar(e.lugar).nombre
    iniciales = {n: p.inicial() for n, p in personas.items()}
    objetos_iniciales = {n: {"pos": list(o["pos"]), "con": o["con"]} for n, o in objetos.items()}
    planos, replicas, acciones, efectos, avisos = [], [], [], [], []
    atrezo, anclas = [], []

    def objetivo(nombre: str, linea: int) -> dict:
        p = reparto.buscar(nombre)
        if p and p.nombre in personas:
            return {"tipo": "persona", "nombre": p.nombre}
        if nombre in objetos:
            o = objetos[nombre]
            return {"tipo": "persona", "nombre": o["con"]} if o["con"] else {"tipo": "punto", "pos": list(o["pos"])}
        lugar = decorado.lugar(nombre)
        if lugar is None:
            fallo(linea, f"no sé qué es «{nombre}»")
        return {"tipo": "punto", "pos": list(lugar)}

    def posicion(obj: dict) -> tuple:
        return personas[obj["nombre"]].pos if obj["tipo"] == "persona" else tuple(obj["pos"][:2])

    def con_personas(p, u, w) -> list:
        """The furniture and, as octagons of RADIO_PERSONA, whoever is on stage (except the walker and anyone right
        at the start or end of the leg)."""
        extra = []
        for q in personas.values():
            if q is p or not q.presente or min(math.dist(q.pos, u), math.dist(q.pos, w)) < RADIO_PERSONA + navegacion.RADIO:
                continue
            extra.append([[q.pos[0] + RADIO_PERSONA * math.cos(k * math.pi / 4), q.pos[1] + RADIO_PERSONA * math.sin(k * math.pi / 4)]
                          for k in range(8)])
        return list(decorado.obstaculos) + extra

    def apartado(p, m, linea) -> list:
        """Where someone arriving at mark m stands: on it or, if someone is already on it (or, away from any mark,
        on top of it), APARTE meters to one side (the one that does not land in furniture or next to another person).
        Someone on another nearby mark does not occupy it. On a seat or a door there is no stepping aside: warn."""
        otros = [q for q in personas.values() if q is not p and q.presente]
        if not any(q.marca == m.nombre or (q.marca is None and math.dist(q.pos, m.pos[:2]) < RADIO_PERSONA)
                   for q in otros):
            return list(m.pos[:2])
        if m.asiento is not None or m.puerta:
            avisar(f"línea {linea}: {p.nombre} va a «{m.nombre}», donde ya hay alguien")
            return list(m.pos[:2])
        fx, fy = m.frente()
        for lado in (1, -1):
            sitio = [m.pos[0] + lado * fy * APARTE, m.pos[1] - lado * fx * APARTE]
            if all(navegacion.distancia(sitio, o) > navegacion.RADIO for o in decorado.obstaculos) and \
                    all(math.dist(q.pos, sitio) >= APARTE - 0.05 for q in otros):
                return sitio
        avisar(f"línea {linea}: {p.nombre} va a «{m.nombre}», donde ya hay alguien, y no tiene sitio al lado")
        return list(m.pos[:2])

    def tramos(p, puntos, linea, destino) -> list:
        """Route through consecutive points, around furniture and anyone standing still; if blocked, straight and warn."""
        ruta = [list(puntos[0])]
        for u, w in zip(puntos, puntos[1:]):
            trozo = navegacion.camino(u, w, con_personas(p, u, w))
            if trozo is None:
                avisar(f"línea {linea}: {p.nombre} no encuentra paso hacia «{destino}» entre los muebles: va en línea recta")
                trozo = [list(u), list(w)]
            ruta += trozo[1:]
        return ruta

    def avisar(texto: str) -> None:
        if texto not in avisos:
            avisos.append(texto)

    def comprobar_marca(m, linea) -> None:
        if not m.puerta and m.asiento is None and m.pos[2] < 0.05 and any(
                navegacion.distancia(m.pos[:2], o) == 0 for o in decorado.obstaculos):
            avisar(f"línea {linea}: la marca «{m.nombre}» queda dentro de un mueble: quien está en ella lo atraviesa")

    def andar_por(p, ruta, angulo_final):
        dist = sum(math.dist(u, w) for u, w in zip(ruta, ruta[1:]))
        return max(0.5, dist / VELOCIDAD_ANDAR), {"ruta": ruta, "angulo_inicial": p.angulo, "angulo_final": angulo_final}

    def resolver(a, p: Persona) -> tuple:
        v, defecto = a.verbo, VERBOS[a.verbo]["duracion"]
        if v != "entrar" and not p.presente:
            fallo(a.linea, f"{p.nombre} no está en escena: tiene que «entrar» antes")
        if v in ("andar", "salir") and p.sentado:
            fallo(a.linea, f"{p.nombre} está sentado: «levantarse» antes de «{v}»")
        if v == "andar":
            m = decorado.marcas[a.args["marca"]]
            por = [list(decorado.marcas[a.args["por"]].pos[:2])] if "por" in a.args else []
            comprobar_marca(m, a.linea)
            llegada = apartado(p, m, a.linea)
            ruta = tramos(p, [list(p.pos)] + por + [llegada], a.linea, m.nombre)
            dur, args = andar_por(p, ruta, m.angulo)
            p.pos, p.angulo, p.marca, p.asiento, p.suelo = tuple(llegada), m.angulo, m.nombre, m.asiento, suelo_de(m)
            return dur, {**args, "suelo": p.suelo}
        if v == "entrar":
            if p.presente:
                fallo(a.linea, f"{p.nombre} ya está en escena")
            m = decorado.marcas[a.args["puerta"]]
            fx, fy = m.frente()
            hasta = [m.pos[0] + fx * PASO_PUERTA, m.pos[1] + fy * PASO_PUERTA]
            p.angulo = m.angulo
            dur, args = andar_por(p, [list(m.pos[:2]), hasta], m.angulo)
            p.presente, p.pos, p.marca, p.asiento, p.sentado, p.suelo = True, tuple(hasta), None, None, False, suelo_de(m)
            return PASO_PUERTA / VELOCIDAD_ANDAR, {**args, "suelo": p.suelo}
        if v == "salir":
            m = decorado.marcas[a.args["puerta"]]
            fx, fy = m.frente()
            fuera = [m.pos[0] - fx * PASO_PUERTA, m.pos[1] - fy * PASO_PUERTA]
            dur, args = andar_por(p, tramos(p, [list(p.pos), list(m.pos[:2])], a.linea, m.nombre) + [fuera],
                                  m.angulo + math.pi)
            p.presente, p.pos, p.angulo, p.marca, p.asiento = False, tuple(fuera), m.angulo + math.pi, m.nombre, None
            return dur, args
        if v == "sentarse":
            if p.sentado:
                fallo(a.linea, f"{p.nombre} ya está sentado")
            if p.asiento is None:
                fallo(a.linea, f"{p.nombre} no está en un asiento (está en «{p.marca or 'ninguna marca'}»)")
            p.sentado = True
            return defecto, {"asiento": p.asiento}
        if v == "levantarse":
            if not p.sentado:
                fallo(a.linea, f"{p.nombre} no está sentado")
            p.sentado = False
            return defecto, {"asiento": p.asiento}
        if v in ("mirar", "girarse", "tocar", "señalar"):
            obj = objetivo(a.args["objetivo"], a.linea)
            if v == "girarse":
                anterior, p.angulo = p.angulo, angulo_hacia(p.pos, posicion(obj))
                return defecto, {"objetivo": obj, "angulo_inicial": anterior, "angulo_final": p.angulo}
            return defecto, {"objetivo": obj}
        if v == "coger":
            o = objetos[a.args["objeto"]]
            if o["con"]:
                fallo(a.linea, f"«{a.args['objeto']}» ya lo tiene {o['con']}")
            distancia = math.dist(p.pos, o["pos"][:2])
            if distancia > ALCANCE:
                avisos.append(f"{esc.archivo}:{a.linea}: {p.nombre} coge «{a.args['objeto']}» a {distancia:.1f} m")
            o["con"] = p.nombre
            return defecto, {"objeto": a.args["objeto"], "pos": list(o["pos"])}
        if v == "dejar":
            o = objetos[a.args["objeto"]]
            if o["con"] != p.nombre:
                fallo(a.linea, f"{p.nombre} no tiene «{a.args['objeto']}»")
            o["con"], o["pos"] = None, list(decorado.marcas[a.args["marca"]].pos)
            return defecto, {"objeto": a.args["objeto"], "pos": list(o["pos"])}
        if v == "mover":
            o, m = objetos[a.args["objeto"]], decorado.marcas[a.args["marca"]]
            desde, hasta = list(o["pos"]), [m.pos[0], m.pos[1], o["pos"][2]]
            con = reparto.buscar(a.args["con"]).nombre if "con" in a.args else None
            if con and con not in personas:
                fallo(a.linea, f"«{a.args['con']}» no está en el estado inicial «@»")
            o["pos"] = hasta
            return max(1.0, math.dist(desde[:2], hasta[:2]) / VELOCIDAD_VEHICULO), {"objeto": a.args["objeto"], "desde": desde,
                                                                                   "hasta": hasta, "con": con}
        if v == "dar":
            o = objetos[a.args["objeto"]]
            if o["con"] != p.nombre:
                fallo(a.linea, f"{p.nombre} no tiene «{a.args['objeto']}»")
            receptor = reparto.buscar(a.args["objetivo"])
            if not receptor or receptor.nombre not in personas or not personas[receptor.nombre].presente:
                fallo(a.linea, f"«{a.args['objetivo']}» no está en escena para recibir «{a.args['objeto']}»")
            o["con"] = receptor.nombre
            return defecto, {"objeto": a.args["objeto"], "a": receptor.nombre}
        if v in ("gesto", "postura"):
            return defecto, {"gesto": a.args["gesto"]}
        return defecto or 0.0, {}                       # dudar, quieto (hesitate, stay still)

    def ejecutar(cadena, inicio: float) -> float:
        personaje = reparto.buscar(cadena.persona)
        p = personas.get(personaje.nombre) if personaje else None
        if p is None:
            fallo(cadena.linea, f"«{cadena.persona}» no está en el estado inicial «@»")
        if p.libre_en > inicio + 1e-6:
            avisos.append(f"{esc.archivo}:{cadena.linea}: {p.nombre} sigue ocupado; su acción se retrasa "
                          f"{p.libre_en - inicio:.2f} s")
            inicio = p.libre_en
        t = r(inicio)
        for a in cadena.acciones:
            calculada, args = resolver(a, p)
            fin = r(t + max(a.duracion if a.duracion is not None else calculada, 1 / FPS))
            acciones.append({"persona": p.nombre, "verbo": a.verbo, "args": args, "nombres": dict(a.args),
                             "inicio": t, "fin": fin, "linea": a.linea, "auto": False})
            if a.verbo == "mover" and args["con"]:          # the passenger travels with the object
                pasajero = personas[args["con"]]
                delta = [args["hasta"][0] - args["desde"][0], args["hasta"][1] - args["desde"][1]]
                pasajero.pos = (pasajero.pos[0] + delta[0], pasajero.pos[1] + delta[1])
                pasajero.libre_en = max(pasajero.libre_en, fin)
                acciones.append({"persona": pasajero.nombre, "verbo": "viajar", "args": {"delta": delta}, "nombres": {},
                                 "inicio": t, "fin": fin, "linea": a.linea, "auto": False})
            t = fin
        p.libre_en = t
        return t

    t = ultimo = 0.0
    for paso in esc.pasos:
        if isinstance(paso, Corte):
            if planos and planos[-1]["inicio"] == r(t):
                fallo(paso.linea, "dos cortes seguidos: el plano anterior no dura nada")
            planos.append({"n": paso.n, "camara": paso.camara, "inicio": r(t), "linea": paso.linea})
        elif isinstance(paso, Replica):
            voces = voz_de(paso)
            duracion = max(v["duracion"] for v in voces)
            replicas.append({"personaje": reparto.buscar(paso.nombre).nombre, "nombre": paso.nombre,
                             "texto": hablado(paso.texto), "inicio": r(t), "fin": r(t + duracion), "voces": voces,
                             "off": bool(paso.matices.get("off")), "linea": paso.linea})
            ultimo = t
            if paso.cadena:
                ejecutar(paso.cadena, t + paso.cadena.desfase)
            t = r(t + duracion + esc.pausa)
        elif isinstance(paso, Silencio):
            ultimo, t = t, r(t + paso.segundos)
        elif isinstance(paso, Bloque):
            if paso.simultanea:
                ejecutar(paso.cadena, ultimo + paso.cadena.desfase)
            else:
                ultimo = t
                t = max(t, ejecutar(paso.cadena, t + paso.cadena.desfase))
        elif isinstance(paso, Efecto):
            ultimo = t
            efectos.append({"nombre": paso.nombre, "inicio": r(t + paso.desfase), "vol": paso.vol, "linea": paso.linea})
        elif isinstance(paso, Atrezo):                # moves neither time nor the anchoring of the "&" chains
            if paso.ancla:
                anclas.append((len(atrezo), paso, t))
            atrezo.append({"estado": paso.estado, "inicio": r(t + paso.desfase), "linea": paso.linea})

    for i, paso, desde in anclas:                   # "% atrezo … al <Persona> <verbo>": when that action starts
        quien = reparto.buscar(paso.ancla[0])
        accion = next((a for a in sorted(acciones, key=lambda a: a["inicio"]) if quien and a["persona"] == quien.nombre
                       and a["verbo"] == paso.ancla[1] and a["inicio"] >= desde - 1e-6), None)
        if accion is None:
            fallo(paso.linea, f"no hay ninguna acción «{paso.ancla[1]}» de {paso.ancla[0]} después de este atrezo")
        atrezo[i]["inicio"] = accion["inicio"]
    duracion = r(max([t] + [a["fin"] for a in acciones] + [x["fin"] for x in replicas]) + COLA)
    for i, plano in enumerate(planos):
        plano["fin"] = planos[i + 1]["inicio"] if i + 1 < len(planos) else duracion
    acciones.sort(key=lambda a: (a["inicio"], a["persona"]))
    acciones = sorted(acciones + automaticas(replicas, acciones, iniciales, reparto, personas),
                      key=lambda a: (a["inicio"], a["persona"], a["auto"]))
    return {"cuadro": esc.cuadro, "titulo": esc.titulo, "decorado": decorado.nombre, "luz": esc.luz or decorado.luces[0],
            "fps": FPS, "duracion": duracion,
            "personajes": {n: {"color": reparto.personajes[n].color, "estatura": reparto.personajes[n].estatura,
                               "figura": reparto.personajes[n].figura, "falda": reparto.personajes[n].falda,
                               "inicial": iniciales[n],
                               **({"modelo": reparto.personajes[n].modelo} if reparto.personajes[n].modelo else {})}
                           for n in personas},
            "objetos": objetos_iniciales, "planos": planos, "replicas": replicas, "acciones": acciones,
            "efectos": efectos, "atrezo": atrezo, "avisos": avisos}


def presente_en(iniciales: dict, acciones: list, persona: str, t: float) -> bool:
    presente = iniciales[persona]["presente"]
    for a in acciones:
        if a["persona"] != persona or a["inicio"] > t:
            continue
        if a["verbo"] == "entrar":
            presente = True
        elif a["verbo"] == "salir" and a["fin"] <= t:
            presente = False
    return presente


def automaticas(replicas, acciones, iniciales, reparto, personas) -> list:
    """Whoever speaks moves their head; whoever listens, if doing nothing, looks at the speaker."""
    auto = []
    for rep in replicas:
        hablantes = [c.nombre for c in reparto.cuerpos(reparto.personajes[rep["personaje"]]) if c.nombre in personas]
        for h in hablantes:
            auto.append({"persona": h, "verbo": "hablar", "args": {}, "nombres": {}, "inicio": rep["inicio"],
                         "fin": rep["fin"], "linea": rep["linea"], "auto": True})
        visibles = [h for h in hablantes if presente_en(iniciales, acciones, h, rep["inicio"])]
        if not visibles or rep["off"]:
            continue
        for oyente in personas:
            if oyente in hablantes or not presente_en(iniciales, acciones, oyente, rep["inicio"]):
                continue
            if any(a["persona"] == oyente and a["inicio"] < rep["fin"] and a["fin"] > rep["inicio"] for a in acciones):
                continue
            auto.append({"persona": oyente, "verbo": "mirar", "args": {"objetivo": {"tipo": "persona", "nombre": visibles[0]}},
                         "nombres": {"objetivo": visibles[0]}, "inicio": rep["inicio"], "fin": r(rep["inicio"] + 0.5),
                         "linea": rep["linea"], "auto": True})
    return auto


def estado_en(cal: dict, t: float) -> dict:
    """What the actions finished before t have left: where each character is, what they look at, and each object."""
    estado = {n: {**d["inicial"], "mirada": None} for n, d in cal["personajes"].items()}
    objetos = {n: dict(o) for n, o in cal["objetos"].items()}
    for a in cal["acciones"]:
        if a["fin"] > t:
            continue
        e, v, args = estado[a["persona"]], a["verbo"], a["args"]
        if v in ("andar", "entrar", "salir"):
            e["pos"], e["angulo"], e["mirada"] = list(args["ruta"][-1]), args["angulo_final"], None
            e["presente"], e["suelo"] = v != "salir", args.get("suelo", e.get("suelo", 0.0))
        elif v in ("sentarse", "levantarse"):
            e["sentado"] = v == "sentarse"
        elif v == "girarse":
            e["angulo"], e["mirada"] = args["angulo_final"], None
        elif v in ("mirar", "tocar", "señalar"):
            e["mirada"] = args["objetivo"]
        elif v == "viajar":
            e["pos"] = [e["pos"][0] + args["delta"][0], e["pos"][1] + args["delta"][1]]
        elif v == "mover":
            objetos[args["objeto"]] = {**objetos[args["objeto"]], "pos": args["hasta"]}
        elif v == "coger":
            objetos[args["objeto"]] = {**objetos[args["objeto"]], "con": a["persona"]}
        elif v == "dar":
            objetos[args["objeto"]] = {**objetos[args["objeto"]], "con": args["a"]}
        elif v == "dejar":
            objetos[args["objeto"]] = {"pos": args["pos"], "con": None}
    return {"personajes": estado, "objetos": objetos}
