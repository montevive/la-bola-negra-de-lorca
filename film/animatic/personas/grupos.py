"""Which metarig bone receives the weights of each MPFB vertex group (without generating the Rigify rig)."""

import re


def destino(nombre: str, huesos: set) -> str | None:
    """The group that `nombre` merges into: itself if it is a bone; the base bone if it is a DEF- of the generated rig
    (without «DEF-» or «.001»); the head for the eye groups; None if it is not a bone group (masks, helpers)."""
    if nombre in huesos:
        return nombre
    if not nombre.startswith("DEF-"):
        return None
    base = re.sub(r"\.001$", "", nombre[4:])
    if base in huesos:
        return base
    if base.startswith("eye"):
        return "spine.006"
    raise ValueError(f"grupo de huesos sin destino en el metarig: {nombre}")
