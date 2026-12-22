"""Mannequin motion, frame by frame, from the timeline.

For each character it gives the root (position, rotation, visibility), the pose channels (in degrees, with the meaning
of poses.CANALES) and the IK target of each hand; for each object, where it is and who holds it.
It is pure Python so that it can be tested without Blender; construir.py writes it as keyframes.
"""

import math

from poses import BASE, CANALES, GESTOS

FPS = 24
ALTURA_METARIG = 1.98                   # Rigify «Basic Human» metarig, from the feet to the crown of the head
CADERA, HOMBRO, OJOS = 0.54, 0.80, 0.93  # heights relative to body height
RETROCESO_ASIENTO = 0.25                # the hips move back when sitting down
ZANCADA = 0.7                           # meters per step
TRANSICION = 0.4                        # ease in and ease out of a gesture
GIRO_MIRADA = 0.5                       # seconds it takes to turn the head
GIRO_TORSO_DESDE, GIRO_MAX = 50.0, 120.0
RAIZ = {"andar", "entrar", "salir", "sentarse", "levantarse", "girarse", "viajar"}
MIRADAS, REINICIAN = {"mirar", "tocar", "señalar"}, {"andar", "entrar", "salir", "girarse"}
ALCANCES = {"coger", "dejar", "tocar", "señalar", "dar"}


def suave(x: float) -> float:
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


def mezcla_angulo(a: float, b: float, k: float) -> float:
    return a + ((b - a + math.pi) % (2 * math.pi) - math.pi) * k


def frente(angulo: float) -> tuple:
    return (math.sin(angulo), -math.cos(angulo))


def fotogramas(cal: dict) -> int:
    return round(cal["duracion"] * FPS) + 1


def acciones_de(cal: dict, persona: str) -> list:
    indice = cal.setdefault("_por_persona", {})
    if persona not in indice:
        indice[persona] = sorted((a for a in cal["acciones"] if a["persona"] == persona), key=lambda a: a["inicio"])
    return indice[persona]


def punto_en_ruta(ruta: list, s: float) -> tuple:
    rumbo = 0.0
    for u, w in zip(ruta, ruta[1:]):
        d = math.dist(u, w)
        if d > 1e-9:
            rumbo = math.atan2(w[0] - u[0], -(w[1] - u[1]))
            if s <= d:
                k = s / d
                return (u[0] + (w[0] - u[0]) * k, u[1] + (w[1] - u[1]) * k), rumbo
        s -= d
    return tuple(ruta[-1]), rumbo


GIRO = 0.3     # meters before and after a route point that are sampled for the heading: corners get rounded


def rumbo_en_ruta(ruta: list, s: float) -> float:
    """Which way someone on the route faces at s: from a bit before to a bit after, to avoid turning abruptly."""
    largo = sum(math.dist(u, w) for u, w in zip(ruta, ruta[1:]))
    (x0, y0), rumbo = punto_en_ruta(ruta, max(0.0, s - GIRO))
    (x1, y1), _ = punto_en_ruta(ruta, min(largo, s + GIRO))
    return math.atan2(x1 - x0, -(y1 - y0)) if math.hypot(x1 - x0, y1 - y0) > 1e-6 else rumbo


def raiz(cal: dict, persona: str, t: float) -> dict:
    d = cal["personajes"][persona]
    ini, est = d["inicial"], d["estatura"]
    (x, y), ang, visible = ini["pos"], ini["angulo"], ini["presente"]
    sentado, asiento, andando = (1.0 if ini["sentado"] else 0.0), (ini.get("asiento") or 0.45), None
    suelo = ini.get("suelo", 0.0)
    for a in acciones_de(cal, persona):
        if a["verbo"] not in RAIZ:
            continue
        if a["inicio"] > t:
            break
        v, args = a["verbo"], a["args"]
        dur = max(1e-6, a["fin"] - a["inicio"])
        tt = min(t - a["inicio"], dur)
        k = tt / dur
        if v in ("andar", "entrar", "salir"):
            visible, suelo = True, args.get("suelo", suelo)
            ruta = args["ruta"]
            largo = sum(math.dist(u, w) for u, w in zip(ruta, ruta[1:]))
            s = largo * (suave(k) if v == "andar" else k)
            (x, y), _ = punto_en_ruta(ruta, s)
            rumbo = rumbo_en_ruta(ruta, s)
            if largo < 0.05:
                rumbo = args["angulo_inicial"]
            ang = mezcla_angulo(args["angulo_inicial"], rumbo, suave(tt / 0.3))
            ang = mezcla_angulo(ang, args["angulo_final"], suave((tt - (dur - 0.4)) / 0.4))
            andando = s if t < a["fin"] else None
            if v == "salir" and t >= a["fin"]:
                visible = False
        elif v == "viajar":                       # rides inside a moving object
            x, y = x + args["delta"][0] * suave(k), y + args["delta"][1] * suave(k)
        elif v in ("sentarse", "levantarse"):
            asiento = args["asiento"]
            sentado = suave(k) if v == "sentarse" else 1.0 - suave(k)
        else:
            ang = mezcla_angulo(args["angulo_inicial"], args["angulo_final"], suave(k))
    bajada = max(0.0, CADERA * est - asiento) * sentado
    fx, fy = frente(ang)
    return {"pos": [x - fx * RETROCESO_ASIENTO * sentado, y - fy * RETROCESO_ASIENTO * sentado, suelo - bajada],
            "angulo": ang, "sentado": sentado, "visible": visible, "andando": andando, "escala": est / ALTURA_METARIG}


def cabeza(cal: dict, persona: str, t: float) -> tuple:
    rz = raiz(cal, persona, t)
    return (rz["pos"][0], rz["pos"][1], OJOS * cal["personajes"][persona]["estatura"] + rz["pos"][2])


def objetivo_en(cal: dict, obj: dict, t: float) -> tuple:
    return cabeza(cal, obj["nombre"], t) if obj["tipo"] == "persona" else tuple(obj["pos"])


def angulos_hacia(cal: dict, persona: str, t: float, rz: dict, obj: dict) -> tuple:
    ojo = (rz["pos"][0], rz["pos"][1], OJOS * cal["personajes"][persona]["estatura"] + rz["pos"][2])
    o = objetivo_en(cal, obj, t)
    dx, dy, dz = o[0] - ojo[0], o[1] - ojo[1], o[2] - ojo[2]
    giro = math.degrees((math.atan2(dx, -dy) - rz["angulo"] + math.pi) % (2 * math.pi) - math.pi)
    inclinacion = math.degrees(math.atan2(-dz, math.hypot(dx, dy)))
    return max(-GIRO_MAX, min(GIRO_MAX, giro)), max(-30.0, min(45.0, inclinacion))


def mirada(cal: dict, persona: str, t: float, rz: dict) -> tuple:
    eventos = [a for a in acciones_de(cal, persona) if a["verbo"] in MIRADAS | REINICIAN and a["inicio"] <= t]
    if not eventos:
        return 0.0, 0.0

    def hacia(a):
        return (0.0, 0.0) if a is None or a["verbo"] in REINICIAN else angulos_hacia(cal, persona, t, rz, a["args"]["objetivo"])

    actual, previa = eventos[-1], (eventos[-2] if len(eventos) > 1 else None)
    (g1, i1), (g0, i0) = hacia(actual), hacia(previa)
    k = suave((t - actual["inicio"]) / GIRO_MIRADA)
    return g0 + (g1 - g0) * k, i0 + (i1 - i0) * k


def posturas(cal: dict, persona: str, t: float) -> list:
    """[(gesture, weight)] of the postures that count at t: the latest one set, easing in, and the previous one, easing out."""
    puestas = [a for a in acciones_de(cal, persona) if a["verbo"] == "postura" and a["inicio"] <= t]
    if not puestas:
        return []
    k = suave((t - puestas[-1]["inicio"]) / TRANSICION)
    salida = [(puestas[-1]["args"]["gesto"], k)]
    if len(puestas) > 1 and k < 1:
        salida.append((puestas[-2]["args"]["gesto"], 1 - k))
    return [(g, p) for g, p in salida if g != "ninguna"]


def canales(cal: dict, persona: str, t: float, rz: dict | None = None, con_boca: bool = False) -> dict:
    rz = rz or raiz(cal, persona, t)
    c = dict(BASE)
    for lado in "LR":
        c[f"flexion-muslo.{lado}"] += 90 * rz["sentado"]
        c[f"flexion-rodilla.{lado}"] += 90 * rz["sentado"]
    if rz["andando"] is not None:
        sf = math.sin(rz["andando"] / ZANCADA * math.pi)
        c["flexion-muslo.L"] += 25 * sf
        c["flexion-muslo.R"] -= 25 * sf
        c["flexion-rodilla.L"] += 30 * max(0.0, -sf)
        c["flexion-rodilla.R"] += 30 * max(0.0, sf)
        c["adelantar-brazo.L"] -= 18 * sf
        c["adelantar-brazo.R"] += 18 * sf
    for gesto, peso in posturas(cal, persona, t):
        for canal, valor in GESTOS[gesto].items():
            if canal in CANALES:
                c[canal] += (valor - BASE[canal]) * peso
    for a in acciones_de(cal, persona):
        if not a["inicio"] <= t <= a["fin"]:
            continue
        tt, dur = t - a["inicio"], a["fin"] - a["inicio"]
        if a["verbo"] == "gesto":
            peso = suave(tt / TRANSICION) * (1 - suave((tt - (dur - TRANSICION)) / TRANSICION))
            for canal, valor in GESTOS[a["args"]["gesto"]].items():
                if canal in CANALES:
                    c[canal] += (valor - BASE[canal]) * peso
        elif a["verbo"] in ("dudar", "quieto"):
            amplitud = 3.0 if a["verbo"] == "dudar" else 1.2
            c["giro-torso"] += amplitud * 1.6 * math.sin(2 * math.pi * 0.7 * tt)
            c["inclinacion-torso"] += amplitud * math.sin(2 * math.pi * 0.45 * tt)
        elif a["verbo"] == "hablar" and not con_boca:      # whoever has a mouth talks with the lips, not with the head
            c["inclinacion-cabeza"] += 2.5 * math.sin(2 * math.pi * 1.7 * tt)
    giro, inclinacion = mirada(cal, persona, t, rz)
    torso = giro - math.copysign(GIRO_TORSO_DESDE, giro) if abs(giro) > GIRO_TORSO_DESDE else 0.0
    c["giro-cabeza"] += giro - torso
    c["giro-torso"] += torso
    c["inclinacion-cabeza"] += inclinacion
    return c


def hombro_derecho(rz: dict, estatura: float) -> list:
    a, escala = rz["angulo"], estatura / 1.76
    derecha = (-math.cos(a), -math.sin(a))
    return [rz["pos"][0] + derecha[0] * 0.18 * escala, rz["pos"][1] + derecha[1] * 0.18 * escala,
            rz["pos"][2] + HOMBRO * estatura]


def peso_tramo(a: dict, t: float, sube: float) -> float:
    dur, tt = a["fin"] - a["inicio"], t - a["inicio"]
    sube = min(sube, dur * 0.4)
    return suave(tt / sube) * (1 - suave((tt - (dur - sube)) / sube))


def punto_gesto(gesto: dict, lado: str, fraccion: float):
    """Where the `lado` hand goes in a gesture: its fixed point or, if it has a «trayectoria» (path), the smoothly
    interpolated one at that fraction of the gesture (0 to 1)."""
    tray = gesto.get("trayectoria")
    if not tray:
        return gesto.get(f"mano.{lado}")
    i = 1 if lado == "L" else 2
    if fraccion <= tray[0][0]:
        return tray[0][i]
    for (f0, *p0), (f1, *p1) in zip(tray, tray[1:]):
        if fraccion <= f1:
            k = suave((fraccion - f0) / max(1e-6, f1 - f0))
            return tuple(a + (b - a) * k for a, b in zip(p0[i - 1], p1[i - 1]))
    return tray[-1][i]


def manos(cal: dict, persona: str, t: float, rz: dict | None = None) -> dict:
    """Where each hand («L», «R») goes for the IK and with what weight, from 0 to 1.

    Picking up, putting down, touching and pointing move the right hand and override the gesture; a gesture with hands
    moves both.
    """
    rz = rz or raiz(cal, persona, t)
    est = cal["personajes"][persona]["estatura"]
    hombro = hombro_derecho(rz, est)
    salida = {"L": (hombro, 0.0), "R": (hombro, 0.0)}
    for a in acciones_de(cal, persona):
        if not a["inicio"] <= t <= a["fin"]:
            continue
        if a["verbo"] == "gesto":
            gesto = GESTOS[a["args"]["gesto"]]
            peso = peso_tramo(a, t, TRANSICION)
            fraccion = (t - a["inicio"]) / max(1e-6, a["fin"] - a["inicio"])
            for lado in "LR":
                if f"mano.{lado}" in gesto and salida[lado][1] == 0.0:
                    salida[lado] = (en_el_cuerpo(rz, est, punto_gesto(gesto, lado, fraccion)), peso)
        elif a["verbo"] in ALCANCES:
            if a["verbo"] in ("coger", "dejar"):
                destino = list(a["args"]["pos"])
            elif a["verbo"] == "dar":                 # toward the chest of the receiver
                x, y, z = cabeza(cal, a["args"]["a"], t)
                destino = [x, y, z - 0.35]
            else:
                destino = list(objetivo_en(cal, a["args"]["objetivo"], t))
            if a["verbo"] == "señalar":
                d = [destino[i] - hombro[i] for i in range(3)]
                n = math.sqrt(sum(v * v for v in d)) or 1.0
                destino = [hombro[i] + d[i] / n * 0.62 * est / 1.76 for i in range(3)]
            salida["R"] = (destino, peso_tramo(a, t, 0.5))
    for lado in "LR":                                 # the posture, if nothing else moves that hand
        if salida[lado][1] == 0.0:
            for gesto, peso in posturas(cal, persona, t):
                if f"mano.{lado}" in GESTOS[gesto]:
                    g = GESTOS[gesto]
                    puesta = max((a["inicio"] for a in acciones_de(cal, persona) if a["verbo"] == "postura"
                                  and a["args"]["gesto"] == gesto and a["inicio"] <= t), default=0.0)
                    fase = ((t - puesta) % g["ciclo"]) / g["ciclo"] if "ciclo" in g else 0.0     # cyclic ones repeat
                    salida[lado] = (en_el_cuerpo(rz, est, punto_gesto(g, lado, fase)), peso)
                    break
    return salida


def en_el_cuerpo(rz: dict, estatura: float, punto: tuple) -> list:
    """From body coordinates (x to the character's left, y forward, z up; for 1.76 m) to world coordinates."""
    a, escala = rz["angulo"], estatura / 1.76
    izquierda, delante = (math.cos(a), math.sin(a)), frente(a)
    x, y, z = (v * escala for v in punto)
    return [rz["pos"][0] + izquierda[0] * x + delante[0] * y, rz["pos"][1] + izquierda[1] * x + delante[1] * y,
            rz["pos"][2] + z]


def objetos(cal: dict, t: float) -> dict:
    """Where each object is and who holds it at t; it changes hands halfway through «coger» (pick up) or «dejar» (put
    down) and moves during «mover» (move)."""
    estado = {n: {"pos": list(o["pos"]), "con": o["con"]} for n, o in cal["objetos"].items()}
    for a in cal["acciones"]:
        if a["verbo"] == "mover" and t >= a["inicio"]:
            k = suave(min(1.0, (t - a["inicio"]) / max(1e-6, a["fin"] - a["inicio"])))
            d, h = a["args"]["desde"], a["args"]["hasta"]
            estado[a["args"]["objeto"]]["pos"] = [d[i] + (h[i] - d[i]) * k for i in range(3)]
            continue
        if a["verbo"] not in ("coger", "dejar", "dar") or t < (a["inicio"] + a["fin"]) / 2:
            continue
        o = estado[a["args"]["objeto"]]
        if a["verbo"] == "dar":
            o["con"] = a["args"]["a"]
        elif a["verbo"] == "coger":
            o["con"] = a["persona"]
        else:
            o["con"], o["pos"] = None, list(a["args"]["pos"])
    return estado


def atrezo_en(cal: dict, t: float) -> str | None:
    """The props state at t: the last change that has already started (before the first one, the first one)."""
    cambios = cal.get("atrezo", [])
    actual = cambios[0]["estado"] if cambios else None
    for c in cambios:
        if c["inicio"] <= t:
            actual = c["estado"]
    return actual


def formas_objeto(cal: dict, nombre: str) -> list:
    """Per frame, which form the object takes: «mano» while someone holds it, «dejado» after having been held,
    «reposo» before."""
    salida, cogido = [], False
    for f in range(fotogramas(cal)):
        if objetos(cal, f / FPS)[nombre]["con"]:
            cogido = True
            salida.append("mano")
        else:
            salida.append("dejado" if cogido else "reposo")
    return salida


def prendas(cal: dict, persona: str, t: float) -> list:
    """The garments the person holds in their hands at t through gestures and postures (poses.GESTOS[…]["prenda"])."""
    salida = []
    for a in acciones_de(cal, persona):
        if a["verbo"] == "gesto" and a["inicio"] <= t <= a["fin"]:
            prenda = GESTOS[a["args"]["gesto"]].get("prenda")
            if prenda:
                salida.append(prenda)
    for gesto, peso in posturas(cal, persona, t):
        prenda = GESTOS[gesto].get("prenda")
        if prenda and peso > 0.5 and prenda not in salida:
            salida.append(prenda)
    return salida


def pistas(cal: dict, persona: str, con_boca: bool = False) -> dict:
    raices, valores, pistas_manos = [], {}, {"L": [], "R": []}
    for f in range(fotogramas(cal)):
        t = f / FPS
        rz = raiz(cal, persona, t)
        raices.append(rz)
        for canal, v in canales(cal, persona, t, rz, con_boca).items():
            valores.setdefault(canal, []).append(v)
        for lado, objetivo in manos(cal, persona, t, rz).items():
            pistas_manos[lado].append(objetivo)
    return {"raiz": raices, "canales": valores, "manos": pistas_manos}


DISTANCIA_ROTULO = 2.0   # the label of whoever is closest to the camera would cover the shot


def rotulos_visibles(cal: dict, camaras: dict) -> list:
    """Per shot, which labels show: not those of anyone less than DISTANCIA_ROTULO from the camera at the start."""
    salida = []
    for plano in cal["planos"]:
        cam = camaras[plano["camara"]]
        salida.append({p: math.dist(raiz(cal, p, plano["inicio"])["pos"][:2], cam[:2]) >= DISTANCIA_ROTULO
                       for p in cal["personajes"]})
    return salida
