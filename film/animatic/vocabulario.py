"""Closed vocabulary of the shot list: which verbs exist, which arguments they take and how long they last by default.

Argument types: marca (mark), puerta (a mark with a door), objeto (object), objetivo (mark, object or person) and
gesto (gesture). A number at the end of an action sets its total duration in seconds.
"""

VERBOS: dict[str, dict] = {
    "andar":      {"args": ["marca"], "duracion": None},        # None: the timeline computes it from the distance
    "sentarse":   {"args": [], "duracion": 1.0},
    "levantarse": {"args": [], "duracion": 1.0},
    "mirar":      {"args": ["objetivo"], "duracion": 0.5},
    "girarse":    {"args": ["objetivo"], "duracion": 0.8},
    "coger":      {"args": ["objeto"], "duracion": 1.2},
    "dejar":      {"args": ["objeto", "marca"], "duracion": 1.2},
    "tocar":      {"args": ["objetivo"], "duracion": 1.0},
    "señalar":    {"args": ["objetivo"], "duracion": 1.5},
    "entrar":     {"args": ["puerta"], "duracion": None},
    "salir":      {"args": ["puerta"], "duracion": None},
    "gesto":      {"args": ["gesto"], "duracion": 2.0},
    "dudar":      {"args": [], "duracion": 1.0},
    "quieto":     {"args": [], "duracion": None, "pide_segundos": True},
    "mover":      {"args": ["objeto", "marca"], "duracion": None},  # `[con <Persona>]`: carries that person inside (the car)
    "dar":        {"args": ["objeto", "objetivo"], "duracion": 1.4},   # from the giver's hand to another character's
    "postura":    {"args": ["gesto"], "duracion": 0.4},   # background pose that stays («ninguna» removes it); does not keep the character busy
}
MATICES = {"bajo", "alto", "lento", "rápido", "off", "libre", "toma"}
VELOCIDAD_ANDAR = 1.1      # meters per second
PASO_PUERTA = 1.0          # meters walked when entering or leaving through a door
VELOCIDAD_VEHICULO = 3.0   # m/s of a moving object («mover»)
