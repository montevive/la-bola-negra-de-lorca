// The area a magnifier shows: [x, y, width, height], in pixels of the picture.

/** The same area, inside a picture of `ancho` × `alto`. If it does not fit, it takes the size of the picture. */
export function ajustarZona([x, y, w, h], ancho, alto) {
  const W = Math.min(w, ancho), H = Math.min(h, alto);
  const dentro = (donde, tope) => Math.min(Math.max(Math.round(donde), 0), tope);
  return [dentro(x, ancho - W), dentro(y, alto - H), W, H];
}
