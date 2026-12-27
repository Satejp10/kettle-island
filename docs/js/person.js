// The person on the island: the shape, made of a few rounded pieces, and the way it walks.
// Its feet are set down on the ground and stay where they are until they are lifted again; the rest of the body follows from that.
import { clamp, cross, mix, norm, smooth } from './maths.js';

const TAU = Math.PI * 2;
// bones, and where each one turns in the pose the shape is made in: x to the right, y ahead, z up, metres
const HIPS = 0, CHEST = 1, HEAD = 2, THIGH = 3, SHIN = 5, FOOT = 7, ARM = 9, FORE = 11, LAMP = 13, TAIL = 14, PACK = 16;
export const BONES = 17;
const AT = { hip: [0.105, 0, 0.88], knee: [0.115, 0.01, 0.48], ankle: [0.12, -0.01, 0.09], shoulder: [0.205, 0, 1.38], elbow: [0.262, -0.015, 1.12], wrist: [0.285, 0.02, 0.87], waist: [0, 0, 0.95], chest: [0, 0, 1.05], neck: [0, 0, 1.47], tail: [-0.125, 0.125, 1.47] };
const LEG = [0.4005, 0.3905], REACH = [0.2665, 0.2540], ROPE = 0.10, TAILS = 0.21;

// ------------------------------------------------------------------ the shape
// colours as painted, brightness linear
const INK = { coat: [0.56, 0.285, 0.036], hem: [0.23, 0.105, 0.022], cuff: [0.23, 0.105, 0.022], wool: [0.40, 0.050, 0.028], mitten: [0.055, 0.060, 0.072], trousers: [0.034, 0.042, 0.060], sock: [0.36, 0.35, 0.33], boot: [0.100, 0.050, 0.026], sole: [0.018, 0.014, 0.012], skin: [0.46, 0.25, 0.16], eye: [0.012, 0.010, 0.010], canvas: [0.095, 0.112, 0.075], strap: [0.050, 0.028, 0.016], blanket: [0.44, 0.40, 0.33], band: [0.62, 0.56, 0.46], ash: [0.33, 0.185, 0.080], web: [0.17, 0.115, 0.062], iron: [0.050, 0.044, 0.038], brass: [0.34, 0.20, 0.065], glass: [1, 1, 1] };

export function shape() {
  const P = [], N = [], C = [], B = [], I = [];
  // rings: [middle, half width, half depth]; laid across the way the line runs. bone: (x, y, z, ring) => [first, second, share of the second]
  function loft(rings, ink, bone, { sides = 12, square = 2, up = null, ao = null, glow = 0, caps = true } = {}) {
    const from = P.length / 3, at = [], n = rings.length, c = INK[ink];
    let side = up;
    rings.forEach(([m, rx, ry], r) => {
      const a = rings[Math.max(0, r - 1)][0], b = rings[Math.min(n - 1, r + 1)][0], d = norm([b[0] - a[0], b[1] - a[1], b[2] - a[2]]);
      side ||= Math.abs(d[2]) > 0.8 ? [1, 0, 0] : [0, 0, 1];
      const v = norm(cross(d, side)), u = cross(v, d); side = u;
      for (let k = 0; k < sides; k++) { const t = k / sides * TAU, x = Math.cos(t), y = Math.sin(t), q = (Math.abs(x) ** square + Math.abs(y) ** square) ** (-1 / square); at.push([0, 1, 2].map((i) => m[i] + (u[i] * x * rx + v[i] * y * ry) * q)); }
    });
    const tri = []; for (let r = 0; r < n - 1; r++) for (let k = 0; k < sides; k++) { const a = r * sides + k, b = r * sides + (k + 1) % sides, e = a + sides, f = b + sides; tri.push([a, b, f], [a, f, e]); }
    if (caps) for (const r of [0, n - 1]) { const m = at.length; at.push([...rings[r][0]]); for (let k = 0; k < sides; k++) { const a = r * sides + k, b = r * sides + (k + 1) % sides; tri.push(r ? [a, b, m] : [b, a, m]); } }
    const nor = at.map(() => [0, 0, 0]);
    for (const [a, b, e] of tri) { const s = at[a], w = cross(at[b].map((v, i) => v - s[i]), at[e].map((v, i) => v - s[i])); for (const k of [a, b, e]) for (let i = 0; i < 3; i++) nor[k][i] += w[i]; }
    // which way is out? the middle of the piece says so
    const mid = [0, 1, 2].map((i) => at.reduce((s, p) => s + p[i], 0) / at.length); let out = 0; at.forEach((p, i) => { for (let k = 0; k < 3; k++) out += nor[i][k] * (p[k] - mid[k]); }); const sg = out < 0 ? -1 : 1;
    at.forEach((p, i) => { const w = norm(nor[i]).map((v) => v * sg), r = Math.min(n - 1, (i / sides) | 0), b = typeof bone === 'function' ? bone(p[0], p[1], p[2], r) : [bone, bone, 0]; P.push(...p); N.push(...w); C.push(...c.map((v) => Math.round(Math.sqrt(v) * 255)), glow ? 255 : 0); B.push(b[0], b[1], Math.round(b[2] * 255), Math.round((ao ? ao(p[0], p[1], p[2]) : 1) * 255)); });
    for (const [a, b, e] of tri) I.push(...(sg > 0 ? [a, b, e] : [a, e, b]).map((v) => v + from));
  }
  const ball = (m, r, ink, bone, k = 1, o = {}) => loft([-0.98, -0.8, -0.4, 0.1, 0.55, 0.85, 0.98].map((t) => [[m[0], m[1], m[2] + t * r * k], r * Math.sqrt(1 - t * t), r * Math.sqrt(1 - t * t)]), ink, bone, { sides: 9, ...o });

  for (const i of [0, 1]) {
    const s = i ? 1 : -1, T = THIGH + i, S = SHIN + i, F = FOOT + i, U = ARM + i, L = FORE + i, x = (v) => s * v;
    // legs and boots
    loft([[[x(0.108), 0, 0.76], 0.080, 0.082], [[x(0.110), 0, 0.66], 0.092, 0.094], [[x(0.115), 0.008, 0.52], 0.088, 0.092], [[x(0.115), 0.01, 0.46], 0.086, 0.090], [[x(0.118), 0, 0.30], 0.080, 0.084]], 'trousers', (a, b, z) => [T, S, smooth(0.56, 0.42, z)], { sides: 9, ao: (a, b, z) => mix(1, 0.45, smooth(0.45, 0.75, z)) });
    loft([[[x(0.118), -0.005, 0.345], 0.098, 0.100], [[x(0.118), -0.005, 0.30], 0.106, 0.108], [[x(0.118), -0.005, 0.255], 0.096, 0.098]], 'sock', S, { sides: 9 });
    loft([[[x(0.118), -0.003, 0.28], 0.086, 0.088], [[x(0.12), -0.008, 0.16], 0.078, 0.084], [[x(0.12), -0.012, 0.085], 0.076, 0.086]], 'boot', (a, b, z) => [S, F, smooth(0.20, 0.10, z)], { sides: 9 });
    loft([[[x(0.12), -0.115, 0.066], 0.052, 0.050], [[x(0.12), -0.085, 0.072], 0.068, 0.066], [[x(0.124), 0.03, 0.072], 0.074, 0.066], [[x(0.128), 0.13, 0.060], 0.074, 0.054], [[x(0.130), 0.195, 0.052], 0.052, 0.042]], 'boot', F, { sides: 9, up: [1, 0, 0] });
    loft([[[x(0.12), -0.108, 0.014], 0.054, 0.016], [[x(0.124), 0.03, 0.014], 0.075, 0.016], [[x(0.130), 0.185, 0.016], 0.054, 0.016]], 'sole', F, { sides: 8, up: [1, 0, 0] });
    // sleeves and mittens
    const [ex, ey, ez] = AT.elbow, [wx, wy, wz] = AT.wrist;
    loft([[[x(0.165), 0, 1.415], 0.068, 0.075], [[x(0.205), 0, 1.37], 0.090, 0.092], [[x(0.236), -0.008, 1.24], 0.086, 0.088], [[x(ex - 0.004), ey, ez + 0.04], 0.080, 0.082], [[x(ex + 0.004), ey, ez - 0.04], 0.080, 0.082], [[x(mix(ex, wx, 0.72)), mix(ey, wy, 0.72), mix(ez, wz, 0.72)], 0.074, 0.076]], 'coat', (a, b, z, r) => r === 0 ? [U, CHEST, 0.6] : [U, L, smooth(1.18, 1.06, z)], { sides: 9, ao: (a, b, z) => mix(0.75, 1, smooth(0.16, 0.28, Math.abs(a))) });
    loft([0.66, 0.74, 0.86].map((t, k) => [[x(mix(ex, wx, t)), mix(ey, wy, t), mix(ez, wz, t)], [0.078, 0.092, 0.080][k], [0.080, 0.094, 0.082][k]]), 'cuff', L, { sides: 9 });
    loft([[[x(0.280), 0.012, 0.915], 0.050, 0.052], [[x(0.286), 0.022, 0.865], 0.060, 0.064], [[x(0.290), 0.034, 0.800], 0.056, 0.066], [[x(0.290), 0.044, 0.752], 0.034, 0.042]], 'mitten', L, { sides: 8 });
  }
  // the coat: its skirt is carried along a little by the legs
  const body = (x, y, z) => { if (z >= 0.95) return [HIPS, CHEST, smooth(0.95, 1.18, z)]; return [HIPS, THIGH + (x > 0 ? 1 : 0), smooth(0.95, 0.60, z) * 0.84 * smooth(0.0, 0.12, Math.abs(x))]; };
  loft([[[0, 0.005, 0.575], 0.268, 0.236], [[0, 0.004, 0.60], 0.278, 0.246], [[0, 0, 0.74], 0.264, 0.230], [[0, 0, 0.88], 0.244, 0.208], [[0, 0, 0.99], 0.224, 0.186], [[0, 0, 1.12], 0.236, 0.194], [[0, 0, 1.28], 0.238, 0.186], [[0, 0, 1.38], 0.215, 0.164], [[0, 0, 1.45], 0.140, 0.124], [[0, 0, 1.50], 0.092, 0.092]], 'coat', body, { sides: 16, square: 2.3, ao: (x, y, z) => mix(0.72, 1, smooth(0.56, 0.95, z)) * mix(1, 0.8, smooth(1.36, 1.46, z)) });
  loft([[[0, 0.005, 0.560], 0.270, 0.238], [[0, 0.005, 0.580], 0.284, 0.252], [[0, 0.004, 0.655], 0.274, 0.241]], 'hem', body, { sides: 16, square: 2.3, caps: false });
  loft([[[0, 0.005, 0.568], 0.262, 0.230], [[0, 0.005, 0.60], 0.06, 0.05]], 'sole', body, { sides: 16, square: 2.3, ao: () => 0.3 });
  loft([[[0, 0, 0.962], 0.233, 0.195], [[0, 0, 0.99], 0.240, 0.202], [[0, 0, 1.018], 0.233, 0.195]], 'strap', body, { sides: 16, square: 2.3, caps: false });
  // scarf, head, knitted cap
  loft(Array.from({ length: 15 }, (_, k) => { const a = k / 14 * TAU; return [[Math.sin(a) * 0.118, 0.008 + Math.cos(a) * 0.114, 1.498 - Math.cos(a) * 0.014], 0.062, 0.054]; }), 'wool', (x, y, z) => [CHEST, HEAD, 0.35], { sides: 8, up: [0, 0, 1], caps: false });
  loft([0, 0.25, 0.5, 0.75, 1].map((t) => [[-0.125, 0.125, 1.475 - t * 0.42], 0.066 + t * 0.014, 0.020]), 'wool', (x, y, z, r) => r < 1 ? [CHEST, TAIL, 0.5] : r < 3 ? [TAIL, TAIL + 1, r === 2 ? 0.5 : 0] : [TAIL + 1, TAIL + 1, 0], { sides: 8, square: 3, up: [1, 0, 0] });
  loft([[[-0.125, 0.125, 1.090], 0.081, 0.023], [[-0.125, 0.125, 1.045], 0.084, 0.024]], 'band', TAIL + 1, { sides: 8, square: 3, up: [1, 0, 0] });
  loft([[[0, 0.012, 1.500], 0.075, 0.078], [[0, 0.018, 1.550], 0.116, 0.122], [[0, 0.020, 1.620], 0.130, 0.138], [[0, 0.012, 1.700], 0.124, 0.130], [[0, 0, 1.76], 0.090, 0.095]], 'skin', HEAD, { sides: 11 });
  ball([0, 0.162, 1.612], 0.024, 'skin', HEAD, 1.1, { sides: 6 }); for (const x of [-0.052, 0.052]) ball([x, 0.143, 1.652], 0.016, 'eye', HEAD, 1.2, { sides: 6 });
  loft([[[0, 0.004, 1.672], 0.144, 0.150], [[0, 0.000, 1.692], 0.164, 0.170], [[0, -0.006, 1.738], 0.164, 0.170], [[0, -0.010, 1.762], 0.148, 0.153]], 'wool', HEAD, { sides: 12 });
  loft([[[0, -0.008, 1.735], 0.150, 0.155], [[0, -0.018, 1.795], 0.151, 0.156], [[0, -0.032, 1.858], 0.124, 0.129], [[0, -0.048, 1.905], 0.076, 0.080], [[0, -0.056, 1.922], 0.024, 0.026]], 'wool', HEAD, { sides: 12 });
  ball([0, -0.062, 1.958], 0.066, 'band', HEAD);
  // the pack with a rolled blanket on top and snowshoes tied behind
  loft([[[0, -0.262, 0.955], 0.130, 0.070], [[0, -0.265, 0.985], 0.158, 0.092], [[0, -0.268, 1.18], 0.162, 0.098], [[0, -0.262, 1.33], 0.150, 0.088], [[0, -0.255, 1.370], 0.115, 0.065]], 'canvas', PACK, { sides: 12, square: 4 });
  loft([[[0, -0.364, 1.010], 0.082, 0.020], [[0, -0.370, 1.030], 0.098, 0.036], [[0, -0.370, 1.120], 0.098, 0.036], [[0, -0.364, 1.140], 0.082, 0.020]], 'canvas', PACK, { sides: 8, square: 4 });
  loft([[-0.255, 0.050], [-0.235, 0.076], [-0.10, 0.080], [0.10, 0.080], [0.235, 0.076], [0.255, 0.050]].map(([x, r]) => [[x, -0.250, 1.438], r, r]), 'blanket', PACK, { sides: 10, up: [0, 0, 1] });
  for (const x of [-0.105, 0.105]) loft([[x - 0.016, 0.082], [x, 0.088], [x + 0.016, 0.082]].map(([u, r]) => [[u, -0.250, 1.438], r, r]), 'strap', PACK, { sides: 10, up: [0, 0, 1] });
  for (const s of [-1, 1]) {
    const lean = s * 0.30, at = (u, v, d) => [Math.cos(lean) * u + Math.sin(lean) * v, -0.402 - d, 1.165 - Math.sin(lean) * u + Math.cos(lean) * v], w = (t) => 0.094 * Math.sin(t) * (1 + 0.32 * Math.cos(t)), h = (t) => 0.335 * Math.cos(t), d = s > 0 ? 0.028 : 0;
    loft(Array.from({ length: 21 }, (_, k) => { const t = k / 20 * TAU; return [at(w(t), h(t), d), 0.0155, 0.0155]; }), 'ash', PACK, { sides: 5, up: [0, 1, 0], caps: false });
    loft([0.12, 0.45, 0.8, 1.2, 1.6, 2.1, 2.6, 3.0].map((t) => [at(0, h(t), d), Math.abs(w(t)) + 0.001, 0.004]), 'web', PACK, { sides: 6, up: [1, 0, 0] });
    for (const v of [0.12, -0.06]) loft([-1, 1].map((k) => [at(k * 0.092, v, d), 0.011, 0.011]), 'ash', PACK, { sides: 5, up: [0, 1, 0] });
  }
  // the lantern hangs below where the hand holds it
  const lamp = (list, ink, o) => loft(list.map(([z, r]) => [[0, 0, z], r, r]), ink, LAMP, { sides: 9, ...o });
  lamp([[-0.330, 0.050], [-0.326, 0.068], [-0.296, 0.068], [-0.288, 0.054]], 'brass'); lamp([[-0.290, 0.046], [-0.265, 0.056], [-0.215, 0.056], [-0.190, 0.044]], 'glass', { glow: 1 }); lamp([[-0.194, 0.064], [-0.182, 0.066], [-0.150, 0.034], [-0.128, 0.030], [-0.122, 0.016]], 'brass');
  for (const a of [0.6, 2.7, 4.8]) loft([[[Math.cos(a) * 0.062, Math.sin(a) * 0.062, -0.300], 0.006, 0.006], [[Math.cos(a) * 0.064, Math.sin(a) * 0.064, -0.180], 0.006, 0.006]], 'iron', LAMP, { sides: 4 });
  loft(Array.from({ length: 9 }, (_, k) => { const a = k / 8 * Math.PI; return [[Math.cos(a) * 0.062, 0, -0.185 + Math.sin(a) * 0.185], 0.006, 0.006]; }), 'iron', LAMP, { sides: 4, up: [0, 1, 0] });
  return { p: new Float32Array(P), n: new Float32Array(N), c: new Uint8Array(C), b: new Uint8Array(B), i: new Uint16Array(I) };
}

// ------------------------------------------------------------------ the way it moves
const add = (a, b, k = 1) => [a[0] + b[0] * k, a[1] + b[1] * k, a[2] + b[2] * k], far = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1], a[2] - b[2]);
const wrap = (a) => Math.atan2(Math.sin(a), Math.cos(a));
// axes of a body part: turned by yaw (0 looks along +y), then leaning ahead by pitch, then aside by roll
function axes(yaw, pitch = 0, roll = 0) {
  const s = Math.sin(yaw), c = Math.cos(yaw), sp = Math.sin(pitch), cp = Math.cos(pitch), sr = Math.sin(roll), cr = Math.cos(roll);
  const f0 = [s, c, 0], r0 = [c, -s, 0], u1 = [f0[0] * sp, f0[1] * sp, cp], f = [f0[0] * cp, f0[1] * cp, -sp], r = r0.map((v, i) => v * cr - u1[i] * sr), u = r0.map((v, i) => v * sr + u1[i] * cr);
  return [r, f, u];
}
const put = (o, A, p) => [0, 1, 2].map((i) => o[i] + A[0][i] * p[0] + A[1][i] * p[1] + A[2][i] * p[2]);

// axes of a part that runs from a to b, with pole ahead
const along = (a, b, pole) => { const u = norm([a[0] - b[0], a[1] - b[1], a[2] - b[2]]), r = norm(cross(pole, u)); return [r, cross(u, r), u]; };
const MADE = [-1, 1].flatMap((s) => { const m = (p) => [p[0] * s, p[1], p[2]]; return [along(m(AT.shoulder), m(AT.elbow), [0, 1, 0]), along(m(AT.elbow), m(AT.wrist), [0, 1, 0])]; });

export class Person {
  constructor(land) { this.land = land; this.bones = new Float32Array(BONES * 16); this.face = 0; this.reset([0, 0], 0, 0); }
  // stands still at p, looking along yaw
  reset(p, z, yaw) {
    this.face = yaw; this.z = z; this.was = [...p]; this.v = [0, 0]; this.lean = [0, 0]; this.phase = 0; this.pace = 0; this.go = 0; this.dip = 0; this.turn = 0; this.look = 0; this.time = 0;
    this.feet = [-1, 1].map((s) => { const at = this.rest(p, s); return { s, at, from: [...at], yaw, up: false, u: 0, timed: false, round: 0, now: at }; });
    this.hang = null; this.tail = null; this.pose(p, z, 0);
  }
  rest(p, s, k = 0.125) { const x = p[0] + Math.cos(this.face) * s * k, y = p[1] - Math.sin(this.face) * s * k; return [x, y, this.land.floor(x, y)]; }
  // print(x, y, direction) is called where a boot comes down; mind: something to look at, or null
  tick(dt, p, z, { print = null, mind = null, wind = 0, air = 0 } = {}) {
    this.time += dt; if (dt <= 0) { this.pose(p, z, 0); return; }
    const dx = p[0] - this.was[0], dy = p[1] - this.was[1], gone = Math.hypot(dx, dy); if (gone > 1.5) { this.reset(p, z, this.face); return; }
    this.was = [...p]; const v0 = this.v, k = 1 - Math.exp(-dt * 16), vx = mix(v0[0], dx / dt, k), vy = mix(v0[1], dy / dt, k), ax = (vx - v0[0]) / dt, ay = (vy - v0[1]) / dt; this.v = [vx, vy];
    const pace = this.pace = Math.hypot(vx, vy), moving = pace > 0.22, run = this.run = smooth(2.9, 4.2, pace);
    // turn to where the feet are going
    if (moving) { const t = wrap(Math.atan2(vx, vy) - this.face), q = clamp(t * (1 - Math.exp(-dt * 11)), -9 * dt, 9 * dt); this.face += q; this.turn += (q / dt * 0.05 - this.turn) * (1 - Math.exp(-dt * 8)); } else this.turn *= Math.exp(-dt * 8);
    this.z += (z - this.z) * (1 - Math.exp(-dt * 14));
    // one round of the gait is two steps; it advances with the ground covered, so feet and ground agree
    const step = this.step = mix(0.50 + 0.10 * Math.min(pace, 3), 1.30, run), duty = this.duty = mix(0.61, 0.37, run), dir = moving ? [vx / pace, vy / pace] : [Math.sin(this.face), Math.cos(this.face)];
    if (moving && !this.go) {                                // off with the foot that is farther back
      const back = this.feet.map((f) => (f.at[0] - p[0]) * dir[0] + (f.at[1] - p[1]) * dir[1]), i = this.feet[0].up ? 0 : this.feet[1].up ? 1 : back[0] < back[1] ? 0 : 1; this.phase = duty + 0.001 - i * 0.5;
    }
    this.go = moving ? 1 : 0; if (moving) this.phase += gone / (2 * step);
    this.feet.forEach((f, i) => {
      const q = this.phase + i * 0.5, u = q - Math.floor(q), side = mix(0.125, 0.075, run);
      if (moving) {
        const round = Math.floor(q);
        if (f.up ? f.timed || f.round === round : u >= duty) { // in the air, on the way to where the body will be
          if (!f.up || f.timed) { f.from = f.up ? f.now : [...f.at]; f.up = true; f.timed = false; f.round = round; f.u0 = Math.min(u, 0.9); f.yaw0 = f.yaw; }
          f.u = clamp((u - f.u0) / (1 - f.u0), 0, 1); const left = (1 - u) * 2 * step + duty * step * 0.94, x = p[0] + dir[0] * left, y = p[1] + dir[1] * left; f.to = this.rest([x, y], f.s, side);
        } else if (f.up) this.down(f, print);
        f.push = f.up ? 0 : smooth(0.62, 1, u / duty);       // the heel comes up before the foot leaves the ground
      } else {
        f.push = (f.push || 0) * Math.exp(-dt * 14); const home = this.rest(p, f.s), other = this.feet[1 - i];
        if (!f.up && !other.up && (far(f.at, home) > 0.10 || Math.abs(wrap(f.yaw - this.face)) > 0.45) && (far(f.at, home) >= far(other.at, this.rest(p, other.s)) || i === 0)) { f.up = true; f.u = 0; f.from = [...f.at]; f.yaw0 = f.yaw; }
        if (f.up) { if (!f.timed && f.u > 0) { f.from = f.now; f.u = 0; f.yaw0 = f.yaw; } f.timed = true; f.to = home; f.u = Math.min(1, f.u + dt / 0.26); if (f.u >= 1) this.down(f, print); }
      }
    });
    // leaning into it: ahead with speed, up a slope, back when braking, aside in a turn
    const f = [Math.sin(this.face), Math.cos(this.face)], e = this.land.floor(p[0] + f[0] * 0.4, p[1] + f[1] * 0.4) - this.land.floor(p[0] - f[0] * 0.4, p[1] - f[1] * 0.4), want = 0.045 + 0.05 * Math.min(pace / 2.4, 1) + 0.15 * run + clamp(e * 0.28, -0.08, 0.22) + clamp((ax * f[0] + ay * f[1]) * 0.012, -0.12, 0.12);
    this.lean[0] += (want - this.lean[0]) * (1 - Math.exp(-dt * 7)); this.lean[1] += (clamp(this.turn * pace * 0.35, -0.2, 0.2) - this.lean[1]) * (1 - Math.exp(-dt * 7));
    let look = 0; if (mind) { const t = wrap(Math.atan2(mind[0] - p[0], mind[1] - p[1]) - this.face); look = Math.abs(t) < 2 ? clamp(t, -1.05, 1.05) : 0; } else if (!moving) look = 0.42 * Math.sin(this.time * 0.37) * smooth(0.1, 0.8, Math.sin(this.time * 0.21 + 1)); this.look += (look - this.look) * (1 - Math.exp(-dt * 4));
    this.wind = wind; this.air = air; this.pose(p, z, dt);
  }
  down(f, print) { f.up = false; f.u = 0; f.at = f.to || f.at; f.yaw = this.face + f.s * 0.09; if (print) print(f.at[0], f.at[1], Math.PI / 2 - f.yaw); }

  bone(i, joint, A, at, made = null) {                       // a part turned to the axes A, with its joint at that place. made: the axes it has in the shape, if not upright
    if (made) A = [0, 1, 2].map((c) => [0, 1, 2].map((r) => A[0][r] * made[0][c] + A[1][r] * made[1][c] + A[2][r] * made[2][c]));
    const m = this.bones, o = i * 16; for (let c = 0; c < 3; c++) { for (let r = 0; r < 3; r++) m[o + c * 4 + r] = A[c][r]; m[o + c * 4 + 3] = 0; }
    for (let r = 0; r < 3; r++) m[o + 12 + r] = at[r] - A[0][r] * joint[0] - A[1][r] * joint[1] - A[2][r] * joint[2]; m[o + 15] = 1;
  }
  // two parts between a and b, bending towards pole: gives the bend and the axes of both. rest: the axis each part has in the shape
  bend(a, b, l0, l1, pole) {
    let d = [b[0] - a[0], b[1] - a[1], b[2] - a[2]], l = Math.hypot(...d); const most = (l0 + l1) * 0.998; if (l > most) { d = d.map((v) => v * most / l); l = most; b = add(a, d); } const n = d.map((v) => v / Math.max(l, 1e-6)), c = clamp((l0 * l0 + l * l - l1 * l1) / (2 * l0 * Math.max(l, 1e-6)), -1, 1), h = Math.sqrt(1 - c * c) * l0;
    const k = pole[0] * n[0] + pole[1] * n[1] + pole[2] * n[2], q = norm(pole.map((v, i) => v - n[i] * k)), m = a.map((v, i) => v + n[i] * c * l0 + q[i] * h); return [m, b, q];
  }
  pose(p, z, dt) {
    const T = this.time, run = this.run || 0, pace = Math.min((this.pace || 0) / 2.4, 1), sw = Math.sin(this.phase * TAU), H = [];
    // where the ankles are
    const ank = this.feet.map((f) => {
      let q = [...f.at], pitch = -0.62 * (f.push || 0), yaw = f.yaw;
      if (f.up) {
        const u = f.u, e = u * u * (3 - 2 * u), to = f.to || f.at, high = f.timed ? 0.07 : mix(0.13, 0.24, run); q = [mix(f.from[0], to[0], e), mix(f.from[1], to[1], e), mix(f.from[2], to[2], smooth(0, 0.75, u)) + high * Math.sin(Math.PI * u ** 0.8)];
        yaw = f.yaw0 + wrap(this.face + f.s * 0.09 - f.yaw0) * e; pitch = f.timed ? 0 : mix(-0.62, 0.30, smooth(0.05, 0.7, u)) * (1 - smooth(0.86, 1, u)) - 0.35 * run * Math.sin(Math.PI * Math.min(u * 1.4, 1));
      }
      f.now = q; const A = axes(yaw, -pitch), toe = 0.17 * (f.push || 0); H.push(A);
      return [q[0] + Math.sin(yaw) * (-0.01 + toe * 0.16), q[1] + Math.cos(yaw) * (-0.01 + toe * 0.16), q[2] + AT.ankle[2] + (f.up ? 0 : toe * 0.55)];
    });
    // hips as high as both legs allow
    const face = this.face, f2 = [Math.sin(face), Math.cos(face), 0], shift = sw * 0.022 * pace, tilt = sw * 0.035 * pace, base = [p[0] + Math.cos(face) * shift, p[1] - Math.sin(face) * shift, z]; let hip = 0.875 + (run ? 0.035 * run * (Math.cos(this.phase * 2 * TAU + 0.5) - 0.6) : 0) - 0.02 * pace, HA = axes(face + sw * -0.10 * pace, this.lean[0] * 0.35, tilt - this.lean[1] * 0.4);
    this.feet.forEach((f, i) => { if (f.up) return; const j = put([base[0], base[1], 0], HA, [f.s * AT.hip[0], 0, 0]), r = Math.hypot(ank[i][0] - j[0], ank[i][1] - j[1]), L = (LEG[0] + LEG[1]) * 0.992; hip = Math.min(hip, ank[i][2] - z + Math.sqrt(Math.max(L * L - r * r, 0.16)) - j[2] * 0); });
    hip = Math.max(hip, 0.62); this.dip = dt > 0 ? this.dip + (hip - this.dip) * (1 - Math.exp(-dt * 22)) : hip; const root = [base[0], base[1], z + this.dip];
    this.bone(HIPS, [0, 0, 0.88], HA, root);
    this.feet.forEach((f, i) => {
      const a = put(root, HA, [f.s * AT.hip[0], 0, 0]), pole = norm([H[i][1][0] + f2[0] + Math.cos(face) * f.s * 0.12, H[i][1][1] + f2[1] - Math.sin(face) * f.s * 0.12, 0.25]), [k, b, q] = this.bend(a, ank[i], LEG[0], LEG[1], pole);
      this.bone(THIGH + i, [f.s * AT.hip[0], 0, AT.hip[2]], along(a, k, q), a); this.bone(SHIN + i, [f.s * AT.knee[0], AT.knee[1], AT.knee[2]], along(k, b, q), k); this.bone(FOOT + i, [f.s * AT.ankle[0], AT.ankle[1], AT.ankle[2]], H[i], b);
    });
    // trunk, head and pack
    const breath = Math.sin(T * 1.9) * 0.5 + 0.5, CA = axes(face + sw * 0.13 * pace, this.lean[0] + 0.012 * breath, -this.lean[1] - tilt * 0.5), waist = put(root, HA, [0, 0, 0.12]); this.bone(CHEST, [0, 0, 1.0], CA, waist); this.chest = CA;
    const neck = put(waist, CA, [0, 0, 0.47]); this.bone(HEAD, AT.neck, axes(face + this.look, this.lean[0] * 0.45 - 0.02 + 0.02 * Math.abs(sw) * pace, 0), neck); this.eyes = neck;
    this.bone(PACK, [0, -0.17, 1.15], axes(face + sw * 0.10 * pace, this.lean[0] + 0.05 * Math.sin(this.phase * 2 * TAU - 0.9) * pace * mix(0.5, 1, run), -this.lean[1] - tilt * 0.8), put(waist, CA, [0, -0.17, 0.15 + 0.012 * Math.cos(this.phase * 2 * TAU - 0.9) * pace]));
    // arms: the left one swings, the right one holds the lantern out
    const hands = [];
    for (const i of [0, 1]) {
      const s = i ? 1 : -1, sh = put(waist, CA, [s * AT.shoulder[0], 0, AT.shoulder[2] - 1.0]); let to;
      if (!i) { const a = sw * mix(0.36, 0.62, run) * pace, up = mix(0.03, 0.19, run) * pace; to = put(sh, CA, [s * (0.085 - 0.03 * run), 0.03 + Math.sin(a) * 0.42 + 0.10 * run * pace, -0.485 + (1 - Math.cos(a)) * 0.3 + up + Math.max(Math.sin(a), 0) * 0.10]); }
      else { const a = -sw * 0.05 * pace; to = put(sh, CA, [0.115, 0.285 + a, -0.215 + 0.018 * Math.cos(this.phase * 2 * TAU) * pace + 0.006 * breath]); }
      const [e, w, q] = this.bend(sh, to, REACH[0], REACH[1], i ? add(add([0, 0, -1], CA[0], 0.55), CA[1], -0.7) : add(CA[1], CA[0], 0.25).map((v) => -v)), pl = q.map((v) => -v);
      this.bone(ARM + i, [s * AT.shoulder[0], 0, AT.shoulder[2]], along(sh, e, pl), sh, MADE[i * 2]); this.bone(FORE + i, [s * AT.elbow[0], AT.elbow[1], AT.elbow[2]], along(e, w, pl), e, MADE[i * 2 + 1]); hands.push(add(w, norm([w[0] - e[0], w[1] - e[1], w[2] - e[2]]), 0.075));
    }
    // the lantern hangs from the hand, the end of the scarf from the neck: both lag behind, and the wind takes hold of the scarf
    const h = hands[1], t0 = put(neck, CA, AT.tail.map((v, i) => v - AT.neck[i])), gust = (this.wind || 0) * (0.65 + 0.35 * Math.sin(T * 1.7) + 0.25 * Math.sin(T * 4.3 + 1)), n = Math.max(1, Math.ceil(dt / 0.012));
    if (!this.hang || far(this.hang[0], h) > 1) { this.hang = [add(h, [0, 0, -0.24])]; this.hang[1] = [...this.hang[0]]; this.tail = [0, 1].map((i) => { const q = add(t0, [-f2[0] * 0.05 * (i + 1), -f2[1] * 0.05 * (i + 1), -TAILS * (i + 1)]); return [q, [...q]]; }); this.h0 = h; this.t0 = t0; }
    if (dt > 0) for (let k = 1; k <= n; k++) {
      const g = dt / n, a = this.h0.map((v, i) => mix(v, h[i], k / n)), b = this.t0.map((v, i) => mix(v, t0[i], k / n));
      const swing = (o, damp, w, pull) => { const [q, was] = o, v = q.map((c, i) => (c - was[i]) * Math.exp(-g * damp)); o[1] = [...q]; o[0] = [q[0] + v[0] + w[0] * g * g, q[1] + v[1] + w[1] * g * g, q[2] + v[2] - pull * g * g]; }, tie = (o, to, l) => { const d = far(o[0], to) || 1e-6; o[0] = o[0].map((c, i) => to[i] + (c - to[i]) * l / d); };
      const hang = [this.hang[0], this.hang[1]]; swing(hang, 2.6, [gust * 0.86 * 0.5, -gust * 0.5 * 0.5], 9.8); tie(hang, a, 0.24); this.hang = hang;
      this.tail.forEach((o, i) => { swing(o, 5.5, [0.86 * gust * 6 - this.v[0] * 2.2, -0.5 * gust * 6 - this.v[1] * 2.2], 9.8); tie(o, i ? this.tail[0][0] : b, TAILS);
        const c = put(waist, CA, [0, 0, 0.2]), rx = o[0][0] - c[0], ry = o[0][1] - c[1], x = rx * CA[0][0] + ry * CA[0][1], y = rx * f2[0] + ry * f2[1], l = Math.hypot(x / 0.30, y / 0.235);       // it lies on the coat, not in it, and goes round the pack
        if (l < 1) { const m = 1 / Math.max(l, 0.05) - 1; o[0][0] += (CA[0][0] * x + f2[0] * y) * m; o[0][1] += (CA[0][1] * x + f2[1] * y) * m; } if (y < -0.12 && x > -0.32) { o[0][0] += CA[0][0] * (-0.32 - x); o[0][1] += CA[0][1] * (-0.32 - x); } });
    }
    this.h0 = h; this.t0 = t0; const LA = along(h, this.hang[0], CA[1]); this.bone(LAMP, [0, 0, 0], LA, h); this.light = put(h, LA, [0, 0, -0.24]);
    this.bone(TAIL, AT.tail, along(t0, this.tail[0][0], CA[1]), t0); this.bone(TAIL + 1, [AT.tail[0], AT.tail[1], AT.tail[2] - TAILS], along(this.tail[0][0], this.tail[1][0], CA[1]), this.tail[0][0]);
  }
}
