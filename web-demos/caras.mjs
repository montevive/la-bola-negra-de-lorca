// Twelve faces and how alike they are, two by two, according to ArcFace: the cosine between the vectors the model
// gives, from −1 to 1.
//
// The model does not say "it is the same woman": it gives a number. The two limits here are ours, to put words to
// it.
export const DISTINTAS = 0.2, MISMA = 0.3;

/** 'distintas' (different), 'dudosa' (doubtful, both edges included) or 'misma' (the same). */
export const zona = parecido => (parecido > MISMA ? 'misma' : parecido < DISTINTAS ? 'distintas' : 'dudosa');

/** The people who come out of a matrix of similarities: two faces of the same zone go together, even if it is
 * another one that links them. */
export function separar(matriz) {
  const vistas = new Set(), grupos = [];
  for (const primera of matriz.keys()) {
    if (vistas.has(primera)) continue;
    const grupo = [primera];
    vistas.add(primera);
    for (const a of grupo) for (const [b, parecido] of matriz[a].entries())
      if (!vistas.has(b) && zona(parecido) === 'misma') { vistas.add(b); grupo.push(b); }
    grupos.push(grupo.sort((a, b) => a - b));
  }
  return grupos;
}

const rango = v => (v.length ? [Math.min(...v), Math.max(...v)] : null);
/** The lowest and the highest similarity inside each group (null if it has only one face) and between faces of
 * different groups. */
export function extremos(matriz, grupos) {
  const parejas = (as, bs) => as.flatMap(a => bs.filter(b => b !== a).map(b => matriz[a][b]));
  return {
    dentro: grupos.map(g => rango(parejas(g, g))),
    entre: rango(grupos.flatMap((g, n) => parejas(g, grupos.slice(n + 1).flat()))),
  };
}

/** Moves some faces to the group `destino` (the one after the last is a new one) and removes the groups left empty. */
export function repartir(grupos, caras, destino) {
  const nuevos = [...grupos, ...(destino === grupos.length ? [[]] : [])].map(g => g.filter(c => !caras.includes(c)));
  nuevos[destino] = [...nuevos[destino], ...caras].sort((a, b) => a - b);
  return nuevos.filter(g => g.length);
}

/**
 * What to answer to a way of grouping them: 'sin' (there are faces without a group), 'una' (all together),
 * 'iguales' (the same groups), 'partidas' (more groups, but none puts different people together) or 'mezcladas'
 * (mixed). `mezclan`: how many groups put together faces of several people.
 */
export function comparar(mios, suyos) {
  const n = mios.length, mezclan = mios.filter(g => suyos.filter(s => s.some(c => g.includes(c))).length > 1).length;
  const clave = mios.flat().length < suyos.flat().length ? 'sin' : n === 1 && suyos.length > 1 ? 'una'
    : mezclan ? 'mezcladas' : n === suyos.length ? 'iguales' : 'partidas';
  return { clave, n, mezclan };
}
