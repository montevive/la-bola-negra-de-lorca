"""Builds the Blender scene of a play scene from its timeline (runs inside Blender).

Usage: Blender -b decorados/<decorado>.blend --python-exit-code 1 --python construir.py -- <calendario.json> <salida.blend>
     [--eevee] [--sin-rotulos] [--personas] [--tam 854x480]
"""

import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import bpy  # noqa: E402

import maniqui  # noqa: E402
from claves import CONSTANTE, LINEAL, curvas, escribir  # noqa: E402,F401
import movimiento  # noqa: E402
import personas  # noqa: E402
import telas_escena  # noqa: E402
from poses import CANALES  # noqa: E402

ENCORVADO = 20.0                  # extra degrees of inclinacion-torso (torso lean) for the "encorvado" (stooped) figure


def desenrollar(valores: list) -> list:
    salida = [valores[0]]
    for v in valores[1:]:
        salida.append(salida[-1] + (v - salida[-1] + math.pi) % (2 * math.pi) - math.pi)
    return salida


def mover(arm, pista: dict, encorvado: bool) -> None:
    raices = pista["raiz"]
    for i in range(3):
        escribir(arm, "location", i, [r["pos"][i] for r in raices])
        escribir(arm, "scale", i, [r["escala"] if r["visible"] else 1e-4 for r in raices], CONSTANTE)
    arm.rotation_mode = "XYZ"
    escribir(arm, "rotation_euler", 2, desenrollar([r["angulo"] for r in raices]))
    por_hueso: dict = {}
    for canal, valores in pista["canales"].items():
        hueso, eje, signo = CANALES[canal]
        ejes = por_hueso.setdefault(hueso, [[0.0] * len(valores) for _ in range(3)])
        for f, v in enumerate(valores):
            ejes[eje][f] += math.radians(v) * signo
    if encorvado:
        hueso, eje, signo = CANALES["inclinacion-torso"]
        por_hueso[hueso][eje] = [v + math.radians(ENCORVADO) * signo for v in por_hueso[hueso][eje]]
    for hueso, ejes in por_hueso.items():
        arm.pose.bones[hueso].rotation_mode = "XYZ"
        for eje in range(3):
            if any(ejes[eje]):
                escribir(arm, f'pose.bones["{hueso}"].rotation_euler', eje, ejes[eje])
    for lado, objetivos in pista["manos"].items():          # maniqui.crear (or personas.crear) creates the IK and its empties
        vacio = bpy.data.objects[f"{arm.name} mano.{lado}"]
        for i in range(3):
            escribir(vacio, "location", i, [m[0][i] for m in objetivos])
        escribir(arm, f'pose.bones["forearm.{lado}"].constraints["IK"].influence', 0, [m[1] for m in objetivos])


def animar_labios(persona: str, pesos: dict, coleccion) -> int:
    """Animates, frame by frame, the value of the "boca <x>" shape keys on the character's meshes with the weights
    from labios.json. Mouth shapes the mesh does not have are skipped. Returns how many curves it created."""
    curvas = 0
    for o in coleccion.objects:
        if o.type != "MESH" or not o.name.startswith(f"{persona} ") or not o.data.shape_keys:
            continue
        claves = o.data.shape_keys
        for boca, serie in pesos.items():
            if f"boca {boca}" in claves.key_blocks:
                escribir(claves, f'key_blocks["boca {boca}"].value', 0, serie)
                curvas += 1
    return curvas


def mover_objetos(cal: dict, brazos: dict) -> None:
    estados = [movimiento.objetos(cal, f / movimiento.FPS) for f in range(movimiento.fotogramas(cal))]
    for nombre in cal["objetos"]:
        obj = bpy.data.objects.get(nombre)
        portadores = sorted({e[nombre]["con"] for e in estados if e[nombre]["con"]})
        se_mueve = len({tuple(e[nombre]["pos"]) for e in estados}) > 1
        if obj is None or not (portadores or se_mueve) or obj.get("tela"):        # telas_escena moves the cloth
            continue
        for i in range(3):
            escribir(obj, "location", i, [e[nombre]["pos"][i] for e in estados], CONSTANTE)
        for p in portadores:
            c = obj.constraints.new("COPY_LOCATION")
            c.name, c.target, c.subtarget, c.head_tail = f"con {p}", brazos[p][0], "hand.R", 1.0
            escribir(obj, f'constraints["con {p}"].influence', 0,
                     [1.0 if e[nombre]["con"] == p else 0.0 for e in estados], CONSTANTE)


def mostrar(obj, visibles: list) -> None:
    """Animates, frame by frame, whether an object is seen (render and viewport), with its bound pieces (Surface Deform)."""
    for o in [obj, *telas_escena._piezas(obj)]:
        for ruta in ("hide_render", "hide_viewport"):
            escribir(o, ruta, 0, [0.0 if v else 1.0 for v in visibles], CONSTANTE)


def atrezo(cal: dict) -> int:
    """Each object in the "Atrezo" (props) collection is visible in the frames where the state is one of its own."""
    raiz = bpy.data.collections.get("Atrezo")
    if raiz is None:
        return 0
    estados = [movimiento.atrezo_en(cal, f / movimiento.FPS) for f in range(movimiento.fotogramas(cal))]
    suyos: dict = {}
    for c in raiz.children:
        for o in c.all_objects:
            suyos.setdefault(o, set()).add(c.name)
    for o, nombres in suyos.items():
        mostrar(o, [e in nombres for e in estados])
    return len(suyos)


def formas(cal: dict) -> int:
    """Objects with "<nombre> (mano)" / "(dejado)" variants (their children) show the right one in each frame."""
    n = 0
    for nombre in cal["objetos"]:
        principal = bpy.data.objects.get(nombre)
        variantes = {f: bpy.data.objects.get(f"{nombre} ({f})") for f in ("mano", "dejado")}
        if principal is None or not any(variantes.values()):
            continue
        serie = [f if variantes.get(f) else "reposo" for f in movimiento.formas_objeto(cal, nombre)]
        if principal.get("tela"):                       # the cloth is always visible; its rigid shapes, never
            serie = ["reposo"] * len(serie)
        mostrar(principal, [f == "reposo" for f in serie])
        for forma, o in variantes.items():
            if o is not None:
                mostrar(o, [f == forma for f in serie])
        n += 1
    return n


def prendas_de_gestos(cal: dict, brazos: dict, coleccion) -> int:
    """One copy of each gesture garment per person who uses it, between their hands and rotated with them, visible
    only while the gesture or posture lasts."""
    n = 0
    total = movimiento.fotogramas(cal)
    for persona, (arm, _rotulo) in brazos.items():
        series = [movimiento.prendas(cal, persona, f / movimiento.FPS) for f in range(total)]
        for prenda in sorted({p for s in series for p in s}):
            modelo = bpy.data.objects.get(prenda)
            if modelo is None:
                print(f"aviso: el decorado no tiene la prenda «{prenda}» ({persona})")
                continue
            if modelo.get("tela"):                      # for this one, a cloth for each time: telas_escena
                continue
            copia = modelo.copy()
            copia.name = f"{persona} {prenda}"
            coleccion.objects.link(copia)
            for lado, influencia in (("R", 1.0), ("L", 0.5)):          # the second one moves it to the midpoint between the hands
                c = copia.constraints.new("COPY_LOCATION")
                c.target, c.influence = bpy.data.objects[f"{arm.name} mano.{lado}"], influencia
            copia.constraints.new("COPY_ROTATION").target = arm
            visibles = [prenda in s for s in series]
            mostrar(copia, visibles)
            for hija in modelo.children:                            # the tape and the needle: copy() does not copy children
                otra = hija.copy()
                otra.name = f"{persona} {hija.name}"
                coleccion.objects.link(otra)
                otra.parent = copia
                mostrar(otra, visibles)
            n += 1
    return n


def planos(cal: dict, escena, brazos: dict) -> None:
    for m in list(escena.timeline_markers):
        escena.timeline_markers.remove(m)
    marcos, giros = [], []
    for plano in cal["planos"]:
        f = round(plano["inicio"] * movimiento.FPS) + 1
        cam = bpy.data.objects[plano["camara"]]
        escena.timeline_markers.new(f"P{plano['n']}", frame=f).camera = cam
        marcos.append(f)
        giros.append(cam.matrix_world.to_euler())
    escena.camera = bpy.data.objects[cal["planos"][0]["camara"]]
    camaras = {p["camara"]: tuple(bpy.data.objects[p["camara"]].matrix_world.translation) for p in cal["planos"]}
    visibles = movimiento.rotulos_visibles(cal, camaras)
    for persona, (_arm, rotulo) in brazos.items():
        if rotulo:
            for i in range(3):
                escribir(rotulo, "rotation_euler", i, [g[i] for g in giros], CONSTANTE, marcos)
                escribir(rotulo, "scale", i, [1.0 if v[persona] else 0.0 for v in visibles], CONSTANTE, marcos)


def luces(variante: str) -> None:
    for hija in bpy.data.collections["Luces"].children:
        hija.hide_render = hija.hide_viewport = hija.name != variante


def ajustes(escena, eevee: bool, tam: tuple) -> None:
    r = escena.render
    r.resolution_x, r.resolution_y = tam
    if eevee:
        r.engine = "BLENDER_EEVEE"
    else:
        r.engine = "BLENDER_WORKBENCH"
        s = escena.display.shading
        s.light, s.color_type, s.show_shadows, s.show_cavity = "STUDIO", "MATERIAL", True, True
    r.resolution_percentage = 100
    r.image_settings.file_format = "PNG"


def crear_persona(persona: str, datos: dict, coleccion, rotulos: bool, con_personas: bool) -> tuple:
    """The character model if requested (--personas) and the cast gives it one; otherwise, the mannequin."""
    if con_personas and datos.get("modelo"):
        return personas.crear(persona, datos, coleccion, rotulos)
    return maniqui.crear(persona, datos, coleccion, rotulos)


def montar_escena(cal: dict, eevee: bool = False, rotulos: bool = True, tam: tuple = (1280, 720),
                  personas_: bool = False, labios: dict | None = None) -> dict:
    escena = bpy.context.scene
    escena.render.fps = movimiento.FPS
    escena.frame_start, escena.frame_end = 1, movimiento.fotogramas(cal)
    luces(cal["luz"])
    coleccion = bpy.data.collections.new("Reparto")
    escena.collection.children.link(coleccion)
    brazos = {}
    for persona, datos in cal["personajes"].items():
        arm, rotulo = crear_persona(persona, datos, coleccion, rotulos, personas_)
        mover(arm, movimiento.pistas(cal, persona, con_boca=bool(personas_ and datos.get("modelo"))),
              datos.get("figura") == "encorvado")
        brazos[persona] = (arm, rotulo)
        if personas_ and labios and persona in labios:
            animar_labios(persona, labios[persona], coleccion)
    telas_escena.revisar()
    mover_objetos(cal, brazos)
    atrezo(cal)
    formas(cal)
    prendas_de_gestos(cal, brazos, coleccion)
    planos(cal, escena, brazos)
    ajustes(escena, eevee, tam)
    telas = telas_escena.preparar(cal, brazos, coleccion)
    if telas:
        print(f"telas horneadas: {', '.join(o.name for o in telas)}")
    return brazos


def main() -> None:
    args = sys.argv[sys.argv.index("--") + 1:]
    cal = json.loads(Path(args[0]).read_text(encoding="utf-8"))
    tam = tuple(int(x) for x in args[args.index("--tam") + 1].split("x")) if "--tam" in args else (1280, 720)
    ruta_labios = Path(args[0]).with_name("labios.json")
    labios = json.loads(ruta_labios.read_text(encoding="utf-8")) if "--personas" in args and ruta_labios.exists() else None
    montar_escena(cal, eevee="--eevee" in args, rotulos="--sin-rotulos" not in args, tam=tam,
                  personas_="--personas" in args, labios=labios)
    bpy.ops.wm.save_as_mainfile(filepath=str(Path(args[1]).resolve()))
    print(f"{args[1]}: {len(cal['personajes'])} personajes, {len(cal['planos'])} planos, {bpy.context.scene.frame_end} fotogramas")


if __name__ == "__main__":
    main()
