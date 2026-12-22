"""Mouth shapes for lip sync: the pose of the facial bones of the character models (MPFB "rigify.human" rig)
for each viseme in labios.BOCAS, except "reposo" (rest: the face as is). generar.py turns each one into the
"boca <nombre>" shape key of the face, teeth and tongue; construir.py animates its value with
salida/<cuadro>/labios.json.

XYZ degrees on the local axes of each bone, at the 1.98 m scale of the character models. Axes measured with
personas/explorar_bocas.py (on the Mother): jaw_master X+ opens (lowers the bottom lip ~14 mm per 10°); lip.T.L
and lip.T.L.001 in Z− stretch the corners (~1.5 and ~1.1 mm per 10°) and in Z+ draw them together; lip.B.L in X+
raises the bottom lip (~1.5 mm per 10°). The .R bones take the opposite sign in Z (symmetry). Checked by
pruebas/blender/prueba_bocas.py. The upper lip hangs from the head, not from the jaw
(generar.soltar_labio_superior).
"""


def _comisuras(grados: float) -> dict:
    """+ stretches (e, i), − draws together and pushes forward (o, u)."""
    return {"lip.T.L": (0, 0, -grados), "lip.T.L.001": (0, 0, -grados),
            "lip.T.R": (0, 0, grados), "lip.T.R.001": (0, 0, grados)}


def _labio_inferior(grados: float) -> dict:
    """+ raises the bottom lip (m/b/p, f)."""
    return {"lip.B.L": (grados, 0, 0), "lip.B.R": (grados, 0, 0)}


FORMAS = {
    "a": {"jaw_master": (16, 0, 0)},
    "e": {"jaw_master": (8, 0, 0), **_comisuras(10)},
    "i": {"jaw_master": (4, 0, 0), **_comisuras(13)},
    "o": {"jaw_master": (10, 0, 0), **_comisuras(-7)},
    "u": {"jaw_master": (5, 0, 0), **_comisuras(-10)},
    "mbp": {"jaw_master": (-1, 0, 0), **_labio_inferior(6)},
    "f": {"jaw_master": (3, 0, 0), **_labio_inferior(20)},
    "cons": {"jaw_master": (6, 0, 0)},
}
