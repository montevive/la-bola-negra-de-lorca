"""Handled clothing, as simulated cloth in the scene (runs inside Blender, from construir.py).

- Garments that get picked up (those with `obj["tela"]` in the set): the object itself is the cloth; its rest shape
  (folded) is the initial state and its attached parts (collar, buttons, fringe) follow it. The «agarre» (grip) group
  is hooked to an empty that follows the right hand of whoever carries it, and its pin weight is animated: held while
  carried and released when put down, and then it falls onto whatever is below.
- Gesture garments (`GESTOS[g]["prenda"]` with a model with `["tela"]` in «Prendas»): one cloth for each time the
  gesture is made, with «agarre.L» and «agarre.R» in both hands, visible only while it lasts.
- They collide with the person holding them and with the nearby set meshes.
- They are baked at build time, only over the span in which the garment is in play; before it the rest shape shows,
  and after it, the last baked frame.
"""

import bpy
from mathutils import Matrix, Vector

import movimiento
from claves import CONSTANTE, escribir
from poses import GESTOS

ANTES, DESPUES = 1.0, 2.0          # s of cloth before it is picked up and after it is put down
RAMPA = 10                         # frames over which the grip goes from free to held (and moves to the hand)
SUELTA = 3                         # frames over which the rest pinning is released, before the grip pulls
# When put down it is laid: over POSAR s the grip goes from the hand to POSAR_ALTO above the spot and POSAR_LEJOS
# farther out (lowered while moving it away from the body, so it lies on top instead of hanging over the edge)
POSAR, POSAR_ALTO, POSAR_LEJOS = 0.8, 0.03, 0.12
SUAVE = 0.5                        # smoothing of the moving cloth (Smooth, after the simulation)
PREAMBULO = 1.0                    # s a gesture garment hangs, hidden, before the gesture starts
CERCA = 0.8                        # m around the garment's path within which collisions are looked for
# Cloths: mass per vertex (kg; with less, air slows them like a feather), Blender stiffnesses, air and minimum
# distance between their own layers (less than the layer spacing of the folded shape: otherwise it gets flung off).
# Calibrated by hanging the shirt from the shoulders: stretches < 1 %, sleeves drop and it does not crease like paper.
# Its rest shape is the flat pattern (doblado.py stores it in the «patron» attribute): it does not remember the folds.
TELAS = {
    "algodon": {"masa": 0.08, "tension": 15.0, "compresion": 15.0, "cizalla": 5.0, "flexion": 0.3, "aire": 1.0,
                "propia": 0.0015},
    "lana": {"masa": 0.12, "tension": 10.0, "compresion": 10.0, "cizalla": 4.0, "flexion": 0.3, "aire": 1.5, "propia": 0.003},
}
# Collision margins (m): they cover the cloth thickness (Solidify), which is not simulated. The garment starts fully
# pinned (nobody has picked it up), so it is not flung off even if it starts inside the margin of what is below
MARGEN_TELA, MARGEN_MUEBLE, MARGEN_PERSONA = 0.003, 0.001, 0.002
ROCE = 30.0                        # friction of the cloth against what it touches (with 8 it slid as on ice)


def _suave(x: float) -> float:
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


def _fotograma(f: int) -> int:
    return f + 1                    # value f of a series goes on frame f + 1 (as in construir.escribir)


def _grupo(obj, nombre: str) -> list:
    g = obj.vertex_groups.get(nombre)
    return [] if g is None else [v.index for v in obj.data.vertices if g.index in [x.group for x in v.groups]]


def _centro(obj, indices: list) -> Vector:
    return obj.matrix_world @ (sum((obj.data.vertices[i].co for i in indices), Vector()) / len(indices))


def _mostrar(obj, visibles: list) -> None:
    """Render only: hidden in the viewport, Blender would not evaluate it and the cloth would not simulate (the preroll)."""
    for o in [obj, *_piezas(obj)]:
        escribir(o, "hide_render", 0, [0.0 if v else 1.0 for v in visibles], CONSTANTE)


def _piezas(obj) -> list:
    """The children attached to the cloth with Surface Deform (collar, buttons, fringe, monogram)."""
    return [h for h in obj.children if any(m.type == "SURFACE_DEFORM" and m.target == obj for m in h.modifiers)]


def _al_principio(obj, mod) -> None:
    while obj.modifiers[0] != mod:
        obj.modifiers.move(list(obj.modifiers).index(mod), list(obj.modifiers).index(mod) - 1)


def _vacio(nombre: str, donde: Vector, coleccion):
    v = bpy.data.objects.new(nombre, None)
    v.location, v.empty_display_size = donde, 0.03
    coleccion.objects.link(v)
    return v


def _enganchar(obj, grupo: str, vacio, reposo: Vector) -> None:
    """Hooks the group to the empty, bound with the empty at `reposo` (the center of the grip in the rest shape): the
    cloth moves by as much as the empty moves away from there."""
    gancho = obj.modifiers.new(f"agarre {grupo}", "HOOK")
    gancho.object, gancho.vertex_group = vacio, grupo
    gancho.matrix_inverse = (obj.matrix_world.inverted() @ Matrix.Translation(reposo)).inverted()
    _al_principio(obj, gancho)


def _seguir_mano(vacio, brazo, lado: str, influencias: list, nombre: str) -> None:
    c = vacio.constraints.new("COPY_LOCATION")
    c.name, c.target, c.subtarget, c.head_tail = nombre, brazo, f"hand.{lado}", 1.0
    escribir(vacio, f'constraints["{nombre}"].influence', 0, influencias)


def _tela(obj, agarres: list, pin: list, f0: int, f1: int, tipo: str, quieta: list | None = None,
          otra: tuple | None = None) -> None:
    """Hooks already in place; adds the animated pin (weight of the grip groups from `pin`; the whole garment from
    `quieta`, while nobody has picked it up; `otra` = (group, series), a second grip added on top) and the cloth, ahead of
    everything else."""
    todos = obj.vertex_groups.new(name="pin")
    todos.add([v.index for v in obj.data.vertices], 0.0, "REPLACE")
    entera = obj.vertex_groups.new(name="entera")
    entera.add([v.index for v in obj.data.vertices], 1.0, "REPLACE")
    union = obj.vertex_groups.new(name="agarres")
    for g in agarres:
        union.add(_grupo(obj, g), 1.0, "REPLACE")
    mezclas = [("pin", "agarres", "SET", pin), ("quieta", "entera", "MAX", quieta or [0.0] * len(pin))]
    if otra:
        mezclas.append(("otra mano", otra[0], "MAX", otra[1]))
    for nombre, grupo, modo, serie in mezclas:
        mezcla = obj.modifiers.new(nombre, "VERTEX_WEIGHT_MIX")
        mezcla.vertex_group_a, mezcla.vertex_group_b, mezcla.mix_mode, mezcla.mix_set = "pin", grupo, modo, "ALL"
        escribir(obj, f'modifiers["{nombre}"].mask_constant', 0, serie)
    tela = obj.modifiers.new("tela", "CLOTH")
    plano = obj.data.attributes.get("patron")
    if plano is not None:       # rest: the flat pattern (otherwise it remembers the folds and does not unfold when hung)
        obj.shape_key_add(name="Basis", from_mix=False)
        clave = obj.shape_key_add(name="patrón", from_mix=False)
        coords = [0.0] * (3 * len(obj.data.vertices))
        plano.data.foreach_get("vector", coords)
        clave.data.foreach_set("co", coords)
        clave.value = 0.0       # (created with value 1: it would deform the mesh instead of being only the rest shape of the cloth)
        tela.settings.rest_shape_key = clave
    datos = TELAS[tipo]
    s, c = tela.settings, tela.collision_settings
    s.quality, s.mass, s.air_damping = 10, datos["masa"], datos["aire"]
    s.tension_stiffness, s.compression_stiffness = datos["tension"], datos["compresion"]
    s.shear_stiffness, s.bending_stiffness = datos["cizalla"], datos["flexion"]
    s.vertex_group_mass, s.pin_stiffness = "pin", 1.0
    c.collision_quality, c.distance_min = 4, MARGEN_TELA
    c.use_self_collision, c.self_distance_min = True, datos["propia"]
    tela.point_cache.frame_start, tela.point_cache.frame_end = _fotograma(f0), _fotograma(f1)
    suave = obj.modifiers.new("suave", "SMOOTH")      # removes the jaggedness of the mesh; does not change the vertices (the parts
    suave.iterations = 3                             # attached with Surface Deform remain valid); no effect on a still mesh
    escribir(obj, 'modifiers["suave"].factor', 0, [SUAVE * (1.0 - q) for q in (quieta or [0.0] * len(pin))])
    orden = [m for m in obj.modifiers if m.type == "HOOK"] + [obj.modifiers[n] for n, *_ in mezclas] + [tela, suave]
    for m in reversed(orden):
        _al_principio(obj, m)


def _colisiones(objetos_quitar: set, zona: tuple, personas: list) -> None:
    """Collision on the set meshes whose bounding box falls in the zone and on those of the persons (which deform)."""
    (x0, y0, z0), (x1, y1, z1) = zona
    reparto = bpy.data.collections.get("Reparto")
    for o in bpy.context.scene.objects:
        if (o.type != "MESH" or o in objetos_quitar or o.get("tela") or (o.parent and o.parent.get("tela"))
                or any(m.type in ("CLOTH", "COLLISION", "SURFACE_DEFORM") for m in o.modifiers)):     # (nor other cloths)
            continue                            # (parts attached to a cloth do not collide with it: it would be a cycle)
        es_persona = o in personas
        if not es_persona:
            del_reparto = reparto is not None and o.name in reparto.all_objects
            oculto = not o.visible_get() and not o.animation_data          # props show according to the state
            if del_reparto or oculto:
                continue
            caja = [o.matrix_world @ Vector(c) for c in o.bound_box]
            if (max(p.x for p in caja) < x0 or min(p.x for p in caja) > x1 or max(p.y for p in caja) < y0
                    or min(p.y for p in caja) > y1 or max(p.z for p in caja) < z0 or min(p.z for p in caja) > z1):
                continue
        o.modifiers.new("choque", "COLLISION")
        o.collision.thickness_outer, o.collision.cloth_friction = (MARGEN_PERSONA if es_persona else MARGEN_MUEBLE), ROCE


def _zona(puntos: list) -> tuple:
    return (Vector((min(p.x for p in puntos) - CERCA, min(p.y for p in puntos) - CERCA, min(p.z for p in puntos) - CERCA)),
            Vector((max(p.x for p in puntos) + CERCA, max(p.y for p in puntos) + CERCA, max(p.z for p in puntos) + CERCA)))


def _mallas(brazo) -> list:
    return [c for c in brazo.children_recursive if c.type == "MESH"]


def _tramos(serie: list) -> list:
    """The [start, end] spans (frame indices) where the series is true."""
    salida, inicio = [], None
    for f, v in enumerate(serie + [False]):
        if v and inicio is None:
            inicio = f
        elif not v and inicio is not None:
            salida.append((inicio, f - 1))
            inicio = None
    return salida


def _cogidas(cal: dict, brazos: dict, coleccion, total: int) -> list:
    hechas = []
    estados = None
    for nombre in cal["objetos"]:
        obj = bpy.data.objects.get(nombre)
        if obj is None or not obj.get("tela") or obj.type != "MESH":
            continue
        estados = estados or [movimiento.objetos(cal, f / movimiento.FPS) for f in range(total)]
        portadores = [e[nombre]["con"] for e in estados]
        tramos = _tramos([p is not None for p in portadores])
        if not tramos:
            continue
        # the one with a grip per hand (the shirt) hangs from the right shoulder, and the left hand holds it too while
        # making a two-handed gesture (holding it up to the light); the scarf, from its center grip
        grupo = "agarre.R" if obj.vertex_groups.get("agarre.R") else "agarre"
        agarre = _grupo(obj, grupo)
        vacio = _vacio(f"{nombre} {grupo}", _centro(obj, agarre), coleccion)
        pin = [0.0] * total
        for i, j in tramos:
            for f in range(i, j + 1):                            # the hand reaches the garment at i; from then on it holds it
                pin[f] = max(pin[f], _suave((f - i + 1) / RAMPA))
        sitio, posar = [tuple(_centro(obj, agarre))] * total, [1.0] * total
        n = round(POSAR * movimiento.FPS)
        for i, j in tramos:
            if j + 1 < total and portadores[j + 1] is None:
                bpy.context.scene.frame_set(_fotograma(max(i, j - n + 1)))
                brazo = brazos[portadores[j]][0]
                mano = brazo.matrix_world @ brazo.pose.bones["hand.R"].tail
                sitio_dejar = Vector(estados[j + 1][nombre]["pos"])
                lejos = (sitio_dejar - mano) * Vector((1, 1, 0))
                lejos = lejos.normalized() * POSAR_LEJOS if lejos.length > 1e-3 else Vector()
                destino = tuple(sitio_dejar + lejos + Vector((0.0, 0.0, POSAR_ALTO)))
                for f in range(max(i, j - n + 1), total):
                    sitio[f] = destino
                for f in range(max(i, j - n + 1), j + 1):
                    posar[f] = (j - f) / n
        for k in range(3):
            escribir(vacio, "location", k, [c[k] for c in sitio], CONSTANTE)
        for p in sorted({p for p in portadores if p}):        # the grip goes from its spot to the hand along the ramp, without jumps
            influencia = [posar[f] if portadores[f] == p else 0.0 for f in range(total)]
            for i, _j in tramos:
                if portadores[i] == p:
                    for f in range(i, min(total, i + SUELTA + RAMPA)):   # after releasing the rest pinning
                        influencia[f] = min(influencia[f], _suave((f - i - SUELTA + 1) / RAMPA))
            _seguir_mano(vacio, brazos[p][0], "R", influencia, f"con {p}")
        _enganchar(obj, grupo, vacio, _centro(obj, agarre))
        otra = None
        if obj.vertex_groups.get("agarre.L"):
            izquierda = [1.0 if p and movimiento.manos(cal, p, f / movimiento.FPS)["L"][1] > 0.5 else 0.0
                         for f, p in enumerate(portadores)]
            suave = [min(1.0, sum(izquierda[max(0, f - RAMPA):f + 1]) / RAMPA) for f in range(total)]
            agarre_l = _grupo(obj, "agarre.L")
            vacio_l = _vacio(f"{nombre} agarre.L", _centro(obj, agarre_l), coleccion)
            for p in sorted({p for p in portadores if p}):
                _seguir_mano(vacio_l, brazos[p][0], "L", [1.0 if portadores[f] == p and suave[f] > 0 else 0.0
                                                          for f in range(total)], f"con {p}")
            _enganchar(obj, "agarre.L", vacio_l, _centro(obj, agarre_l))
            otra = ("agarre.L", suave)
        f0 = max(0, tramos[0][0] - RAMPA - round(ANTES * movimiento.FPS))
        f1 = min(total - 1, tramos[-1][1] + round(DESPUES * movimiento.FPS))
        quieta = [1.0 - _suave((f - tramos[0][0] + 1) / SUELTA) if f >= tramos[0][0] else 1.0 for f in range(total)]
        _tela(obj, [grupo], pin, f0, f1, obj.get("tela") if obj.get("tela") in TELAS else "algodon", quieta, otra)
        recorrido = [Vector(e[nombre]["pos"]) for e in estados[f0:f1 + 1]]
        _colisiones({obj, *obj.children_recursive}, _zona(recorrido),
                    [m for p in {p for p in portadores if p} for m in _mallas(brazos[p][0])])
        hechas.append(obj)
    return hechas


def _de_gestos(cal: dict, brazos: dict, coleccion, total: int) -> list:
    hechas = []
    escena = bpy.context.scene
    for persona, (brazo, _rotulo) in brazos.items():
        series = [movimiento.prendas(cal, persona, f / movimiento.FPS) for f in range(total)]
        for prenda in sorted({p for s in series for p in s}):
            modelo = bpy.data.objects.get(prenda)
            if modelo is None or not modelo.get("tela"):
                continue
            if not (_grupo(modelo, "agarre.L") and _grupo(modelo, "agarre.R")):
                print(f"aviso: la prenda de gesto «{prenda}» no tiene agarre.L y agarre.R: sin tela")
                continue
            for k, (i, j) in enumerate(_tramos([prenda in s for s in series])):
                escena.frame_set(_fotograma(i))
                manos = {lado: brazo.matrix_world @ brazo.pose.bones[f"hand.{lado}"].tail for lado in ("L", "R")}
                copia = _copiar(modelo, f"{persona} {prenda} {k + 1}", coleccion)
                # the pattern spread out at hand height: the pattern's +x (agarre.L) toward the left hand, the collar between the
                # hands and the body of the garment forward
                hacia_l = (manos["L"] - manos["R"]).normalized()
                delante = (manos["L"] + manos["R"]) / 2 - brazo.matrix_world.translation    # from the body to the hands
                delante.z = 0.0
                delante = (delante - hacia_l * delante.dot(hacia_l)).normalized()
                ejes = Matrix((hacia_l, -delante, hacia_l.cross(-delante))).transposed()
                copia.matrix_world = Matrix.LocRotScale((manos["L"] + manos["R"]) / 2, ejes.to_quaternion(), (1, 1, 1))
                bpy.context.view_layer.update()
                for lado in ("L", "R"):
                    centro = _centro(copia, _grupo(copia, f"agarre.{lado}"))
                    v = _vacio(f"{copia.name} agarre.{lado}", centro, coleccion)
                    _seguir_mano(v, brazo, lado, [0.0 if f < i else 1.0 for f in range(total)], "mano")
                    _enganchar(copia, f"agarre.{lado}", v, centro)
                # hidden preroll: the cloth hangs still from the grips before the gesture (it may fall before frame 1: the bake
                # allows it), and when the gesture starts it already hangs from the hands
                _tela(copia, ["agarre.L", "agarre.R"], [1.0] * total, i - round(PREAMBULO * movimiento.FPS), j,
                      copia.get("tela") if copia.get("tela") in TELAS
                      else "algodon")
                _mostrar(copia, [i <= f <= j for f in range(total)])
                manos_serie = []
                for f in range(i, j + 1, 6):
                    escena.frame_set(_fotograma(f))
                    manos_serie += [brazo.matrix_world @ brazo.pose.bones[f"hand.{lado}"].tail for lado in ("L", "R")]
                _colisiones({copia, *copia.children_recursive}, _zona(manos_serie), _mallas(brazo))
                hechas.append(copia)
    return hechas


def _copiar(modelo, nombre: str, coleccion):
    """Copy of the model garment with its parts, reattached to the copy (with the same flat shape)."""
    copia = modelo.copy()
    copia.data = modelo.data.copy()
    copia.name, copia.hide_render, copia.hide_viewport = nombre, False, False
    copia.animation_data_clear()
    coleccion.objects.link(copia)
    for hija in _piezas(modelo):
        otra = hija.copy()
        otra.name, otra.hide_render, otra.hide_viewport = f"{nombre} {hija.name.removeprefix(modelo.name).strip()}", False, False
        coleccion.objects.link(otra)
        otra.parent, otra.matrix_parent_inverse = copia, Matrix()
        sd = next(m for m in otra.modifiers if m.type == "SURFACE_DEFORM")
        sd.target = copia
        bpy.context.view_layer.update()
        with bpy.context.temp_override(object=otra, active_object=otra):
            if sd.is_bound:
                bpy.ops.object.surfacedeform_bind(modifier=sd.name)          # unbinds
            bpy.ops.object.surfacedeform_bind(modifier=sd.name)              # and binds to the copy
    return copia


def revisar() -> list:
    """Removes the cloth flag (with a warning) from anything that cannot be cloth: no mesh or no grip group. It is then
    treated as a rigid object. Runs before moving the objects."""
    quitadas = []
    for o in bpy.data.objects:
        if not o.get("tela"):
            continue
        es_prenda = o.parent is None or o.parent.get("tela") is None
        grupos = {"agarre", "agarre.R", "agarre.L"} & {g.name for g in o.vertex_groups} if o.type == "MESH" else set()
        if es_prenda and not grupos:
            print(f"aviso: «{o.name}» está marcada como tela pero no tiene grupo de agarre: va rígida")
            del o["tela"]
            quitadas.append(o.name)
    return quitadas


def preparar(cal: dict, brazos: dict, coleccion) -> list:
    """Creates the cloths of the scene and bakes them. Returns the objects with cloth."""
    total = movimiento.fotogramas(cal)
    telas = _cogidas(cal, brazos, coleccion, total) + _de_gestos(cal, brazos, coleccion, total)
    escena = bpy.context.scene
    for obj in telas:
        tela = next(m for m in obj.modifiers if m.type == "CLOTH")
        escena.frame_set(tela.point_cache.frame_start)
        with bpy.context.temp_override(scene=escena, active_object=obj, object=obj, point_cache=tela.point_cache):
            bpy.ops.ptcache.bake(bake=True)
    escena.frame_set(1)
    return telas
