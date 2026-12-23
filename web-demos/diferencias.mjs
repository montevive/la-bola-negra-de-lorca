// Which words change from one text to another: the algorithm by Myers (1986), which gives the smallest number of
// changes. Each word, punctuation mark and line break counts on its own: from «arriba, quitando la teja rota.» to
// «arriba.», only «, quitando la teja rota» is removed. Spaces are not compared, so that they do not pair words
// that have nothing to do with each other, but they are not lost either.

const PALABRA = String.raw`[\p{L}\p{M}\p{N}]+(?:['’][\p{L}\p{M}\p{N}]+)*`;
const UNIDADES = new RegExp(`([^\\S\\n]*)(\\n|${PALABRA}|\\S|$)`, 'gu'), PALABRAS = new RegExp(PALABRA, 'gu');

/** [{ hueco, palabra }]: each word, mark or line break, with the spaces in front of it. */
const trocear = texto => [...texto.matchAll(UNIDADES)].map(([, hueco, palabra]) => ({ hueco, palabra })).filter(t => t.hueco || t.palabra);

/** The words of a text, without counting punctuation. */
export const contarPalabras = texto => (texto.match(PALABRAS) ?? []).length;

/**
 * The changes from A to B, in order: [{ a0, a1, b0, b1 }], where A[a0…a1) is replaced by B[b0…b1).
 *
 * With d changes, the furthest point reached in A along diagonal k (position in A minus position in B) is in v[k].
 * It tries 0, 1, 2… until it reaches the end of both, and then walks back along the path with the saved copies of
 * v.
 */
function buscarCambios(A, B) {
  const centro = A.length + B.length + 1, v = new Int32Array(2 * centro + 1), rastro = [];
  const bajando = (w, medio, d, k) => k === -d || (k !== d && w[medio + k - 1] < w[medio + k + 1]);    // the last changed word is from B
  let fin = false;
  for (let d = 0; !fin; d++) {
    rastro.push(v.slice(centro - d, centro + d + 1));
    for (let k = -d; k <= d && !fin; k += 2) {
      let x = bajando(v, centro, d, k) ? v[centro + k + 1] : v[centro + k - 1] + 1;
      while (x < A.length && x - k < B.length && A[x].palabra === B[x - k].palabra) x++;
      v[centro + k] = x;
      fin = x >= A.length && x - k >= B.length;
    }
  }
  const cambios = [];
  let k = A.length - B.length;
  for (let d = rastro.length - 1; d > 0; d--) {
    const baja = bajando(rastro[d], d, d, k), antes = baja ? k + 1 : k - 1;
    const a0 = rastro[d][d + antes], b0 = a0 - antes, a1 = baja ? a0 : a0 + 1, b1 = baja ? b0 + 1 : b0;
    if (cambios[0]?.a0 === a1 && cambios[0].b0 === b1) Object.assign(cambios[0], { a0, b0 });
    else cambios.unshift({ a0, a1, b0, b1 });
    k = antes;
  }
  return cambios;
}

/** How natural it is for a change to start at T[p]: at the start of a paragraph, of a sentence or, at least, of a
 * separate word. */
function comienzo(T, p) {
  const antes = T[p - 1]?.palabra ?? '\n';
  if (antes === '\n') return T[p].palabra === '\n' ? 0 : 3;
  return !T[p].hueco ? 0 : /^[.?!…:)*»]$/.test(antes) ? 2 : 1;
}

/**
 * The same change can be told in several ways: if «PADRE. Siéntate. ¶ PADRE. Adelante.» becomes «PADRE.
 * Adelante.», what was removed can be «PADRE. Siéntate. ¶» or «Siéntate. ¶ PADRE.». When something only removed or
 * only added can slide like that, it slides until it touches the change next to it, which makes them one, or to
 * the best starting point.
 */
function recolocar(cambios, A, B) {
  const listos = [];
  cambios.forEach((c, i) => {
    const antes = listos.at(-1), despues = cambios[i + 1];
    const quita = c.b0 === c.b1, pone = c.a0 === c.a1, T = quita ? A : B, [desde, hasta] = quita ? ['a0', 'a1'] : ['b0', 'b1'];
    if (quita || pone) {
      const largo = c[hasta] - c[desde], minimo = antes?.[hasta] ?? 0, maximo = (despues?.[desde] ?? T.length) - largo;
      let primero = c[desde], ultimo = c[desde], mejor = c[desde];
      while (primero > minimo && T[primero - 1].palabra === T[primero - 1 + largo].palabra) primero--;
      while (ultimo < maximo && T[ultimo].palabra === T[ultimo + largo].palabra) ultimo++;
      if (antes && primero === minimo) mejor = primero;
      else if (despues && ultimo === maximo) mejor = ultimo;
      else for (let p = primero; p <= ultimo; p++) if (comienzo(T, p) > comienzo(T, mejor)) mejor = p;
      const pasos = mejor - c[desde];
      for (const lado of ['a0', 'a1', 'b0', 'b1']) c[lado] += pasos;
    }
    if (antes && antes.a1 === c.a0 && antes.b1 === c.b0) Object.assign(antes, { a1: c.a1, b1: c.b1 });
    else listos.push(c);
  });
  return listos;
}

/**
 * When whole paragraphs are rewritten, a single word in common is a coincidence, and splitting the change in two
 * there makes it unreadable: from «HERMANA. ¡Carlos! ¶ CARLOS. Es verdad.» to «Carlos no contesta.», «Carlos» is
 * not kept.
 */
function sinCasualidades(cambios, A, B) {
  const listos = [];
  const salta = trozo => trozo.some(t => t.palabra === '\n'), saltan = c => salta(A.slice(c.a0, c.a1)) || salta(B.slice(c.b0, c.b1));
  const casual = (uno, otro) => {
    const igual = A.slice(uno.a1, otro.a0), quita = uno.a0 < uno.a1 || otro.a0 < otro.a1, pone = uno.b0 < uno.b1 || otro.b0 < otro.b1;
    return quita && pone && (saltan(uno) || saltan(otro)) && !salta(igual) && contarPalabras(igual.map(t => t.palabra).join(' ')) <= 1;
  };
  for (const c of cambios) {
    const antes = listos.at(-1);
    if (antes && casual(antes, c)) Object.assign(antes, { a1: c.a1, b1: c.b1 });
    else listos.push(c);
  }
  return listos;
}

/**
 * The differences between two texts: [{ tipo: 'igual' | 'quita' | 'pone', texto }] (same, removed, added), in
 * order and never two of the same kind in a row. Joining what is the same and what was removed gives `a`, letter
 * by letter; joining what is the same and what was added gives `b`.
 */
export function diferencias(a, b) {
  const A = trocear(a), B = trocear(b), tramos = [];
  const poner = (tipo, texto) => {
    if (!texto) return;
    if (tramos.at(-1)?.tipo === tipo) tramos.at(-1).texto += texto;
    else tramos.push({ tipo, texto });
  };
  const seguido = lista => lista.map(t => t.hueco + t.palabra).join('');
  const cambios = sinCasualidades(recolocar(buscarCambios(A, B), A, B), A, B);
  let x = 0, y = 0;
  for (const c of [...cambios, { a0: A.length, a1: A.length, b0: B.length, b1: B.length }]) {
    for (; x < c.a0; x++, y++) {
      if (A[x].hueco !== B[y].hueco) { poner('quita', A[x].hueco); poner('pone', B[y].hueco); poner('igual', A[x].palabra); }
      else poner('igual', A[x].hueco + A[x].palabra);
    }
    poner('quita', seguido(A.slice(c.a0, c.a1)));
    poner('pone', seguido(B.slice(c.b0, c.b1)));
    [x, y] = [c.a1, c.b1];
  }
  return tramos;
}

/** The spaces at the ends of what was removed or added, apart: they should not be struck through or underlined. */
const sinBordes = ({ tipo, texto }) => tipo === 'igual' ? [{ tipo, texto }]
  : texto.split(/^(\s+)|(\s+)$/).filter(Boolean).map(t => ({ tipo: t.trim() ? tipo : 'igual', texto: t }));

/**
 * The pieces split into paragraphs, for display: [{ cambia, partes: [{ tipo, texto }] }]. Removed paragraphs go
 * apart, in their place. If the break between two that remain is removed, they are read as one, which is what they
 * are in the second text.
 */
export function enParrafos(tramos) {
  const bloques = [{ salto: 'igual', partes: [] }];
  for (const { tipo, texto } of tramos) for (const t of texto.split(/(\n+)/).filter(Boolean)) {
    const ultimo = bloques.at(-1);
    if (t[0] !== '\n') ultimo.partes.push({ tipo, texto: t });
    else if (ultimo.partes.length) bloques.push({ salto: tipo, partes: [] });
    else if (tipo !== 'quita') ultimo.salto = tipo;
  }
  const sigue = b => b.partes.some(p => p.tipo !== 'quita' && p.texto.trim());
  const parrafos = [];
  for (const b of bloques) {
    const antes = parrafos.at(-1);
    if (b.salto === 'quita' && antes && sigue(antes) && sigue(b)) antes.partes.push({ tipo: 'quita', texto: ' ' }, ...b.partes);
    else parrafos.push(b);
  }
  return parrafos.filter(p => p.partes.some(({ texto }) => texto.trim())).map(({ partes }) => {
    const juntas = [];
    for (const { tipo, texto } of partes) {
      if (juntas.at(-1)?.tipo === tipo) juntas.at(-1).texto += texto;
      else juntas.push({ tipo, texto });
    }
    return { cambia: juntas.some(p => p.tipo !== 'igual'), partes: juntas.flatMap(sinBordes) };
  });
}
