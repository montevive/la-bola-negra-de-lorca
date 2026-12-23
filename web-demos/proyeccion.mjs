// Where a point falls in the frame of a camera, and on which side of the line the camera is. In meters, with z
// going up.

const SENSOR = 36;               // mm wide, like the cameras of the animatic
const JUSTO = 0.01;              // meters: closer than this to the line, the camera is on it

const punto = (a, b) => a.reduce((suma, v, i) => suma + v * b[i], 0);

/**
 * { x, y, delante, lejos }. `x` goes from −1, the left edge of the frame, to 1, the right one; `y` goes up, on the
 * same scale (in 16:9, the edges are at ±9/16). `lejos` is how many meters away the point is in the direction the
 * camera looks. If the point is not `delante` (in front), it is not in the picture, and `x` and `y` mean nothing.
 *
 * The camera: `ojo` (eye) and `mira` (target), two points [x, y, z], and `mm`, the focal length. It does not tilt
 * sideways: the horizon is level. If it looks straight down, the top of the picture is the top of the floor plan.
 */
export function proyectar(p, { ojo, mira, mm }) {
  const hacia = mira.map((v, i) => v - ojo[i]), largo = Math.hypot(...hacia), f = hacia.map(v => v / largo);
  const llano = Math.hypot(f[0], f[1]);
  const derecha = llano > 1e-9 ? [f[1] / llano, -f[0] / llano, 0] : [1, 0, 0];
  const arriba = [derecha[1] * f[2], -derecha[0] * f[2], derecha[0] * f[1] - derecha[1] * f[0]];
  const v = p.map((c, i) => c - ojo[i]), lejos = punto(v, f), escala = mm / (SENSOR / 2) / lejos;
  return { x: punto(v, derecha) * escala, y: punto(v, arriba) * escala, delante: lejos > 0, lejos };
}

/** Meters from p to the straight line through a and b, on the floor plan: positive to the left of someone who goes
 * from a to b, and negative to the right. */
export function separacion(a, b, p) {
  const [ux, uy] = [b[0] - a[0], b[1] - a[1]];
  return (ux * (p[1] - a[1]) - uy * (p[0] - a[0])) / Math.hypot(ux, uy);
}

/**
 * On which side of that line the camera is: −1, 0 (on it) or 1. From side −1, `a` is seen to the left of `b`; from
 * side 1, to its right. It holds for a camera that looks at a point of the line: if it looks somewhere else, and
 * downward, very close to the line they may swap a little before or a little after.
 */
export function lado(a, b, p) {
  const metros = separacion(a, b, p);
  return Math.abs(metros) < JUSTO ? 0 : Math.sign(metros);
}
