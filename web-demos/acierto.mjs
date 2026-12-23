// "Find the mistake": whether a click hits the mistake, and which cases come up in each round. Without the
// browser, so that it can be tested.
//
// A box is { t0, t1, x, y, w, h }: from which second to which second the mistake can be seen, and where, with the
// frame going from 0 to 1.

export const MARGEN = 0.03;        // of the frame, on each side of the box
export const MARGEN_DEDO = 0.06;   // with a finger, people aim worse
export const MARGEN_T = 0.25;      // seconds

/**
 * Does someone who points at x, y in second t hit any of the boxes? `dura`, how long the clip lasts: it plays in a
 * loop, so the time margin of a box that reaches the end goes on at the start.
 */
export const acierta = ({ x, y, t }, cajas, margen = MARGEN, dura = Infinity) => cajas.some(c =>
  [t, t + dura, t - dura].some(s => s >= c.t0 - MARGEN_T && s <= c.t1 + MARGEN_T)
  && x >= c.x - margen && x <= c.x + c.w + margen
  && y >= c.y - margen && y <= c.y + c.h + margen);

/** The boxes there are in second t. */
export const activas = (cajas, t) => cajas.filter(c => t >= c.t0 && t <= c.t1);

/** A Math.random() that always gives the same with the same seed (mulberry32). */
export function conSemilla(semilla) {
  let a = semilla >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = Math.imul(a ^ (a >>> 15), a | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

function barajar(lista, azar) {
  const l = [...lista];
  for (let i = l.length - 1; i > 0; i--) {
    const j = Math.floor(azar() * (i + 1));
    [l[i], l[j]] = [l[j], l[i]];
  }
  return l;
}

/**
 * `cuantos` (how many) cases from the list, at random and all different; the ones seen fewer times come first.
 * `vistos` is a Map with the times of each one, and the ones that come out are noted down in it.
 */
export function ronda(lista, vistos, cuantos, azar = Math.random) {
  const veces = c => vistos.get(c) ?? 0;
  const sale = barajar(lista, azar).sort((a, b) => veces(a) - veces(b)).slice(0, cuantos);
  for (const c of sale) vistos.set(c, veces(c) + 1);
  return sale;
}
