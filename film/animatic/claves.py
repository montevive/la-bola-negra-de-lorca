"""Keyframes with Blender 5 actions (with slots): one curve per property and one value per frame."""

import bpy
from bpy_extras import anim_utils

CONSTANTE, LINEAL = 0, 1          # indices of the Keyframe interpolation enum


def curvas(id_data):
    ad = id_data.animation_data or id_data.animation_data_create()
    if ad.action is None:
        ad.action = bpy.data.actions.new(f"{id_data.name} movimiento")
    if ad.action_slot is None:
        ad.action_slot = ad.action.slots.new(id_type=id_data.id_type, name=id_data.name)
    return anim_utils.action_ensure_channelbag_for_slot(ad.action, ad.action_slot).fcurves


def escribir(id_data, ruta: str, indice: int, valores: list, interpolacion: int = LINEAL, fotogramas: list | None = None):
    fcs = curvas(id_data)
    fc = fcs.find(ruta, index=indice) or fcs.new(ruta, index=indice)
    fc.keyframe_points.clear()
    fc.keyframe_points.add(len(valores))
    marcos = fotogramas or range(1, len(valores) + 1)
    fc.keyframe_points.foreach_set("co", [c for f, v in zip(marcos, valores) for c in (float(f), float(v))])
    fc.keyframe_points.foreach_set("interpolation", [interpolacion] * len(valores))
    fc.update()
