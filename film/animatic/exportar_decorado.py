"""Exports what the shot list can name in a set, and where nobody can walk, and draws its floor plan (runs inside
Blender).

Usage: Blender -b decorados/<nombre>.blend --python-exit-code 1 --python exportar_decorado.py
Writes decorados/<nombre>.json and decorados/plantas/<nombre>.png. Does not save the .blend.
"""

import json
import sys
from pathlib import Path

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from navegacion import envolvente  # noqa: E402

ALTURA_OBSTACULO = (0.15, 1.6)   # meters: anything occupying part of this height range blocks walking (not the floor, a platform or the ceiling)
HUELLA_TERRENO = 200.0           # m²: a larger footprint is ground to walk on (the hillside), not a piece of furniture


def coleccion(nombre: str):
    c = bpy.data.collections.get(nombre)
    if c is None:
        raise SystemExit(f"el decorado no tiene la colección «{nombre}»")
    return c


def obstaculos() -> list:
    """Floor-plan footprint of every mesh that blocks walking: visible in the render, with some part between 15 cm and
    1.6 m high, and not terrain, a door or a shot-list object (or a part of one: the car moves)."""
    fuera = {o for c in ("Marcas", "Cámaras", "Objetos", "Luces") for o in coleccion(c).all_objects}
    fuera |= {o for c in ("Atrezo", "Prendas") if bpy.data.collections.get(c) for o in bpy.data.collections[c].all_objects}
    ocultas = {c for c in bpy.data.collections if c.hide_render}
    ocultas |= {h for c in ocultas for h in c.children_recursive}
    lista = []
    for o in bpy.context.scene.objects:
        padres, p = set(), o
        while p is not None:
            padres.add(p)
            p = p.parent
        if (o.type != "MESH" or padres & fuera or "puerta" in o.name.casefold() or o.hide_render
                or any(c in ocultas for c in o.users_collection)):
            continue
        esquinas = [o.matrix_world @ Vector(c) for c in o.bound_box]
        if max(p.z for p in esquinas) < ALTURA_OBSTACULO[0] or min(p.z for p in esquinas) > ALTURA_OBSTACULO[1]:
            continue
        poligono = envolvente([(p.x, p.y) for p in esquinas])
        if abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(poligono, poligono[1:] + poligono[:1]))) / 2 > HUELLA_TERRENO:
            continue
        lista.append({"nombre": o.name, "poligono": [[round(x, 3), round(y, 3)] for x, y in poligono]})
    return lista


def datos(nombre: str | None = None) -> dict:
    bpy.context.view_layer.update()          # without this, the matrix_world of newly created objects stays at the origin
    marcas = {}
    for o in coleccion("Marcas").all_objects:
        p = o.matrix_world.translation
        marcas[o.name] = {"pos": [round(p.x, 3), round(p.y, 3), round(p.z, 3)],
                          "angulo": round(o.matrix_world.to_euler().z, 4),
                          "asiento": o.get("asiento"), "puerta": bool(o.get("puerta", False))}
    camaras = {o.name: {"lente": round(o.data.lens, 1)} for o in coleccion("Cámaras").all_objects if o.type == "CAMERA"}
    objetos = {o.name: {"pos": [round(v, 3) for v in o.matrix_world.translation], "movil": bool(o.get("movil", True))}
               for o in coleccion("Objetos").objects if o.parent is None}
    luces = [c.name for c in coleccion("Luces").children]
    return {"nombre": nombre or Path(bpy.data.filepath).stem, "marcas": marcas, "camaras": camaras,
            "objetos": objetos, "luces": luces, "obstaculos": obstaculos(),
            "atrezo": [c.name for c in bpy.data.collections["Atrezo"].children] if bpy.data.collections.get("Atrezo") else []}


def planta(d: dict, ruta: Path) -> None:
    """Orthographic top view with the marks (an arrow showing which way they face) and the labeled cameras."""
    escena = bpy.context.scene
    temporales, ocultos = [], [o for o in escena.objects if o.name.casefold().startswith("techo") and not o.hide_render]
    for o in ocultos:
        o.hide_render = True
    mallas = [o for o in escena.objects if o.type == "MESH" and not o.hide_render]
    puntos = [o.matrix_world @ Vector(c) for o in mallas for c in o.bound_box] or [Vector((-3, -3, 0)), Vector((3, 3, 0))]
    x0, x1 = min(p.x for p in puntos), max(p.x for p in puntos)
    y0, y1 = min(p.y for p in puntos), max(p.y for p in puntos)
    alto = max(p.z for p in puntos) + 1.0

    def texto(cadena: str, pos, angulo: float = 0.0, tam: float = 0.14):
        curva = bpy.data.curves.new(f"planta {cadena}", "FONT")
        curva.body, curva.size, curva.align_x, curva.align_y = cadena, tam, "CENTER", "CENTER"
        obj = bpy.data.objects.new(f"planta {cadena}", curva)
        obj.location, obj.rotation_euler = (pos[0], pos[1], alto - 0.5), (0, 0, angulo)
        escena.collection.objects.link(obj)
        temporales.append(obj)

    def flecha(nombre: str, pos, angulo: float):
        malla = bpy.data.meshes.new(f"planta flecha {nombre}")
        malla.from_pydata([(0, -0.25, 0), (-0.1, 0.05, 0), (0.1, 0.05, 0)], [], [(0, 1, 2)])   # points to local −Y
        obj = bpy.data.objects.new(f"planta flecha {nombre}", malla)
        obj.location, obj.rotation_euler = (pos[0], pos[1], alto - 0.5), (0, 0, angulo)
        escena.collection.objects.link(obj)
        temporales.append(obj)

    for nombre, m in d["marcas"].items():
        flecha(nombre, m["pos"], m["angulo"])
        texto(nombre, (m["pos"][0], m["pos"][1] - 0.32))
    for o in coleccion("Cámaras").all_objects:
        texto(f"[{o.name}]", o.matrix_world.translation)
    datos_cam = bpy.data.cameras.new("planta")
    datos_cam.type, datos_cam.ortho_scale = "ORTHO", max(x1 - x0, y1 - y0) * 1.15
    cam = bpy.data.objects.new("planta", datos_cam)
    cam.location = ((x0 + x1) / 2, (y0 + y1) / 2, alto + 5)
    escena.collection.objects.link(cam)
    temporales.append(cam)
    anterior = escena.camera, escena.render.engine, escena.render.resolution_x, escena.render.resolution_y, escena.render.filepath
    escena.camera = cam
    escena.render.engine = "BLENDER_WORKBENCH"
    escena.render.resolution_x = escena.render.resolution_y = 1600
    escena.render.filepath = str(ruta)
    bpy.ops.render.render(write_still=True)
    escena.camera, escena.render.engine, escena.render.resolution_x, escena.render.resolution_y, escena.render.filepath = anterior
    for o in temporales:
        datos_o = o.data
        bpy.data.objects.remove(o, do_unlink=True)
        if isinstance(datos_o, bpy.types.Curve):
            bpy.data.curves.remove(datos_o)
        elif isinstance(datos_o, bpy.types.Mesh):
            bpy.data.meshes.remove(datos_o)
        elif isinstance(datos_o, bpy.types.Camera):
            bpy.data.cameras.remove(datos_o)
    for o in ocultos:
        o.hide_render = False


def main() -> None:
    base = Path(bpy.data.filepath)
    d = datos()
    base.with_suffix(".json").write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    (base.parent / "plantas").mkdir(exist_ok=True)
    planta(d, base.parent / "plantas" / f"{base.stem}.png")
    print(f"{base.with_suffix('.json').name}: {len(d['marcas'])} marcas, {len(d['camaras'])} cámaras, "
          f"{len(d['objetos'])} objetos, luces {d['luces']}")


if __name__ == "__main__":
    main()
