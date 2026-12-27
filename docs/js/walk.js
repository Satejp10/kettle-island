// Where one can walk, and the walker, the wolf and the crows that move about there.
import { clamp, mix, smooth } from './maths.js';

export const EYE = 1.66;                                     // eyes above the snow
const TAU = Math.PI * 2, turnTo = (a, b) => { const d = (b - a) % TAU; return d > Math.PI ? d - TAU : d < -Math.PI ? d + TAU : d; };

export class Land {
  constructor({ head: h, c }) { this.n = h.nav; this.z = c.nz; this.d = c.nd; this.b = c.nb; this.s = h.snow; this.hs = c.hs; }
  at(a, x, y) {
    const n = this.n, u = clamp((x - n.box[0]) / n.res, 0, n.w - 1.001), v = clamp((y - n.box[1]) / n.res, 0, n.h - 1.001), i = u | 0, j = v | 0, f = u - i, k = v - j, o = j * n.w + i;
    return (a[o] * (1 - f) + a[o + 1] * f) * (1 - k) + (a[o + n.w] * (1 - f) + a[o + n.w + 1] * f) * k;
  }
  floor(x, y) { return this.at(this.z, x, y) / 512 - 0.5; }
  room(x, y) { return (this.at(this.d, x, y) - 128) / 127 * 1.2; }     // metres left before something is in the way
  boards(x, y) { return this.at(this.b, x, y) > 0.3; }
  snow(x, y) { const s = this.s, i = Math.round((x - s.box[0]) / s.res), j = Math.round((y - s.box[1]) / s.res); return i < 0 || j < 0 || i >= s.w || j >= s.h ? 9 : this.hs[j * s.w + i] * s.step + s.lo; }
  // one short move: slides along whatever is in the way, never climbs a ledge
  move(p, dx, dy) {
    const n = Math.max(1, Math.ceil(Math.hypot(dx, dy) / 0.05)), z0 = this.floor(p[0], p[1]); let z = z0;
    for (let i = 0; i < n; i++) {
      let x = p[0] + dx / n, y = p[1] + dy / n;
      for (let k = 0; k < 4; k++) {
        const r = this.room(x, y);
        if (r >= 0.02) break;
        const e = 0.12, gx = this.room(x + e, y) - this.room(x - e, y), gy = this.room(x, y + e) - this.room(x, y - e), l = Math.hypot(gx, gy);
        if (l < 1e-4) break;
        x += gx / l * (0.02 - r); y += gy / l * (0.02 - r);
      }
      const q = this.floor(x, y);
      if (this.room(x, y) < -0.03 || Math.abs(q - z) > 0.17) break;
      p[0] = x; p[1] = y; z = q;
    }
  }
  // the nearest place with room to stand
  near(x, y, far = 2) {
    if (this.room(x, y) > 0.1) return [x, y];
    for (let r = 0.2; r <= far; r += 0.2) for (let k = 0; k < 16; k++) { const a = k / 16 * TAU, u = x + Math.cos(a) * r, v = y + Math.sin(a) * r; if (this.room(u, v) > 0.1) return [u, v]; }
    return null;
  }
  // where a line of sight meets the ground
  meet(eye, dir) {
    if (dir[2] > -0.02) return null;
    let was = null;
    for (let t = (12.5 - eye[2]) / dir[2]; t < 220; t += 0.15) {
      if (t < 0) continue;
      const x = eye[0] + dir[0] * t, y = eye[1] + dir[1] * t, z = eye[2] + dir[2] * t;
      if (z < this.floor(x, y) + 0.05) return this.near(x, y);
      if (z < -0.5) return was;
    }
    return null;
  }
  // is the straight line from a to b good to walk on?
  open(a, b) {
    const l = Math.hypot(b[0] - a[0], b[1] - a[1]), n = Math.max(1, Math.ceil(l / 0.08)); let z = this.floor(a[0], a[1]);
    for (let i = 1; i <= n; i++) { const x = mix(a[0], b[0], i / n), y = mix(a[1], b[1], i / n), q = this.floor(x, y); if (this.room(x, y) < 0.05 || Math.abs(q - z) > 0.15) return false; z = q; }
    return true;
  }
  // the way from a to b on foot: the corners it goes round, or null. A* over the walking map, 10 cm to a cell
  route(a, b) {
    const { w: W, h: H, box, res } = this.n, D = this.d, Z = this.z, N = W * H, m = this.maze ||= { g: new Float32Array(N), from: new Int32Array(N), seen: new Uint16Array(N), done: new Uint16Array(N), round: 0, id: new Int32Array(N), key: new Float32Array(N) };
    if (++m.round > 65000) { m.seen.fill(0); m.done.fill(0); m.round = 1; }
    const { g, from, seen, done, id, key, round } = m, ok = (i) => D[i] > 134, at = (i) => [box[0] + (i % W) * res, box[1] + ((i / W) | 0) * res];
    const cell = (p) => { const x = Math.round((p[0] - box[0]) / res), y = Math.round((p[1] - box[1]) / res); for (let r = 0; r < 14; r++) for (let j = -r; j <= r; j++) for (let i = -r; i <= r; i++) { if (Math.max(Math.abs(i), Math.abs(j)) !== r || x + i < 1 || y + j < 1 || x + i > W - 2 || y + j > H - 2) continue; const k = (y + j) * W + x + i; if (ok(k)) return k; } return -1; };
    const s = cell(a), e = cell(b); if (s < 0 || e < 0) return null;
    const ex = e % W, ey = (e / W) | 0, guess = (i) => { const x = Math.abs(i % W - ex), y = Math.abs(((i / W) | 0) - ey); return (Math.max(x, y) + 0.414 * Math.min(x, y)) * 1.3; };
    let n = 0; const push = (i, k) => { let c = n++; while (c) { const p = (c - 1) >> 1; if (key[p] <= k) break; key[c] = key[p]; id[c] = id[p]; c = p; } key[c] = k; id[c] = i; };
    const pop = () => { const top = id[0], k = key[--n], i = id[n]; let c = 0; for (;;) { let q = 2 * c + 1; if (q >= n) break; if (q + 1 < n && key[q + 1] < key[q]) q++; if (key[q] >= k) break; key[c] = key[q]; id[c] = id[q]; c = q; } key[c] = k; id[c] = i; return top; };
    const to = [1, -1, W, -W, W + 1, W - 1, 1 - W, -W - 1];
    g[s] = 0; seen[s] = round; from[s] = s; push(s, guess(s));
    while (n) {
      const i = pop(); if (i === e) break; if (done[i] === round) continue; done[i] = round; const gi = g[i], zi = Z[i];
      for (let q = 0; q < 8; q++) {
        const j = i + to[q]; if (j < 0 || j >= N) continue; const r = D[j]; if (r <= 134 || done[j] === round) continue;
        const l = q < 4 ? 1 : 1.414, up = Math.abs(Z[j] - zi) / 512; if (up > 0.2 * l) continue;
        const c = gi + l + up * 6 + (r < 165 ? (165 - r) * 0.05 : 0);                                                          // rather not squeeze past things
        if (seen[j] === round && c >= g[j]) continue; if (n >= N) return null; seen[j] = round; g[j] = c; from[j] = i; push(j, c + guess(j));
      }
    }
    if (seen[e] !== round) return null;
    const line = [at(e)]; for (let i = e; i !== s;) { i = from[i]; line.push(at(i)); } line.reverse();
    const out = [line[0]]; for (let i = 0; i < line.length - 1;) { let j = Math.min(line.length - 1, i + 160); while (j > i + 1 && !this.open(line[i], line[j])) j = i + Math.max(1, ((j - i) * 0.75) | 0); out.push(line[j]); i = j; }
    return out;
  }
}

// A walk to a place somebody pointed at: which way to go now, until it is there or something keeps it from going on.
export class Trip {
  constructor(land, from, to, run) { this.land = land; this.line = land.route(from, to); this.i = 1; this.run = run; this.end = this.line && this.line[this.line.length - 1]; this.time = 0; this.was = [...from]; this.tries = 0; }
  // [east, north], at most 1 long; null when it is over
  tick(dt, p) {
    const L = this.line; if (!L) return null;
    const left = Math.hypot(this.end[0] - p[0], this.end[1] - p[1]); if (left < 0.12) return null;
    while (this.i < L.length - 1 && (Math.hypot(L[this.i][0] - p[0], L[this.i][1] - p[1]) < 0.16 || this.land.open(p, L[this.i + 1]))) this.i++;
    if ((this.time += dt) > 0.9) {
      if (Math.hypot(this.was[0] - p[0], this.was[1] - p[1]) < 0.12) { if (++this.tries > 2) return null; this.line = this.land.route(p, this.end); this.i = 1; if (!this.line) return null; }
      this.time = 0; this.was = [...p];
    }
    const q = this.line[Math.min(this.i, this.line.length - 1)], x = q[0] - p[0], y = q[1] - p[1], l = Math.hypot(x, y) || 1, k = clamp(left / (this.run ? 1.1 : 0.55), 0.3, 1); return [x / l * k, y / l * k];
  }
}

export class Walker {
  constructor(land, world) { this.land = land; this.world = world; this.p = [3.6, -22.4]; this.z = land.floor(3.6, -22.4); this.v = [0, 0]; this.yaw = 0.199; this.pitch = 0.128; this.far = 0; this.foot = 1; this.next = 0.4; this.sway = 0; this.swing = 0; this.gone = 0; this.marks = true; }
  put(x, y) { this.p = [x, y]; this.z = this.land.floor(x, y); this.v = [0, 0]; this.next = this.gone + 0.4; }
  // ahead and aside: -1..1 as the person asks; yaw 0 looks north (+y), 90 degrees looks east (+x)
  tick(dt, ahead, aside, run) {
    const l = Math.hypot(ahead, aside), k = l > 1 ? 1 / l : 1, s = Math.sin(this.yaw), c = Math.cos(this.yaw), [x, y] = this.p, w = this.world;
    const up = this.land.floor(x + this.v[0] * 0.25, y + this.v[1] * 0.25) - this.land.floor(x, y), slow = 1 - clamp(up * 0.9, 0, 0.35), sp = (run ? 4.6 : 2.35) * slow;
    const tx = (s * ahead + c * aside) * k * sp, ty = (c * ahead - s * aside) * k * sp, e = 1 - Math.exp(-dt * (l > 0.01 ? 7 : 10));
    this.v[0] += (tx - this.v[0]) * e; this.v[1] += (ty - this.v[1]) * e;
    if (Math.hypot(...this.v) > 0.02) this.land.move(this.p, this.v[0] * dt, this.v[1] * dt);
    const gx = this.p[0] - x, gy = this.p[1] - y, d = Math.hypot(gx, gy), pace = dt > 0 ? d / dt : 0;
    if (dt > 0 && pace < Math.hypot(...this.v) * 0.5) { this.v[0] = mix(this.v[0], gx / dt, 0.5); this.v[1] = mix(this.v[1], gy / dt, 0.5); }
    this.gone += d; this.swing += ((pace > 0.3 ? clamp(pace / 3, 0.35, 0.75) : 0) - this.swing) * (1 - Math.exp(-dt * 8)); this.sway += d * Math.PI / (run ? 1.05 : 0.74);
    if (d > 0) this.dir = Math.atan2(gy, gx);
    const f = this.land.floor(...this.p); this.z += (f - this.z) * (1 - Math.exp(-dt * 9));
    if (this.gone > this.next) {                             // every step leaves a print, but not on boards or bare ice
      this.next = this.gone + (run ? 1.05 : 0.74); this.foot = -this.foot;
      const [px, py] = this.p;
      if (w && this.marks && this.dir !== undefined && !this.land.boards(px, py) && this.land.snow(px, py) > 0.03 && px > -37 && px < 39 && py > -27 && py < 35 && w.steps.length < 6000) w.step(px, py, this.dir, this.foot);
    }
  }
  eye(calm) { return [this.p[0], this.p[1], this.z + EYE + (calm ? 0 : Math.abs(Math.sin(this.sway)) * this.swing * 0.05 - this.swing * 0.02)]; }
}

// The wolf keeps to its own tracks round the island. It watches, and moves on when somebody comes close.
export const ROUND = [
  [25.7, 8.2], [25.1, 10.2], [24.1, 12], [24.1, 14.1], [25, 15.8], [26.7, 16.8], [25.3, 17.4], [23.2, 18], [21.1, 18.6], [19, 18.6], [16.9, 18.6], [14.8, 18.8],
  [13, 20.3], [10.9, 20.3], [8.9, 19.6], [7.6, 17.7], [5.5, 17.3], [4, 18.9], [2.5, 20.4], [1.3, 22.1], [-0.8, 22.8], [-2.9, 22.8], [-5, 22.7], [-6.8, 21.4],
  [-8.9, 21.1], [-11, 21.6], [-13.1, 20.8], [-15.2, 20.1], [-17.3, 20.1], [-19.4, 20.1], [-21.5, 19.5], [-23.3, 18], [-24.8, 16.5], [-26.6, 15.2], [-28.3, 14],
  [-29.6, 12.3], [-31, 10.8], [-31.4, 8.7], [-32.2, 6.6], [-32.5, 4.5], [-32.9, 2.4], [-32.9, 0.3], [-32.9, -1.8], [-32.9, -3.9], [-32.9, -6], [-33.7, -7.8],
  [-33.5, -9.6], [-32, -11.1], [-31.1, -12.9], [-30.2, -14.7], [-28.7, -16.2], [-27.2, -17.6], [-25.4, -18.6], [-23.9, -20.1], [-22.1, -21], [-20, -21], [-17.9, -21.3],
  [-15.8, -21.3], [-13.7, -21.7], [-12.2, -23], [-10.1, -23.4], [-8, -23.4], [-5.9, -23.4], [-3.8, -23.4], [-1.7, -23.4], [0.4, -23.4], [2.5, -23.4], [4.6, -24],
  [6.4, -25.1], [8.5, -25], [10.3, -23.6], [12.4, -23.4], [14.5, -23.4], [16.6, -23.4], [18.7, -23.4], [20.8, -23.4], [22.9, -22.9], [24.7, -21.3], [26.5, -20.1],
  [28.6, -20], [30.4, -18.6], [31.9, -17.1], [33.4, -15.6], [34.8, -13.8], [35.1, -11.7], [36.5, -9.9], [36.7, -7.8], [36.7, -5.7], [36.7, -3.6], [36.9, -1.5],
  [35.5, 0.3], [34.1, 2.1], [33.4, 4.2], [31.9, 5.6], [29.8, 6], [27.7, 6.6], [26, 7.8]
];
const REST = [0, 34, 51, 81];                              // places where it likes to sit
export class Wolf {
  constructor(land) {
    this.land = land; const P = ROUND, n = P.length, L = this.line = []; this.rest = [];
    for (let i = 0; i < n; i++) {
      const [a, b, c, d] = [P[(i + n - 1) % n], P[i], P[(i + 1) % n], P[(i + 2) % n]], m = Math.ceil(Math.hypot(c[0] - b[0], c[1] - b[1]) / 0.25);
      if (REST.includes(i)) this.rest.push(L.length);
      for (let k = 0; k < m; k++) { const t = k / m; L.push([0, 1].map((q) => 0.5 * (2 * b[q] + (c[q] - a[q]) * t + (2 * a[q] - 5 * b[q] + 4 * c[q] - d[q]) * t * t + (3 * b[q] - a[q] - 3 * c[q] + d[q]) * t * t * t))); }
    }
    this.gap = L.map((p, i) => Math.hypot(L[(i + 1) % L.length][0] - p[0], L[(i + 1) % L.length][1] - p[1]));
    this.s = 0; this.way = 1; this.v = 0; this.face = 3.55; this.head = 0; this.sway = 0; this.sat = 9; this.to = -1; this.pr = 0;
  }
  spot(s) { const L = this.line, n = L.length, i = Math.floor(s), f = s - i, a = L[((i % n) + n) % n], b = L[(((i + 1) % n) + n) % n]; return [mix(a[0], b[0], f), mix(a[1], b[1], f)]; }
  away(s, p) { const q = this.spot(s); return Math.hypot(q[0] - p[0], q[1] - p[1]); }
  tick(dt, who, w) {
    const n = this.line.length, d = this.away(this.s, who); let go = 0;
    if (this.to < 0) {
      this.sat += dt;
      if (d < 11 && this.sat > 1) {                          // off, the way that leads away
        this.way = this.away(this.s + 24, who) > this.away(this.s - 24, who) ? 1 : -1; this.to = 0;
      }
    }
    if (this.to >= 0) {
      if (this.away(this.s + this.way * 16, who) < Math.min(d, 9)) this.way = -this.way;                                    // somebody stands in the way: turn round
      go = d < 9 ? 6.2 : 3.6; const at = ((this.s % n) + n) % n;
      if (d > 24 && this.rest.some((r) => Math.abs(r - at) < 1.5)) { this.to = -1; this.sat = 0; go = 0; }
    }
    this.v += (go - this.v) * (1 - Math.exp(-dt * 2.6));
    if (go === 0 && this.v < 0.15) this.v = 0;
    this.s += this.way * this.v * dt / 0.25; this.sway += this.v * dt * 4.4; this.pr += this.v * dt;
    const p = this.spot(this.s), q = this.spot(this.s + this.way * 3), look = Math.atan2(who[1] - p[1], who[0] - p[0]);
    if (this.v > 0.2) this.face += clamp(turnTo(this.face, Math.atan2(q[1] - p[1], q[0] - p[0])), -3.2 * dt, 3.2 * dt);
    else if (Math.abs(turnTo(this.face, look)) > 1.15) this.face += clamp(turnTo(this.face, look), -0.5 * dt, 0.5 * dt);      // turns to keep you in sight
    this.head += (clamp(this.v > 0.2 ? 0 : turnTo(this.face, look), -1.05, 1.05) - this.head) * (1 - Math.exp(-dt * 2.2));
    if (this.pr > 0.55) { this.pr = 0; this.side = -(this.side || 1); if (w && this.land.snow(...p) > 0.03 && w.steps.length < 6000 && p[0] > -37 && p[0] < 39 && p[1] > -27 && p[1] < 35) w.print([p[0] - Math.sin(this.face) * this.side * 0.08, p[1] + Math.cos(this.face) * this.side * 0.08, this.face, 0.15, 0.12, 0.05]); }
    const z = this.land.floor(...p) + 0.0, c = Math.cos(this.face), s = Math.sin(this.face);
    return { kind: 'wolf', m: new Float32Array([c, s, 0, 0, -s, c, 0, 0, 0, 0, 1, 0, p[0], p[1], z, 1]), pose: [1, this.sway, Math.min(0.62, this.v * 0.16), this.head] };
  }
}

// Crows wheel over the ruined tower by day. At night and in the storm they are away.
const BIRDS = [[-13, 5.5, 11.2, 6.5, 0.36, 0], [-13, 5.5, 12.6, 8.5, 0.30, 2.2], [-12, 6.5, 10.4, 5.2, 0.42, 3.9], [-14, 4.5, 13.8, 10, 0.27, 5.0], [-10, 8, 15.5, 13, -0.24, 1.0]];
export function crows(t, out) {                              // out: 0 here, 1 flown off
  if (out > 0.98) return [];
  return BIRDS.map(([x, y, z, r, v, o]) => {
    const a = t * v + o, R = (r + Math.sin(t * 0.21 + o) * 1.2) * (1 + out * 7), dir = a + Math.sign(v) * Math.PI / 2, c = Math.cos(dir), s = Math.sin(dir), bank = -Math.sign(v) * 0.34, cb = Math.cos(bank), sb = Math.sin(bank);
    const beat = smooth(0.1, 0.5, Math.sin(t * 0.55 + o * 3)), wing = 0.10 + beat * Math.sin(t * 10.5 + o * 7) * 0.55;
    return { kind: 'crow', m: new Float32Array([c * 1.25, s * 1.25, 0, 0, -s * cb * 1.25, c * cb * 1.25, sb * 1.25, 0, s * sb * 1.25, -c * sb * 1.25, cb * 1.25, 0, x + Math.cos(a) * R, y + Math.sin(a) * R, z + Math.sin(t * 0.33 + o) * 0.7 + out * 16, 1]), pose: [0, wing, 0, 0] };
  });
}
