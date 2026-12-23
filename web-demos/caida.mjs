// A ball that falls off a table: the frame in which each thing happens, read from the positions the simulation
// recorded.
//
// Frames are counted from 1, as in Blender: frame 1 is second 0. The balls are in millimeters, with zero at the
// tabletop; the table, in tenths of a millimeter from where it was.

const RADIO = 16, SUELO = -780;    // mm: the radius of the balls, and the height of the floor
const MUEVE = 20;                  // tenths of a mm from which the table counts as moved
const ROCE = 2;                    // mm of tolerance to say that the ball touches the floor

/**
 * { mesa: [[dx, dy, giro], …], bolas: { nombre: [[x, y, z], …] } } → { bola, roza, cae, suelo }: which ball falls,
 * and the frames in which the table moves, the whole ball is below the tabletop, and it touches the floor.
 */
export function instantes({ mesa, bolas }) {
  const primero = (pista, pasa) => pista.findIndex(pasa) + 1;
  const caen = Object.keys(bolas).filter(n => bolas[n].some(([, , z]) => z < -RADIO));
  if (caen.length !== 1) throw new Error(`tenía que caer una bola y caen ${caen.length}`);
  const [bola] = caen;
  return {
    bola,
    roza: primero(mesa, ([dx, dy]) => Math.hypot(dx, dy) > MUEVE),
    cae: primero(bolas[bola], ([, , z]) => z < -RADIO),
    suelo: primero(bolas[bola], ([, , z]) => z <= SUELO + RADIO + ROCE),
  };
}

export const segundoDe = (f, fps) => (f - 1) / fps;

/** The frame shown at second `s`. The time of a video can fall a hair short: that is allowed for. */
export const fotogramaEn = (s, { fps, total }) => Math.min(total, Math.max(1, Math.floor(s * fps + 0.01) + 1));

/** The last of the moments already past in frame `f`: 'roza', 'cae', 'suelo', or null if none. */
export const faseEn = (f, hitos) => ['suelo', 'cae', 'roza'].find(h => f >= hitos[h]) ?? null;
