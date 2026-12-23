// Two versions of the same scene with the same shots and different lengths: which second of one matches each
// second of the other. Within a shot, time runs in a straight line from cut to cut.

/**
 * `planos`: [{ a0, a1, p0, p1 }], in seconds and with no gaps; `a` is the animatic and `p` the film. Returns {
 * aPelicula(t), aAnimatica(t) }. Outside the scene, the edge.
 */
export function crearMapa(planos) {
  if (!planos.length) throw new Error('no hay ningún plano');
  planos.forEach((p, i) => {
    const previo = planos[i - 1];
    if (!(p.a1 > p.a0 && p.p1 > p.p0) || (previo && (previo.a1 !== p.a0 || previo.p1 !== p.p0)))
      throw new Error(`el plano ${i + 1} no dura nada o no empieza donde acaba el anterior`);
  });
  const pasar = (de0, de1, a0, a1) => t => {
    const p = planos.find(x => t < x[de1]) ?? planos.at(-1);
    const parte = Math.min(1, Math.max(0, (t - p[de0]) / (p[de1] - p[de0])));
    return p[a0] + parte * (p[a1] - p[a0]);
  };
  return { aPelicula: pasar('a0', 'a1', 'p0', 'p1'), aAnimatica: pasar('p0', 'p1', 'a0', 'a1') };
}
