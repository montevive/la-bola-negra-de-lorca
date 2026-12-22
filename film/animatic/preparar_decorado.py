"""Copies a previs scene as an animatic set: without the box mannequins or the trailer cameras, with the fixed
collections (Marcas, Cámaras, Objetos, Luces/<luz>) and with the origin of each piece at its center.

Usage: Blender -b ../previz/<archivo>.blend --python-exit-code 1 --python preparar_decorado.py -- <escena> <luz> <salida.blend>
Does not touch the previs file: saves a copy to <salida.blend>.
"""

import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector


def centrar_origen(o) -> None:
    """Puts the origin at the center of the piece's bounding box (in previs they were all left at the world origin)."""
    centro = sum((Vector(c) for c in o.bound_box), Vector()) / 8
    if centro.length < 1e-6:
        return
    if o.data.users > 1:
        o.data = o.data.copy()
    o.data.transform(Matrix.Translation(-centro))
    o.matrix_world = o.matrix_world @ Matrix.Translation(centro)


def main() -> None:
    nombre_escena, luz, salida = sys.argv[sys.argv.index("--") + 1:][:3]
    escena = bpy.data.scenes[nombre_escena]
    if bpy.context.window:
        bpy.context.window.scene = escena
    for s in list(bpy.data.scenes):
        if s != escena:
            bpy.data.scenes.remove(s)
    assert len(bpy.data.scenes) == 1, "no se pudieron quitar las otras escenas"
    escena.name = Path(salida).stem
    maniquies = []
    for nombre in [o.name for o in escena.objects]:
        o = bpy.data.objects.get(nombre)          # may already have been deleted, as a child of another mannequin
        # a box mannequin has a head; the Casino armchairs are also empties with parts, but have none
        if o and o.type == "EMPTY" and any(x.name.startswith(o.name + " ") and x.name.endswith(" cabeza")
                                           for x in escena.objects):
            maniquies.append(o.name)
            for h in list(o.children_recursive):
                bpy.data.objects.remove(h, do_unlink=True)
            bpy.data.objects.remove(o, do_unlink=True)
    for o in [o for o in escena.objects if any(o.name.startswith(m + " ") for m in maniquies)]:
        bpy.data.objects.remove(o, do_unlink=True)    # loose parts of a mannequin (the Sister's skirt)
    for o in [o for o in escena.objects if o.type == "CAMERA"]:
        bpy.data.objects.remove(o, do_unlink=True)
    fijas = {}
    for nombre in ("Marcas", "Cámaras", "Objetos", "Luces"):
        fijas[nombre] = bpy.data.collections.get(nombre) or bpy.data.collections.new(nombre)
        if fijas[nombre].name not in escena.collection.children:
            escena.collection.children.link(fijas[nombre])
    variante = bpy.data.collections.new(luz)
    fijas["Luces"].children.link(variante)
    for o in [o for o in escena.objects if o.type == "LIGHT"]:
        for c in list(o.users_collection):
            c.objects.unlink(o)
        variante.objects.link(o)
    for o in escena.objects:
        if o.type == "MESH":
            centrar_origen(o)
    bpy.data.orphans_purge(do_recursive=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(Path(salida).resolve()))
    print(f"{salida}: {len(escena.objects)} objetos")


if __name__ == "__main__":
    main()
