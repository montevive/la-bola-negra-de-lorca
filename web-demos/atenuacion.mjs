// Turning a track down while someone speaks, as in the mix of the film, and the opposite: giving it its volume
// back.
//
// The curve is one gain for each moment. It is 1 where nobody speaks and the one of the decibels asked for where
// someone does, with a straight ramp centered on each edge: it is what mezclar_sonido.py does when it smooths its
// speech mask with a moving average.

/** From decibels to gain: -20 dB is 0.1. */
export const ganancia = dB => 10 ** (dB / 20);

/** The stretches in order, without empty ones, and with the ones that touch joined. */
function juntar(tramos) {
  const juntos = [];
  for (const [ini, fin] of tramos.filter(([a, b]) => b > a).sort((a, b) => a[0] - b[0])) {
    const ultimo = juntos.at(-1);
    if (ultimo && ini <= ultimo[1]) ultimo[1] = Math.max(ultimo[1], fin);
    else juntos.push([ini, fin]);
  }
  return juntos;
}

/**
 * The gains from 0 to `duracion`, one every `paso` seconds. `tramosVoz`: `[[ini, fin], …]` in seconds, with the
 * margin you want to give the voice already added; they can start before 0 or end after it. `rampa`: how long it
 * takes to go down and up.
 */
export function curva(tramosVoz, dB, duracion, paso = 0.02, rampa = 0.05) {
  const tramos = juntar(tramosVoz), baja = 1 - ganancia(dB);
  return Float32Array.from({ length: Math.round(duracion / paso) + 1 }, (_, i) => {
    const desde = i * paso - rampa / 2, hasta = desde + rampa;
    const conVoz = tramos.reduce((s, [ini, fin]) => s + Math.max(0, Math.min(fin, hasta) - Math.max(ini, desde)), 0);
    return 1 - baja * Math.min(1, conVoz / rampa);
  });
}

/** The gain of the curve at second `s`, in a straight line between its values. */
export function enCurva(ganancias, s, paso = 0.02) {
  const k = Math.min(ganancias.length - 1, Math.max(0, s / paso)), i = Math.floor(k), sigue = Math.min(i + 1, ganancias.length - 1);
  return ganancias[i] + (ganancias[sigue] - ganancias[i]) * (k - i);
}

/** The samples of a track that already went through the curve, back at their volume. `sr`: samples per second. */
export const sinAtenuar = (muestras, ganancias, sr, paso = 0.02) => muestras.map((v, i) => v / enCurva(ganancias, i / sr, paso));
