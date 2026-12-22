"""Where to walk: the shortest path between two points of the floor plan that does not go through the furniture.

Each obstacle is the floor-plan footprint of a set mesh (a convex polygon, decorados/<nombre>.json). It is grown by
the body radius and the path is searched on the visibility graph of its corners (A*). An endpoint that falls inside an
obstacle (the chair someone sits on) makes that obstacle not count; one that falls within the margin (standing right
against the table) narrows that obstacle's margin until the point is outside it.
"""

import heapq
import math

RADIO = 0.25          # meters: half a body, the distance kept from furniture
HOLGURA = 0.02        # graph corners sit slightly outside the grown obstacle
ENTORNO = 2.5         # meters around the endpoints within which obstacles are searched on the first try
ESTRECHOS = ((0.15, 0.5), (0.08, 1.0))   # smaller margin and what it «costs» in meters: passing sideways through a gap
EPS = 1e-6


def envolvente(puntos) -> list:
    """Convex hull in counterclockwise order (monotone chain)."""
    p = sorted({(round(x, 9), round(y, 9)) for x, y in puntos})
    if len(p) <= 2:
        return [list(q) for q in p]

    def giro(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    abajo, arriba = [], []
    for q in p:
        while len(abajo) >= 2 and giro(abajo[-2], abajo[-1], q) <= 0:
            abajo.pop()
        abajo.append(q)
    for q in reversed(p):
        while len(arriba) >= 2 and giro(arriba[-2], arriba[-1], q) <= 0:
            arriba.pop()
        arriba.append(q)
    return [list(q) for q in abajo[:-1] + arriba[:-1]]


def ensanchar(poligono, radio: float) -> list:
    """The polygon plus an octagon that circumscribes the circle of that radius (Minkowski sum, over-approximated)."""
    if radio <= 0:
        return envolvente(poligono)
    r = radio / math.cos(math.pi / 8)
    return envolvente([(x + r * math.cos(k * math.pi / 4 + math.pi / 8), y + r * math.sin(k * math.pi / 4 + math.pi / 8))
                       for x, y in poligono for k in range(8)])


def _lados(poligono):
    return zip(poligono, poligono[1:] + poligono[:1])


def dentro(p, poligono) -> bool:
    """Strictly inside a counterclockwise convex polygon."""
    return all((b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0]) > EPS for a, b in _lados(poligono))


def _al_segmento(p, a, b) -> float:
    dx, dy = b[0] - a[0], b[1] - a[1]
    largo2 = dx * dx + dy * dy
    k = 0.0 if largo2 == 0 else max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / largo2))
    return math.hypot(p[0] - a[0] - k * dx, p[1] - a[1] - k * dy)


def distancia(p, poligono) -> float:
    poligono = envolvente(poligono)
    if dentro(p, poligono):
        return 0.0
    return min(_al_segmento(p, a, b) for a, b in _lados(poligono))


def cruza(a, b, poligono) -> bool:
    """Does segment ab enter the interior of the counterclockwise convex polygon? Grazing the edge does not count (Cyrus-Beck)."""
    t0, t1 = 0.0, 1.0
    for u, w in _lados(poligono):
        nx, ny = w[1] - u[1], -(w[0] - u[0])            # outward normal
        largo = math.hypot(nx, ny) or 1.0
        nx, ny = nx / largo, ny / largo
        dentro_a = nx * (a[0] - u[0]) + ny * (a[1] - u[1])
        paso = nx * (b[0] - a[0]) + ny * (b[1] - a[1])
        limite = -EPS - dentro_a                          # requires dentro_a + t·paso ≤ −EPS
        if abs(paso) < 1e-12:
            if limite < 0:
                return False
        elif paso > 0:
            t1 = min(t1, limite / paso)
        else:
            t0 = max(t0, limite / paso)
        if t0 >= t1 - 1e-9:
            return False
    return True


class _Obstaculo:
    def __init__(self, poligono, radio):
        self.poligono = ensanchar(poligono, radio)
        self.esquinas = ensanchar(poligono, radio + HOLGURA)
        xs, ys = [p[0] for p in self.poligono], [p[1] for p in self.poligono]
        self.caja = (min(xs), min(ys), max(xs), max(ys))

    def corta(self, a, b) -> bool:
        x0, y0, x1, y1 = self.caja
        if max(a[0], b[0]) < x0 or min(a[0], b[0]) > x1 or max(a[1], b[1]) < y0 or min(a[1], b[1]) > y1:
            return False
        return cruza(a, b, self.poligono)


def _buscar(a, b, obstaculos):
    def visible(u, w):
        return not any(o.corta(u, w) for o in obstaculos)

    if visible(a, b):
        return [a, b]
    nodos = [a, b] + [tuple(e) for o in obstaculos for e in o.esquinas
                      if not any(dentro(e, otro.poligono) for otro in obstaculos)]
    mejor = {0: 0.0}
    previo: dict = {}
    abiertos = [(math.dist(a, b), 0.0, 0)]
    cerrados = set()
    while abiertos:
        _, g, i = heapq.heappop(abiertos)
        if i in cerrados:
            continue
        if i == 1:
            ruta = [nodos[1]]
            while i in previo:
                i = previo[i]
                ruta.append(nodos[i])
            return ruta[::-1]
        cerrados.add(i)
        for j, v in enumerate(nodos):
            if j in cerrados or j == i:
                continue
            nuevo = g + math.dist(nodos[i], v)
            if nuevo < mejor.get(j, math.inf) and visible(nodos[i], v):
                mejor[j], previo[j] = nuevo, i
                heapq.heappush(abiertos, (nuevo + math.dist(v, b), nuevo, j))
    return None


def _largo(ruta) -> float:
    return sum(math.dist(u, w) for u, w in zip(ruta, ruta[1:]))


def camino(a, b, obstaculos, radio: float = RADIO) -> list | None:
    """[x, y] points from a to b without crossing any grown obstacle; None if there is no way through.

    If the detour with the full margin is long (or there is none), smaller margins are tried: passing sideways through a
    narrow gap costs a bit more than its length, so it is chosen only when it really saves distance."""
    ruta = _camino(a, b, obstaculos, radio)
    if ruta is not None and len(ruta) == 2:
        return ruta
    mejor = (math.inf, None) if ruta is None else (_largo(ruta), ruta)
    for r, coste in ESTRECHOS:
        if r < radio:
            otra = _camino(a, b, obstaculos, r)
            if otra is not None and _largo(otra) + coste < mejor[0]:
                mejor = (_largo(otra) + coste, otra)
    return mejor[1]


def _camino(a, b, obstaculos, radio: float) -> list | None:
    a, b = (float(a[0]), float(a[1])), (float(b[0]), float(b[1]))
    validos = []
    for o in obstaculos:
        o = envolvente(o)
        r = min(radio, distancia(a, o) - 0.01, distancia(b, o) - 0.01)
        if r >= 0:                                         # r < 0: an endpoint is inside (the chair someone sits on)
            validos.append(_Obstaculo(o, r))
    x0, x1 = min(a[0], b[0]) - ENTORNO, max(a[0], b[0]) + ENTORNO
    y0, y1 = min(a[1], b[1]) - ENTORNO, max(a[1], b[1]) + ENTORNO
    cerca = [o for o in validos if o.caja[0] < x1 and o.caja[2] > x0 and o.caja[1] < y1 and o.caja[3] > y0]
    ruta = _buscar(a, b, cerca)
    if ruta is not None and len(cerca) < len(validos) and any(o.corta(u, w) for u, w in zip(ruta, ruta[1:])
                                                              for o in validos):
        ruta = None                                        # the nearby detour collides with something farther away
    if ruta is None and len(cerca) < len(validos):
        ruta = _buscar(a, b, validos)
    return None if ruta is None else [[round(x, 4), round(y, 4)] for x, y in ruta]
