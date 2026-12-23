// Where people walk: the shortest path between two points of the floor plan that does not go through the
// furniture. It is film/animatic/navegacion.py, the program of the animatic, turned into JavaScript; a test of the
// site compares them in 200 cases.
//
// An obstacle is the footprint of a piece of furniture: a convex polygon, in meters. It is widened by the radius
// of the body, and the path is searched for, with A*, in the visibility graph of the corners: the straight lines
// that join two corners without going through anything. If one end falls inside an obstacle (the chair someone
// sits on), that obstacle does not count; if it falls inside the margin (standing right by the table), the margin
// of that obstacle shrinks until the end is out of it.

export const RADIO = 0.25;       // meters: half a body, the distance kept from the furniture
export const HOLGURA = 0.02;     // the corners of the graph are a little outside the widened obstacle
export const ENTORNO = 2.5;      // meters around the two ends where the first try looks for obstacles
export const ESTRECHOS = [[0.15, 0.5], [0.08, 1]];   // a smaller margin and what it "costs" in meters: going sideways through a gap
export const EPS = 1e-6;

const redondear = (v, decimales) => Math.round(v * 10 ** decimales) / 10 ** decimales;
const entre = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1]);
const lados = poligono => poligono.map((p, i) => [p, poligono[(i + 1) % poligono.length]]);

/** Meters walked along a path. */
export const largo = ruta => ruta.slice(1).reduce((suma, p, i) => suma + entre(ruta[i], p), 0);

/** Convex hull, counterclockwise (monotone chain). */
export function envolvente(puntos) {
  const p = puntos.map(q => q.map(v => redondear(v, 9))).sort((a, b) => a[0] - b[0] || a[1] - b[1])
    .filter((q, i, todos) => !i || q[0] !== todos[i - 1][0] || q[1] !== todos[i - 1][1]);
  if (p.length <= 2) return p;
  const giro = (o, a, b) => (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]);
  const cadena = seguidos => {
    const c = [];
    for (const q of seguidos) {
      while (c.length >= 2 && giro(c.at(-2), c.at(-1), q) <= 0) c.pop();
      c.push(q);
    }
    return c.slice(0, -1);
  };
  return [...cadena(p), ...cadena([...p].reverse())];
}

const OCTOGONO = Array.from({ length: 8 }, (_, k) => k * Math.PI / 4 + Math.PI / 8).map(t => [Math.cos(t), Math.sin(t)]);

/** The polygon plus an octagon that goes around the outside of the circle of the radius (Minkowski sum, a little
 * over). */
export function ensanchar(poligono, radio) {
  if (radio <= 0) return envolvente(poligono);
  const r = radio / Math.cos(Math.PI / 8);
  return envolvente(poligono.flatMap(([x, y]) => OCTOGONO.map(([c, s]) => [x + r * c, y + r * s])));
}

/** Is p strictly inside a counterclockwise convex polygon? */
export const dentro = (p, poligono) =>
  lados(poligono).every(([a, b]) => (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0]) > EPS);

function alSegmento(p, a, b) {
  const dx = b[0] - a[0], dy = b[1] - a[1], largo2 = dx * dx + dy * dy;
  const k = largo2 === 0 ? 0 : Math.max(0, Math.min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / largo2));
  return Math.hypot(p[0] - a[0] - k * dx, p[1] - a[1] - k * dy);
}

/** Meters from p to the polygon; 0 if it is inside. */
export function distancia(p, poligono) {
  const suyo = envolvente(poligono);
  return dentro(p, suyo) ? 0 : Math.min(...lados(suyo).map(([a, b]) => alSegmento(p, a, b)));
}

/** Does the segment ab go into the inside of the counterclockwise convex polygon? Touching the edge does not count
 * (Cyrus-Beck). */
export function cruza(a, b, poligono) {
  let t0 = 0, t1 = 1;
  for (let i = 0; i < poligono.length; i++) {
    const u = poligono[i], w = poligono[(i + 1) % poligono.length];
    let nx = w[1] - u[1], ny = u[0] - w[0];              // outward normal
    const n = Math.hypot(nx, ny) || 1;
    nx /= n; ny /= n;
    const paso = nx * (b[0] - a[0]) + ny * (b[1] - a[1]);
    const limite = -EPS - (nx * (a[0] - u[0]) + ny * (a[1] - u[1]));
    if (Math.abs(paso) < 1e-12) { if (limite < 0) return false; }
    else if (paso > 0) t1 = Math.min(t1, limite / paso);
    else t0 = Math.max(t0, limite / paso);
    if (t0 >= t1 - 1e-9) return false;
  }
  return true;
}

/** A widened piece of furniture: where nobody can go, the corners that can be stepped on and the box around it. */
function obstaculo(poligono, radio) {
  const forma = ensanchar(poligono, radio), xs = forma.map(p => p[0]), ys = forma.map(p => p[1]);
  return { forma, esquinas: ensanchar(poligono, radio + HOLGURA), caja: [Math.min(...xs), Math.min(...ys), Math.max(...xs), Math.max(...ys)] };
}
function corta({ forma, caja: [x0, y0, x1, y1] }, a, b) {
  if (Math.max(a[0], b[0]) < x0 || Math.min(a[0], b[0]) > x1 || Math.max(a[1], b[1]) < y0 || Math.min(a[1], b[1]) > y1) return false;
  return cruza(a, b, forma);
}
const seVen = (a, b, obstaculos) => !obstaculos.some(o => corta(o, a, b));

/** The obstacles that count for going from a to b, already widened. */
const queCuentan = (a, b, obstaculos, radio) => obstaculos.map(envolvente).flatMap(o => {
  const r = Math.min(radio, distancia(a, o) - 0.01, distancia(b, o) - 0.01);
  return r >= 0 ? [obstaculo(o, r)] : [];                // r < 0: one end is inside (the chair someone sits on)
});
const nodosDe = (a, b, obstaculos) => [a, b, ...obstaculos.flatMap(o => o.esquinas).filter(e => !obstaculos.some(o => dentro(e, o.forma)))];

function aEstrella(a, b, obstaculos) {
  if (seVen(a, b, obstaculos)) return [a, b];
  const nodos = nodosDe(a, b, obstaculos), mejor = new Map([[0, 0]]), previo = new Map(), cerrados = new Set();
  // Sorted from worst to best by [estimated, walked, node], the way the heap in Python breaks a tie: the next one is
  // the last.
  const abiertos = [[entre(a, b), 0, 0]];
  const antes = (u, w) => u[0] - w[0] || u[1] - w[1] || u[2] - w[2];
  const abrir = nuevo => {
    let i = 0, j = abiertos.length;
    while (i < j) { const m = (i + j) >> 1; if (antes(abiertos[m], nuevo) > 0) i = m + 1; else j = m; }
    abiertos.splice(i, 0, nuevo);
  };
  while (abiertos.length) {
    const [, andado, i] = abiertos.pop();
    if (cerrados.has(i)) continue;
    if (i === 1) {
      const ruta = [];
      for (let n = i; n !== undefined; n = previo.get(n)) ruta.unshift(nodos[n]);
      return ruta;
    }
    cerrados.add(i);
    nodos.forEach((v, j) => {
      if (cerrados.has(j)) return;
      const nuevo = andado + entre(nodos[i], v);
      if (nuevo >= (mejor.get(j) ?? Infinity) || !seVen(nodos[i], v, obstaculos)) return;
      mejor.set(j, nuevo);
      previo.set(j, i);
      abrir([nuevo + entre(v, b), nuevo, j]);
    });
  }
  return null;
}

/** The path with a single margin. First it looks among the furniture nearby; if there is no path, or it hits
 * something else, among all of it. */
function conMargen(a, b, obstaculos, radio) {
  const todos = queCuentan(a, b, obstaculos, radio);
  const [x0, x1] = [Math.min(a[0], b[0]) - ENTORNO, Math.max(a[0], b[0]) + ENTORNO];
  const [y0, y1] = [Math.min(a[1], b[1]) - ENTORNO, Math.max(a[1], b[1]) + ENTORNO];
  const cercanos = todos.filter(({ caja }) => caja[0] < x1 && caja[2] > x0 && caja[1] < y1 && caja[3] > y0);
  let ruta = aEstrella(a, b, cercanos);
  if (cercanos.length < todos.length) {
    if (ruta && !ruta.slice(1).every((p, i) => seVen(ruta[i], p, todos))) ruta = null;
    ruta ??= aEstrella(a, b, todos);
  }
  return ruta && ruta.map(p => p.map(v => redondear(v, 4)));
}

/**
 * { ruta, margen }: the points [x, y] from a to b and the distance kept from the furniture. If there is no way
 * through, both are null.
 *
 * If the way around with the whole margin is long, or there is none, it tries smaller margins: going sideways
 * through a narrow gap costs more than its length, so it is chosen only when it really saves distance.
 */
export function buscar(a, b, obstaculos, radio = RADIO) {
  const ruta = conMargen(a, b, obstaculos, radio);
  if (ruta?.length === 2) return { ruta, margen: radio };
  let mejor = { ruta, margen: ruta && radio, coste: ruta ? largo(ruta) : Infinity };
  for (const [r, pega] of ESTRECHOS) {
    const otra = r < radio ? conMargen(a, b, obstaculos, r) : null;
    if (otra && largo(otra) + pega < mejor.coste) mejor = { ruta: otra, margen: r, coste: largo(otra) + pega };
  }
  return { ruta: mejor.ruta, margen: mejor.margen };
}

/** The points [x, y] from a to b without going through any widened obstacle, or null if there is no way. */
export const camino = (a, b, obstaculos, radio = RADIO) => buscar(a, b, obstaculos, radio).ruta;

/**
 * What the program looks at with that margin, to draw it: `nodos`, a, b and the free corners; `aristas`, the pairs
 * [i, j] that see each other; `formas`, the furniture that counts, already widened.
 */
export function grafo(a, b, obstaculos, radio = RADIO) {
  const cuentan = queCuentan(a, b, obstaculos, radio), nodos = nodosDe(a, b, cuentan);
  const aristas = nodos.flatMap((u, i) => nodos.flatMap((v, j) => (j > i && seVen(u, v, cuentan) ? [[i, j]] : [])));
  return { nodos, aristas, formas: cuentan.map(o => o.forma) };
}
