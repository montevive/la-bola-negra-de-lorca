"""Mannequin poses as meaningful channels (degrees), and how they map to bones of Rigify's «Basic Human» metarig.

Data only: imported by movimiento.py and construir.py (Blender's Python). The mannequin faces −Y and its left is +X.
The signs are checked with pruebas/blender/prueba_calibracion.py.
"""

# channel: (bone, axis of its XYZ Euler rotation, sign)
CANALES = {
    "flexion-muslo.L": ("thigh.L", 0, -1), "flexion-muslo.R": ("thigh.R", 0, -1),           # + moves the knee forward
    "flexion-rodilla.L": ("shin.L", 0, 1), "flexion-rodilla.R": ("shin.R", 0, 1),            # + bends the knee
    "adelantar-brazo.L": ("upper_arm.L", 0, 1), "adelantar-brazo.R": ("upper_arm.R", 0, 1),  # + brings the arm forward
    "bajar-brazo.L": ("upper_arm.L", 2, -1), "bajar-brazo.R": ("upper_arm.R", 2, 1),         # + lowers it toward the side
    "flexion-codo.L": ("forearm.L", 0, 1), "flexion-codo.R": ("forearm.R", 0, 1),            # + bends the elbow
    "giro-cabeza": ("spine.006", 1, 1), "inclinacion-cabeza": ("spine.006", 0, 1),           # + left / + down
    "giro-torso": ("spine.003", 1, 1), "inclinacion-torso": ("spine.002", 0, 1),             # + left / + forward
}

# Standing, at rest: the metarig arms come out in an A shape; they are lowered to the sides
BASE = {canal: 0.0 for canal in CANALES} | {"bajar-brazo.L": 55.0, "bajar-brazo.R": 55.0,
                                            "flexion-codo.L": 8.0, "flexion-codo.R": 8.0}

# Gestures. The arms are not set with angles (with the arm lowered, the metarig's Euler rotations are unreadable):
# each gesture says where the hands go, in meters relative to the feet of a 1.76 m person (x to their left, y forward,
# z up), and IK takes the arms there. The arm is 0.48 m long from a shoulder at (±0.18, −0.03, 1.40).
# Head and torso are still channels in degrees.
GESTOS = {
    "brazos-cruzados": {"mano.L": (-0.04, 0.15, 1.17), "mano.R": (0.04, 0.15, 1.17)},
    "manos-bolsillos": {"mano.L": (0.20, 0.04, 0.95), "mano.R": (-0.20, 0.04, 0.95)},
    "cabeza-baja": {"inclinacion-cabeza": 35, "inclinacion-torso": 8},
    "manos-en-la-cara": {"mano.L": (0.05, 0.13, 1.55), "mano.R": (-0.05, 0.13, 1.55), "inclinacion-cabeza": 25},
    "apoyarse": {"mano.L": (0.22, 0.35, 0.95), "mano.R": (-0.22, 0.35, 0.95), "inclinacion-torso": 25},
    "quitarse-guantes": {"mano.L": (0.05, 0.25, 1.10), "mano.R": (-0.08, 0.27, 1.12), "inclinacion-cabeza": 20},
    "abrazar": {"mano.L": (0.15, 0.40, 1.30), "mano.R": (-0.15, 0.40, 1.30)},
    "leer-periodico": {"mano.L": (0.20, 0.35, 1.20), "mano.R": (-0.20, 0.35, 1.20), "inclinacion-cabeza": 20},
    # looking at a garment against the light: held by the shoulders, to the character's left at shoulder height (it
    # hangs full length beside them, not over the table, and does not cover the face), with the head turned toward it
    "mirar-al-trasluz": {"mano.L": (0.50, 0.25, 1.55), "mano.R": (0.18, 0.25, 1.55), "inclinacion-cabeza": -5,
                         "giro-cabeza": 25},
    "doblar-periodico": {"mano.L": (0.10, 0.28, 1.12), "mano.R": (-0.10, 0.28, 1.12), "inclinacion-cabeza": 25},
    "tumbado": {"inclinacion-torso": -40, "inclinacion-cabeza": 15, "mano.L": (0.12, 0.25, 0.85),
                "mano.R": (-0.12, 0.25, 0.85)},                         # in the deck chair, with the blanket up to the chin
    "teclado": {"mano.L": (0.20, 0.42, 1.22), "mano.R": (-0.20, 0.42, 1.22), "inclinacion-cabeza": 15},   # seated at the piano
    "abrocharse": {"mano.L": (0.03, 0.17, 1.12), "mano.R": (-0.03, 0.17, 1.10), "inclinacion-cabeza": 25},
    "cara-arriba": {"inclinacion-cabeza": -35, "inclinacion-torso": -5},                       # snow on the face
    "mano-arriba": {"mano.R": (-0.22, 0.15, 1.85)},                                           # hand wave
    "mirarse-manos": {"mano.L": (0.08, 0.26, 1.08), "mano.R": (-0.08, 0.26, 1.08), "inclinacion-cabeza": 40},
    # With a garment: a set model («Prendas» collection) visible while the gesture lasts, between the hands
    # doblar-ropa (fold clothes): pick from the pile, lift, two shakes, rest on the table (with the torso leaning), bring
    # the right half over the left and let go. «trayectoria» (path): (fraction of the gesture, mano.L, mano.R)
    "doblar-ropa": {"mano.L": (0.14, 0.30, 1.00), "mano.R": (-0.14, 0.30, 1.00), "inclinacion-cabeza": 25,
                    "inclinacion-torso": 12, "prenda": "camisa doblándose",
                    "trayectoria": [(0.00, (0.14, 0.30, 1.00), (-0.14, 0.30, 1.00)),
                                    (0.15, (0.20, 0.30, 1.30), (-0.20, 0.30, 1.30)),
                                    (0.25, (0.20, 0.36, 1.16), (-0.20, 0.36, 1.16)),
                                    (0.35, (0.20, 0.30, 1.32), (-0.20, 0.30, 1.32)),
                                    (0.45, (0.20, 0.36, 1.16), (-0.20, 0.36, 1.16)),
                                    (0.62, (0.18, 0.40, 0.96), (-0.18, 0.40, 0.96)),
                                    (0.82, (0.18, 0.40, 0.96), (0.08, 0.38, 1.00)),
                                    (1.00, (0.10, 0.30, 1.04), (-0.10, 0.30, 1.04))]},
    # sewing: the left hand holds the shirt collar on the lap, the right goes back and forth with the needle («ciclo» s)
    "coser": {"mano.L": (0.06, 0.26, 1.07), "mano.R": (-0.08, 0.27, 1.07), "inclinacion-cabeza": 40,
              "prenda": "camisa cosiéndose", "ciclo": 1.6,
              "trayectoria": [(0.0, (0.06, 0.26, 1.07), (-0.08, 0.27, 1.07)),
                              (0.5, (0.06, 0.26, 1.07), (-0.20, 0.32, 1.18)),
                              (1.0, (0.06, 0.26, 1.07), (-0.08, 0.27, 1.07))]},
}
